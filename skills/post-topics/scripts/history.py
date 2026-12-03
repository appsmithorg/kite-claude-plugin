"""Read selected local chat sources without creating another copy of the history."""

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

# Screen the whole conversation before emitting even a title or an ID.
PERSONAL = re.compile(
    r"\b(personal (?:finances?|life|notes)|family (?:members?|plans|vacation)|"
    r"household (?:budget|expenses|chores)|parenting|pregnan\w*|vacation itinerary|wedding|dating|"
    r"my (?:partner|wife|husband|child|kids?|mom|dad|doctor|dentist|therapist|"
    r"health|family|household|therapy|retirement|vacation|taxes|budget|rent)|"
    r"health (?:insurance|appointment)|medical|medication|symptoms?|diagnos\w*|prescription|"
    r"therapy (?:session|appointment)|mortgage|retirement savings|401k|credit card|bank account|"
    r"job[- ](?:search|hunt|application|interview|offer)|cover letter|résumé|resume writing|"
    r"my resume|my cv|interview prep)\b", re.IGNORECASE
)


def instant(value):
    if isinstance(value, (int, float)):
        if value > 100_000_000_000:
            value /= 1000
        return datetime.fromtimestamp(value, timezone.utc)
    if isinstance(value, str):
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo:
            return stamp
    raise ValueError("a timestamp needs an offset")


