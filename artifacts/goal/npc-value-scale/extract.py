# -*- coding: utf-8 -*-
"""Extract 80 more real NPC action bases (excluding the 40 already tagged in
npc-value-real), for a scaling/add-data experiment."""
import glob
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / '.local' / 'npc-value-scale'
TEST = re.compile(r'sc0[1-8]|independent-scenarios|decide-scenarios')
KEEP = ('micro', 'model')


def digest(text):
    return int(hashlib.sha256(text.encode()).hexdigest(), 16) / 16 ** 64


def main():
    used = {(r['actorId'], r['realAction']) for r in
            (json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value-real/rows.jsonl', encoding='utf8')
             if l.strip())}
    seen = {}
    for path in sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json'))):
        name = Path(path).name
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        for turn in data.get('turns') or []:
            if TEST.search(name + ' ' + str(turn.get('id'))):
                continue
            transport = (turn.get('snapshotAfterTurn') or {}).get('transport') or {}
            state = transport.get('state') or {}
            initial = state.get('initial') or {}
            chars = state.get('characters') or {}
            locations = initial.get('locations') or {}
            protagonist = state.get('protagonistId')
            for action in turn.get('actions') or []:
                value = action.get('value') or {}
                if not isinstance(value, dict) or action.get('source') not in KEEP:
                    continue
                struct = value.get('structured') or {}
                if not isinstance(struct, dict):
                    continue
                actor = struct.get('actorId')
                text = (value.get('text') or '').strip()
                if not actor or actor == protagonist or not text or actor not in chars:
                    continue
                key = (actor, text)
                if key in seen or key in used:
                    continue
                cur = chars[actor]
                ini = initial.get('characters', {}).get(actor, {})
                changes = [c.get('text') for c in cur.get('personalityChanges') or []
                           if isinstance(c, dict) and c.get('text')]
                tasks = cur.get('tasks') or {}
                goals = [t.get('goal') for t in tasks.values() if t.get('status') == 'pending']
                loc = (cur.get('position') or {}).get('containerId')
                seen[key] = {
                    'actorId': actor, 'actorName': ini.get('name') or actor,
                    'context': '；'.join(x for x in [
                        f"{ini.get('name') or actor}：{ini.get('initialPersonality') or ''}",
                        '人格变化：' + '、'.join(changes) if changes else '',
                        f"理智 {cur.get('sanity')}",
                        '任务：' + '、'.join(goals) if goals else '无待办任务',
                        '位置：' + (locations.get(loc, {}).get('name') or loc or '未知'),
                        '局面：' + (turn.get('input') or '')[:120],
                    ] if x),
                    'goal': goals[0] if goals else '无明确任务',
                    'realAction': text, 'turnId': turn.get('id'), 'sourceFile': name,
                }
    selected = sorted(seen.values(), key=lambda r: digest(r['actorId'] + r['realAction'] + str(r['turnId'])))[:80]
    rows = []
    for i, r in enumerate(selected, 1):
        rid = 'nvs-%03d' % i
        rows.append({'id': rid, 'world': 'dragon', 'actorName': r['actorName'], 'actorId': r['actorId'],
                     'goal': r['goal'], 'context': r['context'], 'realAction': r['realAction'],
                     'turnId': r['turnId'], 'sourceFile': r['sourceFile']})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'input.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in rows),
                                     encoding='utf8')
    print(len(rows), len({r['sourceFile'] for r in rows}), len({r['actorId'] for r in rows}))


if __name__ == '__main__':
    main()
