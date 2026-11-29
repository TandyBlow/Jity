# -*- coding: utf-8 -*-
"""T31: filter bulk self-generated samples (adapter B on the 229 unattempted
points) with the same free-text check."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import check_freetext as cf

SRC = ROOT / '.local/narr-train/eval-bulk.jsonl'


def main():
    points = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'synth-points.jsonl',
                                                                    encoding='utf8') if line.strip())}
    rows = [json.loads(line) for line in open(SRC, encoding='utf8') if line.strip()]
    kept, rejected = [], []
    for row in rows:
        point = points.get(row['id'])
        if not point:
            continue
        problems = cf.check(point, row['text'])
        rec = {'pointId': row['id'], 'text': row['text'], 'chars': len(row['text']), 'problems': problems}
        (kept if not problems else rejected).append(rec)
    (HERE / 'self-samples.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in kept),
                                             encoding='utf8')
    (HERE / 'self-rejected.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rejected),
                                              encoding='utf8')
    summary = {'attempted': len(rows), 'kept': len(kept), 'rejected': len(rejected),
               'passRate': round(len(kept) / max(1, len(rows)), 3),
               'length': {'mean': round(sum(r['chars'] for r in kept) / max(1, len(kept)), 1),
                          'min': min((r['chars'] for r in kept), default=0),
                          'max': max((r['chars'] for r in kept), default=0)},
               'outcomes': dict(Counter(points[r['pointId']]['outcome'] for r in kept)),
               'failedTypes': dict(Counter(p.split(':')[0] for r in rejected for p in r['problems']))}
    (HERE / 'self-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