def prose(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(filter(None, (prose(item) for item in content)))
    if isinstance(content, dict):
        if content.get("content_type") == "text":
            return prose(content.get("parts"))
        if content.get("type") in ("text", "input_text", "output_text"):
            return prose(content.get("text"))
    return ""


def chatgpt_turns(row):
    nodes = row["mapping"]
    active = set()
    key = row.get("current_node")
    if not key and any(len(node.get("children", [])) > 1 for node in nodes.values()):
        return []
    while key:
        if key in active or key not in nodes:
            return []
        active.add(key)
        key = nodes[key].get("parent")
    turns = []
    for key, node in nodes.items():
        m = node.get("message") or {}
        role = (m.get("author") or {}).get("role")
        if role not in ("user", "assistant") or m.get("recipient", "all") != "all":
            continue
        if (m.get("metadata") or {}).get("is_visually_hidden_from_conversation"):
            continue
        # Other branches still count for privacy, but cannot corroborate the active story.
        if active and key not in active:
            role = "other_branch"
        turns.append((role, m.get("create_time"), prose(m.get("content"))))
    return turns


def export_chats(path):
    with path.open(encoding="utf-8") as stream:
        rows = json.load(stream)
    for row in rows if isinstance(rows, list) else [rows]:
        if "chat_messages" in row:
            turns = [("user" if m.get("sender") == "human" else m.get("sender"),
                      m.get("created_at"), prose(m.get("content") or m.get("text")))
                     for m in row["chat_messages"]]
            yield "claude", row["uuid"], row.get("name"), turns
        elif "mapping" in row:
            yield "chatgpt", row.get("conversation_id") or row["id"], row.get("title"), chatgpt_turns(row)
        else:
            raise ValueError("unknown export format")


def session_chat(path):
    turns = []
    response_turns = []
    service = sid = title = None
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            kind = row.get("type")
            payload = row.get("payload") or {}
            if kind == "session_meta":
                source = payload.get("source")
                if source in ("subagent", "guardian") or (isinstance(source, dict) and "subagent" in source):
                    return
                service, sid = "codex", payload.get("id")
            elif kind == "event_msg" and payload.get("type") in ("user_message", "agent_message"):
                role = "user" if payload["type"] == "user_message" else "assistant"
                turns.append((role, row.get("timestamp"), prose(payload.get("message"))))
            elif kind == "response_item" and payload.get("type") == "message":
                role = payload.get("role")
                body = prose(payload.get("content"))
                if role in ("user", "assistant") and not body.lstrip().startswith(("<", "# AGENTS.md")):
                    response_turns.append((role, row.get("timestamp"), body))
            elif row.get("sessionId") and not row.get("isSidechain"):
                service, sid = "claude-code", row["sessionId"]
                if kind == "custom-title":
                    title = row.get("customTitle")
                if kind in ("user", "assistant") and not (row.get("isMeta") or row.get("isCompactSummary")):
                    turns.append((kind, row.get("timestamp"), prose(row["message"].get("content"))))
    if service and sid:
        yield service, sid, title, turns or response_turns


def excerpts(turns, find):
    pieces = [
        {**turn, "text": sentence}
        for turn in turns
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", turn["text"]) if sentence
    ]
    author = [p for p in pieces if p["role"] == "user"]
    if not author:
        return []
    if find:
        matches = [p for p in pieces if find.casefold() in p["text"].casefold()]
        selected = matches[:1] + matches[-2:]
    else:
        numbers = [p for p in pieces if re.search(r"\d", p["text"])]
        selected = [author[0], *numbers[:2], *numbers[-2:], author[-1]]
    result = []
    for piece in selected:
        body = piece["text"]
        match = re.search(re.escape(find) if find else r"\d", body, re.IGNORECASE)
        offset = max(0, match.start() - 80) if match else 0
        excerpt = {**piece, "text": body[offset:offset + 300]}
        if excerpt not in result:
            result.append(excerpt)
    return result


def screen(chat, start, end, read, find, records):
    service, sid, title, turns = chat
    ref = hashlib.sha256(f"{service}/{sid}".encode()).hexdigest()[:16]
    if not sid or (read and ref not in read):
        return
    # An older export must not restore a chat excluded by another copy.
    if PERSONAL.search(title or "") or any(PERSONAL.search(body) for _, _, body in turns):
        records[ref] = None
        return
    if ref in records and records[ref] is None:
        return
    dated = []
    for role, at, body in turns:
        if role not in ("user", "assistant") or not body.strip() or at is None:
            continue
        stamp = instant(at).astimezone(timezone.utc)
        if start <= stamp <= end:
            dated.append({"role": role, "at": stamp.isoformat(), "text": body.strip()})
    dated.sort(key=lambda t: t["at"])
    first = next((t for t in dated if t["role"] == "user"), None)
    if first:
        result = {"ref": ref, "source": service}
        if read:
            result["excerpts"] = excerpts(dated, find)
        else:
            result["lead"] = (title or first["text"])[:100]
        records[ref] = result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="An export JSON, session JSONL, or session folder")
    parser.add_argument("--timezone", required=True, type=ZoneInfo)
    parser.add_argument("--days", type=int, choices=range(1, 22), default=3, metavar="N",
                        help="Days to read (1 to 21, default 3)")
    parser.add_argument("--since", type=instant, metavar="ISO_DATETIME",
                        help="Start timestamp with an offset, capped at 21 days back; overrides --days")
    parser.add_argument("--as-of", type=instant, help="Reuse the window_end printed by the first pass")
    parser.add_argument("--read", action="append", default=[], metavar="REF")
    parser.add_argument("--find", help="Find evidence for a point within the selected chats")
    args = parser.parse_intermixed_args()
    if args.find and not args.read:
        parser.error("--find needs --read")
    end = (args.as_of or datetime.now(timezone.utc)).astimezone(args.timezone)
    end_utc = end.astimezone(timezone.utc)
    start = args.since or end - timedelta(days=args.days)
    start_utc = min(end_utc, max(start.astimezone(timezone.utc), end_utc - timedelta(days=21)))
    print(json.dumps({"window_start": start_utc.astimezone(args.timezone).isoformat(), "window_end": end.isoformat(),
                      "timezone": args.timezone.key}))
    records = {}
    for path in args.paths:
        if path.is_symlink():
            parser.error("Choose the original source file or folder.")
        files = path.rglob("*.jsonl") if path.is_dir() else [path]
        for file in files:
            if file.is_symlink() or "subagents" in file.parts:
                continue
            try:
                if file.suffix == ".json":
                    chats = export_chats(file)
                elif file.suffix == ".jsonl":
                    chats = session_chat(file)
                else:
                    raise ValueError("unknown file type")
                for chat in chats:
                    screen(chat, start_utc, end_utc, args.read, args.find, records)
            except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError):
                print("A selected source could not be read completely.", file=sys.stderr)
    for record in records.values():
        if record:
            print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()
