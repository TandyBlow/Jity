# -*- coding: utf-8 -*-
"""Train on injury-v1 train, evaluate on the hash test and the independent
cross-world rows. Reports per-slice binary accuracy for self_injured."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.linear_model import LogisticRegression

from probe import rule

HERE = Path(__file__).resolve().parent
KW = re.compile(r'伤|血|疼|痛|肿|破|裂|昏迷|晕|抽筋|烫|割|划|崴|扭|擦伤|淤青|绷带|石膏|缝|疤')


def load(path):
    return [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]


def binary(rows):
    pairs = [(r['labels']['self_injured'], r['text']) for r in rows if r['labels']['self_injured'] != 'unknown']
    return [a for a, _ in pairs], [t for _, t in pairs]


def slice_report(rows, pred):
    out = {}
    for name in sorted({r['slice'] for r in rows}):
        idx = [i for i, r in enumerate(rows) if r['slice'] == name and r['labels']['self_injured'] != 'unknown']
        if idx:
            y = [rows[i]['labels']['self_injured'] for i in idx]
            out[name] = round(accuracy_score(y, [pred[i] for i in idx]), 3)
    return out


def main():
    train = [r for r in load(HERE / 'injury-v1.jsonl') if r['split'] == 'train']
    test = [r for r in load(HERE / 'injury-v1.jsonl') if r['split'] == 'test']
    cross_path = HERE.parent / 'injury-crossworld' / 'rows.jsonl'
    cross = load(cross_path) if cross_path.exists() else []
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    x_train = vec.fit_transform([r['text'] for r in train])
    clf = LogisticRegression(max_iter=2000, class_weight='balanced')
    clf.fit(x_train, [r['labels']['self_injured'] for r in train])
    out = {'train': len(train)}
    for name, rows in (('test', test), ('crossworld', cross)):
        if not rows:
            continue
        pred = clf.predict(vec.transform([r['text'] for r in rows])).tolist()
        y = [r['labels']['self_injured'] for r in rows]
        out[name] = {'rows': len(rows), 'acc3': round(accuracy_score(y, pred), 3),
                     'binaryAcc': round(accuracy_score([r['labels']['self_injured'] for r in rows
                                                         if r['labels']['self_injured'] != 'unknown'],
                                                        [p for p, r in zip(pred, rows)
                                                         if r['labels']['self_injured'] != 'unknown']), 3),
                     'pred': dict(Counter(pred)), 'bySlice': slice_report(rows, pred),
                     'ruleBinary': round(accuracy_score(
                         [r['labels']['self_injured'] for r in rows if r['labels']['self_injured'] != 'unknown'],
                         [rule(r['text'], True) for r in rows if r['labels']['self_injured'] != 'unknown']), 3)}
    (HERE / 'crossworld.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
