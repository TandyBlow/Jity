# -*- coding: utf-8 -*-
"""Train the runtime-format protagonist LR on all 80 rows and export JSON.

Text format = input + visibleFacts phrases (the CV-passing variant). Exports the
same schema as decision-grid-lr.json so the existing browser scorer can load it.
Generalization evidence is the leave-one-input-out CV report, not train accuracy.
"""
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/protagonist-model'
CLASSES = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']
EPOCHS = 600
LR = 0.3
L2 = 1e-4


def ngrams(text):
    lowered = text.lower()
    for n in (1, 2, 3):
        for i in range(len(lowered) - n + 1):
            yield lowered[i:i + n]


def model_text(row):
    return row['input'] + ' ' + ' '.join(row['visibleFacts'])


def main():
    import sys
    rows_path = Path(sys.argv[sys.argv.index('--rows') + 1]) if '--rows' in sys.argv else HERE / 'request-80.jsonl'
    out_path = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else HERE / 'runtime-decision-lr.json'
    rows = [json.loads(l) for l in rows_path.read_text(encoding='utf-8').splitlines() if l.strip()]
    texts = [model_text(row) for row in rows]
    df = Counter()
    for text in texts:
        df.update(set(ngrams(text)))
    terms = sorted(df)
    index = {term: i for i, term in enumerate(terms)}
    idf = np.array([np.log((1 + len(texts)) / (1 + df[term])) + 1.0 for term in terms])
    x = np.zeros((len(rows), len(terms)))
    for row_i, text in enumerate(texts):
        counts = Counter(ngrams(text))
        for term, count in counts.items():
            position = index.get(term)
            if position is not None:
                x[row_i, position] = count * idf[position]
        norm = np.linalg.norm(x[row_i])
        if norm:
            x[row_i] /= norm
    y = np.array([CLASSES.index(row['label']) for row in rows])
    w = np.zeros((5, len(terms)))
    b = np.zeros(5)
    onehot = np.zeros((len(y), 5))
    onehot[np.arange(len(y)), y] = 1.0
    for _epoch in range(EPOCHS):
        z = x @ w.T + b
        z -= z.max(axis=1, keepdims=True)
        probs = np.exp(z)
        probs /= probs.sum(axis=1, keepdims=True)
        grad = (probs - onehot) / len(y)
        w -= LR * (grad.T @ x + L2 * w)
        b -= LR * grad.sum(axis=0)
    pred = (x @ w.T + b).argmax(axis=1)
    train_acc = float((pred == y).mean())
    payload = {
        'format': 'decision-grid-lr-v1',
        'classes': CLASSES,
        'terms': terms,
        'idf': [round(float(value), 5) for value in idf],
        'coef': [[round(float(value), 5) for value in row] for row in w],
        'intercept': [round(float(value), 5) for value in b],
        'meta': {'source': str(rows_path.relative_to(ROOT) if rows_path.is_absolute() else rows_path), 'text': 'input + visibleFacts',
                 'rows': len(rows), 'labels': dict(Counter(row['label'] for row in rows)),
                 'trainAccuracy': round(train_acc, 3),
                 'generalization': 'leave-one-input-out CV: input_facts 0.787, adjust recall 0.5',
                 'note': 'adjust predictions have no action text; caller falls back unless a generator provides one'},
    }
    out = out_path
    out.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
    report = {'trainAccuracy': round(train_acc, 3), 'terms': len(terms), 'labels': payload['meta']['labels'],
              'bytes': out.stat().st_size, 'sha256': hashlib.sha256(out.read_bytes()).hexdigest()}
    (HERE / 'runtime-lr-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
