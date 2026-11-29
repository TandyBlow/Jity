# -*- coding: utf-8 -*-
"""Score HPC LoRA prediction JSONs: length band, char F1 vs target, judge input.

Prediction files come from hpc_narr_lora.py --predictions:
{"summary": {...}, "rows": [{"id","prompt","target","pred"}, ...]}
"""
import argparse
import json
from pathlib import Path


def char_f1(a, b):
    from collections import Counter
    ca, cb = Counter(a), Counter(b)
    common = sum((ca & cb).values())
    if not common:
        return 0.0
    p = common / max(1, len(a))
    r = common / max(1, len(b))
    return 2 * p * r / (p + r)


def score(pred_path, rows_path):
    data = json.load(open(pred_path, encoding='utf8'))
    src = {r['id']: r['src'] for r in (json.loads(l) for l in open(rows_path, encoding='utf8')
                                       if l.strip())}
    rows = data['rows']
    lens = [len(r['pred']) for r in rows]
    f1s = [char_f1(r['pred'], r['target']) for r in rows]
    out = {
        'n': len(rows),
        'lenMin': min(lens) if lens else 0,
        'lenMean': round(sum(lens) / len(lens), 1) if lens else 0,
        'lenMax': max(lens) if lens else 0,
        'inBand': sum(1 for x in lens if 85 <= x <= 100),
        'charF1': round(sum(f1s) / len(f1s), 3) if f1s else 0.0,
    }
    judge = [{'id': r['id'], 'src': src.get(r['id'], ''), 'output': r['pred']} for r in rows]
    return out, judge


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pred', required=True)
    ap.add_argument('--rows', required=True)
    ap.add_argument('--judge-out', default=None)
    args = ap.parse_args()
    stats, judge = score(args.pred, args.rows)
    if args.judge_out:
        Path(args.judge_out).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in judge),
                                        encoding='utf8')
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == '__main__':
    main()
