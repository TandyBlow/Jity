# -*- coding: utf-8 -*-
"""Protagonist projection head: char 1-3 gram multinomial LR (numpy only).

Train text: input + condition values joined (natural phrases, no key=value),
matching the runtime-constructible projection `input + visibleFacts`.
Eval: request-40 under three runtime projections; report match and per-condition
top-1. Weights stay in-memory; this experiment tests representation transfer.
"""
import json
import os
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/protagonist-model'
GRID = ROOT / 'artifacts/goal/decision-grid/rows.jsonl'
REQ = HERE / 'request-40.jsonl'
CLASSES = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']
EPOCHS = 800
LR = 0.5
L2 = 1e-4


def ngrams(text, n_max=3):
    lowered = text.lower()
    for n in range(1, n_max + 1):
        for i in range(len(lowered) - n + 1):
            yield lowered[i:i + n]


def build_vocab(texts):
    df = Counter()
    for text in texts:
        df.update(set(ngrams(text)))
    terms = sorted(df)
    index = {term: i for i, term in enumerate(terms)}
    idf = np.array([np.log((1 + len(texts)) / (1 + df[term])) + 1.0 for term in terms])
    return index, idf


def featurize(text, index, idf):
    counts = Counter(ngrams(text))
    row = np.zeros(len(index), dtype=np.float64)
    for term, count in counts.items():
        position = index.get(term)
        if position is not None:
            row[position] = count * idf[position]
    norm = np.linalg.norm(row)
    return row / norm if norm else row


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    exp = np.exp(z)
    return exp / exp.sum(axis=1, keepdims=True)


def train(x, y, n_classes=5):
    w = np.zeros((n_classes, x.shape[1]))
    b = np.zeros(n_classes)
    onehot = np.zeros((len(y), n_classes))
    onehot[np.arange(len(y)), y] = 1.0
    for _epoch in range(EPOCHS):
        probs = softmax(x @ w.T + b)
        grad = (probs - onehot) / len(y)
        w -= LR * (grad.T @ x + L2 * w)
        b -= LR * grad.sum(axis=0)
    return w, b


def predict(text, index, idf, w, b):
    x = featurize(text, index, idf)[None, :]
    return CLASSES[int((x @ w.T + b).argmax())]


def grid_text(row):
    values = [str(value) for value in row['condition'].values()]
    return row['input'] + ' ' + '，'.join(values)


def main():
    grid = [json.loads(line) for line in GRID.read_text(encoding='utf-8').splitlines() if line.strip()]
    texts = [grid_text(row) for row in grid]
    labels = [row['decision'] for row in grid]
    index, idf = build_vocab(texts)
    x = np.stack([featurize(text, index, idf) for text in texts])
    y = np.array([CLASSES.index(label) for label in labels])
    w, b = train(x, y)
    train_acc = float(((x @ w.T + b).argmax(axis=1) == y).mean())

    req = [json.loads(line) for line in REQ.read_text(encoding='utf-8').splitlines() if line.strip()]
    variants = {
        'input': lambda row: row['input'],
        'input_facts': lambda row: row['input'] + ' ' + ' '.join(row['visibleFacts']),
        'input_facts_sanity': lambda row: row['input'] + ' ' + ' '.join(row['visibleFacts']) + f" 理智 {row['sanity']}",
    }
    report = {'trainRows': len(grid), 'trainAcc': round(train_acc, 3), 'data': {
        'terms': len(index), 'labels': dict(Counter(labels)), 'classes': CLASSES}, 'variants': {}}
    for name, build in variants.items():
        hits, per_cond, top1 = 0, {}, Counter()
        for row in req:
            pred = predict(build(row), index, idf, w, b)
            hits += int(pred == row['label'])
            top1[pred] += 1
            per_cond.setdefault(row['condition'], Counter())[pred] += 1
        report['variants'][name] = {'match': hits, 'matchRate': round(hits / len(req), 3),
                                    'top1': dict(top1),
                                    'by_condition': {k: dict(v) for k, v in per_cond.items()}}
    (HERE / 'projection-head-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
