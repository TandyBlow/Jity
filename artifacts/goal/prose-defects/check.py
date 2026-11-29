# -*- coding: utf-8 -*-
"""Independent check of the T46 corpus: re-derive the checker result for every
row and compare with the stored label; report counts and group coverage."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-teacher'))
import check_freetext as cf

EXPECT = {'result_missing': 'result_unbound', 'wrong_actor': 'result_unbound',
          'invented_name': 'invented_name', 'invented_number': 'invented_number',
          'contradiction': 'success_with_failure_cue', 'low_grounding': 'low_grounding_sentence',
          'metadata': None}


def main():
    points = {r['id']: r for r in (json.loads(line) for line in open(
        ROOT / 'artifacts/goal/narration-teacher/synth-points.jsonl', encoding='utf8') if line.strip())}
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    ids, bad = set(), []
    by_type = Counter()
    by_source = Counter()
    for row in rows:
        if row['id'] in ids:
            bad.append(('duplicate_id', row['id']))
        ids.add(row['id'])
        problems = cf.check(points[row['pointId']], row['text'])
        got = [p.split(':')[0] for p in problems]
        want = [] if row['label'] == 'ok' else [EXPECT[row['defectType']]]
        if row['defectType'] == 'metadata' and '（达到目的）' in row['text']:
            want = []
        if got != want:
            bad.append((row['id'], got, want))
        by_type[(row['defectType'] or 'valid', row['label'])] += 1
        by_source[(row['refSource'].split('/')[0], row['label'])] += 1
    points_used = {row['pointId'] for row in rows}
    result = {'rows': len(rows), 'points': len(points_used),
              'mismatches': len(bad), 'byType': {f'{k[0]}/{k[1]}': v for k, v in sorted(by_type.items())},
              'bySource': {f'{k[0]}/{k[1]}': v for k, v in sorted(by_source.items())},
              'minChars': min(len(r['text']) for r in rows), 'maxChars': max(len(r['text']) for r in rows),
              'bad': bad[:10]}
    (HERE / 'check.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
