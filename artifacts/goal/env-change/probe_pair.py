# -*- coding: utf-8 -*-
"""Pairwise surface features (entity/change overlap with event) on the
counterfactual batch: is the task learnable when the input represents the
comparison, rather than raw bag-of-chars?"""
import json
import re
from pathlib import Path

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent


def grams(text):
    return {text[i:i + 2] for i in range(len(text) - 1)}


def overlap(a, b):
    ga, gb = grams(a), grams(b)
    return len(ga & gb) / len(ga | gb) if ga | gb else 0.0


def features(row):
    event = row['event']
    entity = row['proposal']['entity']
    change = row['proposal']['change']
    return [overlap(entity, event), overlap(change, event), overlap(entity + change, event),
            len(entity) / max(1, len(event)), len(change) / max(1, len(event)),
            1.0 if re.search(r'全部|完全|彻底|仍然|依旧|没有|未|不', change) else 0.0]


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows-counterfactual.jsonl', encoding='utf8') if line.strip()]
    train = [r for r in rows if r['split'] == 'train']
    test = [r for r in rows if r['split'] == 'test']
    clf = LogisticRegression(max_iter=3000, class_weight='balanced')
    clf.fit([features(r) for r in train], [r['judgment']['expected'] for r in train])
    pred = clf.predict([features(r) for r in test]).tolist()
    y = [r['judgment']['expected'] for r in test]
    out = {'rows': {'train': len(train), 'test': len(test)},
           'majority': round(max(sum(1 for r in train if r['judgment']['expected'] == k)
                                 for k in ('full', 'none', 'wrong')) / len(train), 3),
           'pairFeatures': {'acc': round(accuracy_score(y, pred), 3),
                            'f1macro': round(f1_score(y, pred, average='macro',
                                                     labels=['full', 'none', 'wrong']), 3),
                            'pred': {k: pred.count(k) for k in ('full', 'none', 'wrong')}}}
    (HERE / 'probe-pair.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
