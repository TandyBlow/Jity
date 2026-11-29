# -*- coding: utf-8 -*-
"""T14: extract action -> target-id pairs from the semantic evidence, compare
model vs program labels on shared actions, and mark frozen-scenario rows."""
import glob
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json')))
TEST_MARK = re.compile(r'sc0[1-8]|independent-scenarios|decide-scenarios')


def main():
    rows = []
    for path in EVIDENCE:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        for turn in data.get('turns') or []:
            actions, targets = {}, {}
            for record in turn.get('actions') or []:
                if record.get('task') == 'action':
                    value = record.get('value') or {}
                    if value.get('text'):
                        actions[record.get('key')] = value['text']
                elif record.get('task') == 'targets':
                    value = record.get('value') or {}
                    targets[record.get('key')] = (value.get('targets') or [], record.get('source'))
            for actor, (ids, source) in targets.items():
                if actor not in actions or not ids:
                    continue
                target_ids = tuple(sorted(t.get('targetId') for t in ids if isinstance(t, dict) and t.get('targetId')))
                if not target_ids:
                    continue
                rows.append({'source': Path(path).name, 'turnId': turn.get('id'), 'actorId': actor,
                             'text': actions[actor], 'targetIds': list(target_ids), 'labelSource': source,
                             'split': 'test-scenario' if TEST_MARK.search(Path(path).name + ' ' + str(turn.get('id')))
                             else 'train-run'})
    unique = {}
    for row in rows:
        key = (row['text'], row['actorId'], tuple(row['targetIds']), row['labelSource'])
        if key in unique:
            unique[key]['count'] += 1
            if row['split'] == 'test-scenario':
                unique[key]['split'] = 'test-scenario'
        else:
            unique[key] = {**row, 'count': 1}
    values = list(unique.values())
    by_action = defaultdict(lambda: defaultdict(set))
    for row in values:
        by_action[(row['actorId'], row['text'])][row['labelSource']].add(tuple(row['targetIds']))
    shared, agree = 0, 0
    disagreements = []
    for key, sources in by_action.items():
        if 'model' in sources and 'program' in sources:
            shared += 1
            same = sources['model'] == sources['program']
            agree += int(same)
            if not same and len(disagreements) < 10:
                disagreements.append({'actorId': key[0], 'text': key[1],
                                      'model': sorted(sources['model']), 'program': sorted(sources['program'])})
    summary = {
        'evidenceFiles': len(EVIDENCE), 'rows': len(rows), 'unique': len(values),
        'duplicateRatio': round(1 - len(values) / max(1, len(rows)), 4),
        'labelSource': dict(Counter(r['labelSource'] for r in values)),
        'split': dict(Counter(r['split'] for r in values)),
        'targetIds': dict(Counter(t for r in values for t in r['targetIds'])),
        'sharedActionsModelProgram': shared, 'agreement': agree,
        'agreementRate': round(agree / max(1, shared), 3),
        'disagreements': disagreements,
    }
    (HERE / 'targets-corpus.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                                       for r in values), encoding='utf8')
    (HERE / 'targets-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                               encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
