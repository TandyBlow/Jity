# -*- coding: utf-8 -*-
"""Evaluate adjust-generator predictions: structural bars + review dump.

Usage: python eval_adjust_gen.py  (expects .local/adjust-gen/preds-{eval,train}.json)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / '.local' / 'adjust-gen'
MAXCHAR = 80


def structural(pred):
    text = (pred or '').strip()
    problems = []
    if not text:
        problems.append('empty')
    if len(text) > MAXCHAR:
        problems.append('long')
    if '我' in text:
        problems.append('first-person')
    if text and text[0] in '「“"\'（(':
        problems.append('quoted')
    return problems


def load_preds(name):
    path = OUT / name
    if not path.exists():
        print('MISSING', path)
        sys.exit(2)
    return json.loads(path.read_text(encoding='utf-8'))['rows']


def main():
    train_rows = {r['id']: r for r in (
        json.loads(line) for line in
        (HERE / 'adjust-train.jsonl').read_text(encoding='utf-8').splitlines() if line.strip())}
    report = {'structuralBar': 0.95, 'rows': {}}
    for split, pred_file in (('eval', 'preds-eval.json'), ('train', 'preds-train.json')):
        rows = load_preds(pred_file)
        ok = 0
        dump = []
        for row in rows:
            problems = structural(row['pred'])
            if not problems:
                ok += 1
            src = train_rows.get(row['id'], {})
            dump.append({'id': row['id'], 'condition': src.get('condition'),
                         'input': src.get('input'), 'target': row['target'],
                         'pred': row['pred'].strip(), 'problems': problems})
        rate = round(ok / len(rows), 3) if rows else 0.0
        report['rows'][split] = {'n': len(rows), 'structuralPass': rate}
        (OUT / f'review-{split}.md').write_text(
            '\n'.join(f"### {d['id']} [{d['condition']}]\n输入：{d['input']}\n目标：{d['target']}\n预测：{d['pred']}\n问题：{','.join(d['problems']) or '无'}\n"
                      for d in dump), encoding='utf-8')
        print(split, 'n', len(rows), 'structuralPass', rate)
    (HERE / 'adjust-gen-report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print('WROTE', HERE / 'adjust-gen-report.json')


if __name__ == '__main__':
    main()
