# -*- coding: utf-8 -*-
"""T16: extract personality changes from the evidence points. Sanity deltas are
not present in the point entityDeltas; that is reported, not invented."""
import glob
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json')))
TEST_MARK = re.compile(r'sc0[1-8]|independent-scenarios|decide-scenarios')


def clean(text):
    return (text or '').strip().strip('<>').strip()


def main():
    rows, sanity = [], 0
    for path in EVIDENCE:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        for turn in data.get('turns') or []:
            points = (((turn.get('snapshotAfterTurn') or {}).get('transport') or {}).get('points') or {})
            for point_id, point in points.items():
                for owner, delta in ((point or {}).get('entityDeltas') or {}).items():
                    if not isinstance(delta, dict):
                        continue
                    if delta.get('sanityDelta') not in (None, 0, '0'):
                        sanity += 1
                    for change in delta.get('personalityChanges') or []:
                        if not isinstance(change, dict):
                            continue
                        text = clean(change.get('text'))
                        if not text:
                            continue
                        rows.append({
                            'source': Path(path).name, 'turnId': turn.get('id'), 'pointId': point_id,
                            'characterId': owner, 'changeId': change.get('id'), 'text': text,
                            'supersedes': change.get('supersedes') or [],
                            'promptLike': bool(re.search(r'一句性格|字以内|输出|请|不要', text)),
                            'knowledgeLike': text.startswith(('知道', '不知道', '记得', '看见', '看到')),
                            'split': 'test-scenario' if TEST_MARK.search(Path(path).name + ' ' + str(turn.get('id')))
                            else 'train-run',
                        })
    unique = {}
    for row in rows:
        key = (row['characterId'], row['text'], tuple(row['supersedes']))
        if key in unique:
            unique[key]['count'] += 1
            if row['split'] == 'test-scenario':
                unique[key]['split'] = 'test-scenario'
        else:
            unique[key] = {**row, 'count': 1}
    values = list(unique.values())
    summary = {
        'rows': len(rows), 'unique': len(values),
        'duplicateRatio': round(1 - len(values) / max(1, len(rows)), 4),
        'characters': dict(Counter(r['characterId'] for r in values)),
        'supersedesNonEmpty': sum(1 for r in values if r['supersedes']),
        'split': dict(Counter(r['split'] for r in values)),
        'promptLike': sum(1 for r in values if r['promptLike']),
        'knowledgeLike': sum(1 for r in values if r['knowledgeLike']),
        'cleanUnique': sum(1 for r in values if not r['promptLike'] and not r['knowledgeLike']),
        'sanityDeltasInPoints': sanity,
        'examples': [r['text'] for r in values[:8]],
        'topRepeated': [{'text': r['text'], 'count': r['count'], 'character': r['characterId']}
                        for r in sorted(values, key=lambda x: -x['count'])[:8]],
    }
    (HERE / 'personality-corpus.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                                         for r in values), encoding='utf8')
    (HERE / 'personality-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                                   encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
