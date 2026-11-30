# -*- coding: utf-8 -*-
"""S55 pairwise baseline: char n-gram logistic probe over (fact, item, container).

This is the floor beside any trained model, not a product candidate: it tests
whether the pair representation carries the task at all. Splits follow
seed.json: scene A train, scene B dev, the three real turns test-only.
Baselines reported beside the probe: always-current-container (the 0.6B's
failure mode) and always-majority.
"""
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent


def load(name):
    return [json.loads(line) for line in (HERE / name).read_text(encoding='utf-8').splitlines() if line.strip()]


def pair_text(row):
    item = row['item']
    container = row['container']
    return f"{row['fact']} || 物品 {item['name']} || 容器 {container['name']}（{container['kind']}）"


def row_views(rows, pairs):
    by_row = {}
    for pair in pairs:
        by_row.setdefault(pair['rowId'], []).append(pair)
        views = []
    for row in rows:
        for item in row['items']:
            current = (item.get('position') or {}).get('containerId')
            candidates = by_row.get(row['id'], [])
            candidates = [p for p in candidates if p['item']['id'] == item['id']]
            target = [t['containerId'] for t in row['target'] if t['entityId'] == item['id']]
            views.append({'row': row, 'item': item, 'current': current,
                          'candidates': candidates, 'target': target[0] if target else None})
    return views


def main():
    rows = load('rows.jsonl')
    pairs = load('pairs.jsonl')
    train = [p for p in pairs if p['split'] == 'train']
    vectorizer = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    X = vectorizer.fit_transform([pair_text(p) for p in train])
    y = np.array([p['label'] for p in train])
    model = LogisticRegression(max_iter=2000, C=1.0, class_weight='balanced')
    model.fit(X, y)
    views = row_views(rows, pairs)
    report = {}
    for split in ('train', 'dev', 'test-only'):
        subset = [v for v in views if v['row']['split'] == split and v['candidates']]
        if not subset:
            continue
        pair_hits = pair_total = 0
        row_hits = echo_hits = negatives_ok = negatives = 0
        for view in subset:
            texts = [pair_text(p) for p in view['candidates']]
            scores = model.predict_proba(vectorizer.transform(texts))[:, 1]
            labels = [p['label'] for p in view['candidates']]
            pair_hits += sum(1 for s, l in zip(scores, labels) if (s >= 0.5) == bool(l))
            pair_total += len(labels)
            if view['target'] is None:
                negatives += 1
                negatives_ok += int(float(np.max(scores)) < 0.5)
                continue
            best = view['candidates'][int(np.argmax(scores))]['container']['id']
            row_hits += int(best == view['target'])
            echo_hits += int(best == view['current'])
        positives = len(subset) - negatives
        report[split] = {
            'rows': len(subset),
            'moveRows': positives,
            'negativeRows': negatives,
            'pairAccuracy': round(pair_hits / pair_total, 3) if pair_total else None,
            'rowTop1': round(row_hits / positives, 3) if positives else None,
            'echoCurrentRate': round(echo_hits / positives, 3) if positives else None,
            'negativesAbstained': f'{negatives_ok}/{negatives}',
        }
    # Baseline: always answer the current container (no move).
    for split in ('dev', 'test-only'):
        subset = [v for v in views if v['row']['split'] == split and v['candidates'] and v['target']]
        if subset:
            hits = sum(1 for v in subset if v['target'] == v['current'])
            report.setdefault(split, {})['alwaysCurrentRowTop1'] = round(hits / len(subset), 3)
    out = {'probe': 'char-ngram logistic (1-3), C=1.0, balanced',
           'trainPairs': len(train), 'positiveTrainPairs': int(y.sum()),
           'vocab': len(vectorizer.vocabulary_), 'splits': report}
    (HERE / 'probe-report.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
