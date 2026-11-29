#!/usr/bin/env python3
"""W1 quality metrics for the action=space arm (evidence only).

Purpose: does the chosen action serve a pending task or an explicit scene need?
Personality: does its category match a trait hint?
Diversity/repetition are recorded as secondary, not as success.
"""
import json
import re
import sys
from collections import Counter, defaultdict

CATEGORY = {
    "move": "movement", "guard": "guard", "observe": "observe", "communicate": "communicate",
    "assist": "assist", "use": "use", "hide": "hide", "wait": "wait", "other": "other",
}
PERSONALITY = [
    (re.compile("谨慎|小心|先确认|保守|戒备"), {"observe", "hide", "wait"}),
    (re.compile("果断|冲动|直接|嘴硬|急躁"), {"move", "assist", "communicate"}),
    (re.compile("寡言|冷淡|沉默|不爱说话"), {"observe", "hide"}),
    (re.compile("热心|照顾|帮助|护"), {"assist", "communicate"}),
    (re.compile("守|坚持|固执"), {"guard"}),
]
SPACE = re.compile(r"space_action")


def entity_name(state, entity_id):
    for group in ("characters", "items", "locations"):
        row = (state.get("initial", {}).get(group) or {}).get(entity_id)
        if row and row.get("name"):
            return row["name"]
    return entity_id


def main(paths):
    totals = Counter()
    per_actor = defaultdict(Counter)
    examples = defaultdict(list)
    for path in paths:
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception as error:
            print(f"[skip] {path}: {error}")
            continue
        for turn in data.get("turns") or []:
            state = ((turn.get("snapshotAfterTurn") or {}).get("transport") or {}).get("state") or {}
            characters = state.get("characters") or {}
            for call in (turn.get("product") or {}).get("semanticCalls") or []:
                if call.get("task") != "action" or "space_action" not in (call.get("issues") or []):
                    continue
                actor = call.get("key") or "?"
                value = call.get("value") or {}
                text = value.get("text") or ""
                structured = value.get("structured") or {}
                category = structured.get("category") or "other"
                destination = (structured.get("destination") or {}).get("containerId")
                item_ids = structured.get("itemIds") or []
                target_ids = structured.get("targetIds") or []
                row = characters.get(actor) or {}
                pending = [task.get("goal") or "" for task in (row.get("tasks") or {}).values()
                           if task.get("status") == "pending"]
                names = [entity_name(state, destination)] if destination else []
                names += [entity_name(state, item) for item in item_ids]
                names += [entity_name(state, target) for target in target_ids]
                names = [name for name in names if name]
                purpose = any(name and name in goal for goal in pending for name in names)
                if not purpose and text:
                    for goal in pending:
                        grams = {goal[i:i + 4] for i in range(max(0, len(goal) - 3))}
                        if any(gram in text for gram in grams if len(gram) == 4):
                            purpose = True
                            break
                # A movement/communication without a task-named entity still counts as
                # purpose if a pending goal shares the action text's verb.
                if not purpose and pending and text:
                    stem = text.replace(actor, "")[:2]
                    purpose = any(stem and stem in goal for goal in pending)
                traits = (state.get("initial", {}).get("characters", {}).get(actor, {}) or {}).get("initialPersonality") or ""
                traits += "".join((change.get("text") or "") for change in (row.get("personalityChanges") or []) if change.get("active"))
                persona = any(pattern.search(traits) and category in cats for pattern, cats in PERSONALITY)
                totals["actions"] += 1
                totals["purpose"] += int(purpose)
                totals["personality"] += int(persona)
                totals["structured"] += int(bool(structured))
                per_actor[actor]["actions"] += 1
                per_actor[actor]["purpose"] += int(purpose)
                per_actor[actor]["personality"] += int(persona)
                per_actor[actor][category] += 1
                if text and len(examples[actor]) < 3:
                    examples[actor].append(text)
    print(json.dumps({"totals": totals, "per_actor": per_actor, "examples": examples}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
