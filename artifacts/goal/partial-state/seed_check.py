# -*- coding: utf-8 -*-
"""T11 offline check: seed counts, marker leakage, and a lexical separability
rule. The model evaluation is pending (stopped by the memory guard)."""
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = HERE / 'seed.jsonl'
CHANGE = re.compile(r'拉起|压回|擦掉|解开|扯松|推开|钉回|换下|编接|敞开|平了|装上|提开')
PARTIAL = re.compile(r'只完成一部分')
SUCCESS = re.compile(r'达到目的')
FAIL = re.compile(r'没有成功|没有动手|还挂在|关着')


def rule(text):
    if FAIL.search(text):
        return 0
    if PARTIAL.search(text):
        return 1
    if SUCCESS.search(text) and CHANGE.search(text):
        return 1
    return 0


def main():
    rows = [json.loads(l) for l in open(SEED, encoding='utf8') if l.strip()]
    confusion = Counter()
    wrong = []
    for row in rows:
        pred = rule(row['text'])
        confusion[(int(row['label']), pred)] += 1
        if pred != int(row['label']):
            wrong.append({'id': row['id'], 'label': row['label'], 'pred': pred, 'text': row['text'][:110]})
    tp, fp, fn = confusion[(1, 1)], confusion[(0, 1)], confusion[(1, 0)]
    out = {
        'rows': len(rows),
        'classes': dict(Counter(r['class'] for r in rows)),
        'labels': dict(Counter(int(r['label']) for r in rows)),
        'markerLeak': sum('环境=' in r['text'] for r in rows),
        'ruleAcc': round((tp + confusion[(0, 0)]) / len(rows), 3),
        'ruleF1': round(2 * tp / max(1, 2 * tp + fp + fn), 3),
        'confusion': {f'{y}->{p}': confusion[(y, p)] for (y, p) in sorted(confusion)},
        'wrong': wrong,
        'note': 'model evaluation pending; background probe stopped by the memory guard',
    }
    (HERE / 'seed-check.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
