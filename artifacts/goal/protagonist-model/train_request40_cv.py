# -*- coding: utf-8 -*-
"""Can the runtime-format protagonist decision be learned from 40 rows?

Leave-one-input-out CV (8 inputs x 5 conditions) with a numpy char 1-3 gram
multinomial LR, three text variants. Majority baseline (accept) is 25/40.
Pre-registered: CV accuracy must beat 0.625 for any variant to justify scaling
the authored set; otherwise change representation before more labels.
"""
import json
import os
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/protagonist-model'
CLASSES = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']
EPOCHS = 400
LR = 0.3
L2 = 1e-4


def ngrams(text):
    lowered = text.lower()
    for n in (1, 2, 3):
        for i in range(len(lowered) - n + 1):
            yield lowered[i:i + n]


def build_vocab(texts):
    df = Counter()
    for text in texts:
        df.update(set(ngrams(text)))
    terms = sorted(df)
    idf = np.array([np.log((1 + len(texts)) / (1 + df[t])) + 1.0 for t in terms])
    return {t: i for i, t in enumerate(terms)}, idf


def featurize(text, index, idf):
    counts = Counter(ngrams(text))
    row = np.zeros(len(index))
    for term, count in counts.items():
        pos = index.get(term)
        if pos is not None:
            row[pos] = count * idf[pos]
    norm = np.linalg.norm(row)
    return row / norm if norm else row


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    exp = np.exp(z)
    return exp / exp.sum(axis=1, keepdims=True)


def train(x, y):
    w = np.zeros((5, x.shape[1]))
    b = np.zeros(5)
    onehot = np.zeros((len(y), 5))
    onehot[np.arange(len(y)), y] = 1.0
    for _ in range(EPOCHS):
        probs = softmax(x @ w.T + b)
        grad = (probs - onehot) / len(y)
        w -= LR * (grad.T @ x + L2 * w)
        b -= LR * grad.sum(axis=0)
    return w, b


def texts(row, variant):
    facts = ' '.join(row['visibleFacts'])
    if variant == 'input':
        return row['input']
    if variant == 'input_facts':
        return row['input'] + ' ' + facts
    return row['input'] + ' ' + facts + f" 理智 {row['sanity']}"


def main():
    import sys
    rows_path = Path(sys.argv[sys.argv.index('--rows') + 1]) if '--rows' in sys.argv else HERE / 'request-40.jsonl'
    out_path = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else HERE / 'request40-cv-report.json'
    rows = [json.loads(l) for l in rows_path.read_text(encoding='utf-8').splitlines() if l.strip()]
    inputs = sorted({row['input'] for row in rows})
    labels = [row['label'] for row in rows]
    majority = Counter(labels).most_common(1)[0][1] / len(labels)
    report = {'rows': len(rows), 'inputs': len(inputs), 'majorityBaseline': round(majority, 3), 'variants': {}}
    for variant in ('input', 'input_facts', 'input_facts_sanity'):
        hits, per_fold, predictions = 0, {}, []
        for held in inputs:
            train_rows = [row for row in rows if row['input'] != held]
            test_rows = [row for row in rows if row['input'] == held]
            index, idf = build_vocab([texts(row, variant) for row in train_rows])
            x = np.stack([featurize(texts(row, variant), index, idf) for row in train_rows])
            y = np.array([CLASSES.index(row['label']) for row in train_rows])
            w, b = train(x, y)
            fold_hits = 0
            for row in test_rows:
                pred = int((featurize(texts(row, variant), index, idf)[None, :] @ w.T + b).argmax())
                fold_hits += int(CLASSES[pred] == row['label'])
                predictions.append((row['label'], CLASSES[pred]))
            hits += fold_hits
            per_fold[held] = fold_hits
        recalls = {}
        for name in ('accept', 'adjust'):
            truth = [pred for label, pred in predictions if label == name]
            recalls[name] = round(sum(1 for pred in truth if pred == name) / len(truth), 3) if truth else None
        report['variants'][variant] = {'cvAccuracy': round(hits / len(rows), 3),
                                       'classRecall': recalls,
                                       'perInput': per_fold,
                                       'pass': hits / len(rows) > majority and (recalls.get('adjust') or 0) > 0.25}
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
