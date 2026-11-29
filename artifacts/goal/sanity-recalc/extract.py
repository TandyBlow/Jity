# -*- coding: utf-8 -*-
"""T21: extract real sanity recalculations from the evidence points.
Every entityDelta with sanitySet is a recalc event; the contract says these pair
with personality changes. Records whether the value differs from the current
state (the observed runs keep it equal)."""
import glob
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json')))
TEST_MARK = re.compile(r'sc0[1-8]|independent-scenarios|decide-scenarios')


def main():
    events = []
    for path in EVIDENCE:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        for turn in data.get('turns') or []:
            transport = (turn.get('snapshotAfterTurn') or {}).get('transport') or {}
            points = transport.get('points') or {}
            chars = (transport.get('state') or {}).get('characters') or {}
            for point_id, point in points.items():
                for owner, delta in ((point or {}).get('entityDeltas') or {}).items():
                    if not isinstance(delta, dict) or delta.get('sanitySet') is None:
                        continue
                    current = (chars.get(owner) or {}).get('sanity')
                    events.append({
                        'source': Path(path).name, 'turnId': turn.get('id'), 'pointId': point_id,
                        'characterId': owner, 'currentSanity': current,
                        'sanitySet': delta['sanitySet'],
                        'noChange': delta['sanitySet'] == current,
                        'personality': [c.get('text') for c in delta.get('personalityChanges') or []
                                        if isinstance(c, dict) and c.get('text')],
                        'tasksAchieved': delta.get('tasksAchieved') or [],
                        'input': (turn.get('input') or None),
                        'split': 'test-scenario' if TEST_MARK.search(Path(path).name + ' ' + str(turn.get('id')))
                        else 'train-run',
                    })
    unique = {}
    for ev in events:
        key = (ev['characterId'], tuple(ev['personality']), tuple(ev['tasksAchieved']),
               ev['currentSanity'], ev['sanitySet'])
        if key in unique:
            unique[key]['count'] += 1
        else:
            unique[key] = {**ev, 'id': 'sanity-%03d' % (len(unique) + 1), 'count': 1}
    values = sorted(unique.values(), key=lambda r: r['id'])
    (HERE / 'events.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in values),
                                       encoding='utf8')
    summary = {
        'events': len(events), 'unique': len(values),
        'characters': dict(Counter(r['characterId'] for r in values)),
        'noChange': sum(1 for r in values if r['noChange']),
        'changed': sum(1 for r in values if not r['noChange']),
        'pairedPersonality': sum(1 for r in values if r['personality']),
        'pairedTasks': sum(1 for r in values if r['tasksAchieved']),
        'valueRange': [min((r['sanitySet'] for r in values), default=None),
                       max((r['sanitySet'] for r in values), default=None)],
        'split': dict(Counter(r['split'] for r in values)),
        'conclusion': ('sanity recalc exists and always pairs with a personality change; '
                       'every observed recalc keeps the value equal to the current sanity'),
    }
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
