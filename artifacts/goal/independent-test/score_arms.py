# -*- coding: utf-8 -*-
"""Score each arm's output on the independent snow test set: charF1, free-text
check pass, and failure-type counts (result binding, grounding, invention,
length). Reads .local/narr-train/eval-<arm>-snow.jsonl."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-teacher'))
import check_freetext as cf

NAMES = ['岑野', '罗晴', '老葛', '小满']


def main():
    points = {p['id']: p for p in (json.loads(line) for line in open(HERE / 'points.jsonl', encoding='utf8')
                                   if line.strip())}
    cf.NAMES = cf.NAMES + NAMES
    rows = []
    for path in sorted((ROOT / '.local/narr-train').glob('eval-*-snow.jsonl')):
        arm = path.name.split('-')[1]
        data = [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]
        if not data or 'runs' not in data[0]:
            continue
        per = []
        for rec in data[1:]:
            text = rec.get('gen', '')
            problems = cf.check(points[rec['id']], text) if text else ['empty']
            per.append({'id': rec['id'], 'charF1': rec.get('charF1', 0.0), 'chars': len(text),
                        'problems': problems})
        types = Counter(p.split(':')[0] for rec in per for p in rec['problems'])
        rows.append({'arm': arm, 'items': len(per),
                     'meanCharF1': round(sum(r['charF1'] for r in per) / max(1, len(per)), 3),
                     'checkPass': sum(1 for r in per if not r['problems']),
                     'meanChars': round(sum(r['chars'] for r in per) / max(1, len(per)), 1),
                     'problemTypes': dict(types), 'detail': per})
    (HERE / 'arm-scores.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps([{k: v for k, v in r.items() if k != 'detail'} for r in rows], ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
