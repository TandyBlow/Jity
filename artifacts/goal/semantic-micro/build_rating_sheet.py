#!/usr/bin/env python3
"""Build a 30-action human rating sheet (10 each: space / template / mixed)."""
import json
import re
from collections import defaultdict, deque

SPACE = "results/product/evidence/smoke-space5-extra6-20261129.json"
TEMPLATE = "results/product/evidence/smoke-micro-only-final-extra6-20261129.json"
MIXED = "results/product/evidence/09-turns20-pi.json"
OUT = "artifacts/goal/semantic-micro/rating-sheet.v0.jsonl"


def state_of(turn):
    return ((turn.get("snapshotAfterTurn") or {}).get("transport") or {}).get("state") or {}


def pending_goals(state, actor):
    row = (state.get("characters") or {}).get(actor) or {}
    return [task.get("goal") or "" for task in (row.get("tasks") or {}).values() if task.get("status") == "pending"]


def personality(state, actor):
    row = (state.get("characters") or {}).get(actor) or {}
    initial = ((state.get("initial", {}).get("characters", {}) or {}).get(actor, {}) or {}).get("initialPersonality") or ""
    changes = "".join(change.get("text") or "" for change in (row.get("personalityChanges") or []) if change.get("active"))
    return (initial + changes).strip()


def collect_space(path):
    data = json.load(open(path, encoding="utf-8"))
    lines = (data.get("environment") or {}).get("ggmlConsole") or []
    console = []
    for line in lines:
        m = re.search(r"\[world-local space\] (\S+) task=(\S+) verb=(\S+)(.*?)reasons=(\S+)", line)
        if m:
            actor, task, verb, rest, reasons = m.groups()
            console.append((actor, task, verb, reasons))
    rows = []
    queues = defaultdict(deque)
    for row in console:
        queues[row[0]].append(row)
    for turn in data.get("turns") or []:
        state = state_of(turn)
        calls = [c for c in (turn.get("product") or {}).get("semanticCalls") or []
                 if c.get("task") == "action" and c.get("source") == "program"
                 and "space_action" in (c.get("issues") or [])]
        for call in calls:
            actor = call.get("key") or ""
            text = (call.get("value") or {}).get("text") or ""
            if not text or actor == "lu":
                continue
            meta = queues[actor].popleft() if queues[actor] else None
            rows.append({
                "arm": "space", "actor": actor, "text": text,
                "task": meta[1] if meta else "-", "verb": meta[2] if meta else "",
                "reasons": meta[3] if meta else "",
                "pendingGoals": pending_goals(state, actor), "personality": personality(state, actor),
            })
    return rows


def collect(path, arm):
    data = json.load(open(path, encoding="utf-8"))
    rows = []
    for turn in data.get("turns") or []:
        state = state_of(turn)
        for call in (turn.get("product") or {}).get("semanticCalls") or []:
            if call.get("task") != "action":
                continue
            actor = call.get("key") or ""
            text = (call.get("value") or {}).get("text") or ""
            if not text or actor == "lu":
                continue
            rows.append({
                "arm": arm, "actor": actor, "text": text, "task": "-", "verb": "",
                "reasons": "", "pendingGoals": pending_goals(state, actor),
                "personality": personality(state, actor),
            })
    return rows


def sample(rows, count):
    if len(rows) <= count:
        return rows
    step = len(rows) / count
    return [rows[int(i * step)] for i in range(count)]


def main():
    rows = sample(collect_space(SPACE), 10) + sample(collect(TEMPLATE, "template"), 10) + sample(collect(MIXED, "mixed"), 10)
    with open(OUT, "w", encoding="utf-8") as handle:
        for index, row in enumerate(rows, 1):
            row.update({
                "id": f"r{index:02d}",
                "scorePurpose": None, "scorePersonality": None, "scoreProgress": None,
                "notes": "",
            })
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} rows -> {OUT}")
    for row in rows[:6]:
        print(row["arm"], row["actor"], row["text"][:50], "|", "; ".join(row["pendingGoals"])[:40])


if __name__ == "__main__":
    main()
