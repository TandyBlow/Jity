# -*- coding: utf-8 -*-
"""Real model outputs on harbor points, labelled by the same checker. Gives the
review corpus the arms' actual failure mix (length, binding, grounding) instead
of only injected defects. Snow-test outputs are excluded on purpose."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-teacher'))
import check_freetext as cf

ARMS = ['A2', 'A', 'B', 'S1', 'C', 'H', 'M']


def main():
    points = {r['id']: r for r in (json.loads(line) for line in open(
        ROOT / 'artifacts/goal/narration-teacher/synth-points.jsonl', encoding='utf8') if line.strip())}
    rows = []
    for arm in ARMS:
        path = ROOT / f'.local/narr-train/eval-{arm}-harbor.jsonl'
        if not path.exists():
            continue
        for line in open(path, encoding='utf8'):
            rec = json.loads(line)
            if 'gen' not in rec:
                continue
            point = points[rec['id']]
            problems = cf.check(point, rec['gen'])
            labels = [p.split(':')[0] for p in problems]
            rows.append({'id': f'{arm}-{rec["id"]}', 'arm': arm, 'pointId': rec['id'],
                         'text': rec['gen'], 'source': point['factsText'],
                         'label': 'ok' if not labels else 'defect',
                         'labels': labels, 'problems': problems})
    (HERE / 'real-rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                          encoding='utf8')
    summary = {'rows': len(rows), 'ok': sum(1 for r in rows if r['label'] == 'ok'),
               'defect': sum(1 for r in rows if r['label'] == 'defect'),
               'byArm': {a: {'rows': sum(1 for r in rows if r['arm'] == a),
                             'ok': sum(1 for r in rows if r['arm'] == a and r['label'] == 'ok')}
                         for a in ARMS},
               'byLabel': dict(Counter(t for r in rows for t in r['labels']))}
    (HERE / 'real-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
