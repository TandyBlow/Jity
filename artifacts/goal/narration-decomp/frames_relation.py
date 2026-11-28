# -*- coding: utf-8 -*-
"""N36: how much of the inter-clause relation is recoverable from the facts?
Maps each frame pattern to a relation label, then tests rule and logistic
predictions from fact-text markers on the same grouped split."""
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent

RELATIONS = ['dialogue', 'causal', 'contrast', 'sequence', 'negation', 'coordination']


def relation_of(pattern):
    if '低声说' in pattern or 'Q' in pattern:
        return 'dialogue'
    if '因为' in pattern or '所以' in pattern or '于是' in pattern:
        return 'causal'
    if '却' in pattern or '但' in pattern:
        return 'contrast'
    if '先' in pattern or '后来' in pattern:
        return 'sequence'
    if '没有' in pattern or '不' in pattern:
        return 'negation'
    return 'coordination'


MARKERS = {
    'quote': '‘“「',
    'contrast': '却但可是然而',
    'causal': '因为所以于是因此',
    'sequence': '先后后来然后接着',
    'negation': '没有不没未',
    'also': '也又才便就',
}


def row_features(row):
    text = '；'.join(row['facts'])
    feats = {f'mark_{k}': float(any(ch in text for ch in v)) for k, v in MARKERS.items()}
    feats['facts'] = str(min(len(row['facts']), 3))
    feats['persons'] = str(min(sum(text.count(n) for n in ['路明非', '诺诺', '芬格尔', '秦越', '阿豹', '楚子航', '凯撒', '顾岚', '林亦舟', '苏茜', '唐骁', '周映', '沈澄', '富山雅史', '曼施坦因']), 4))
    feats['len'] = str(min(len(text) // 20, 6))
    return feats


def main():
    rows = [json.loads(l) for l in open(HERE / 'frames-v2-all.jsonl', encoding='utf8') if l.strip()]
    for r in rows:
        r['relation'] = relation_of(r['pattern'])
    groups = defaultdict(list)
    for r in rows:
        groups['；'.join(r['facts'])].append(r)
    keys = sorted(groups)
    rng = random.Random(0)
    rng.shuffle(keys)
    n_test = max(1, int(len(keys) * 0.2))
    test_keys = set(keys[:n_test])
    train = [r for k in keys if k not in test_keys for r in groups[k]]
    test = [r for k in keys if k in test_keys for r in groups[k]]

    dist = Counter(r['relation'] for r in rows)
    print('relation distribution', dict(dist))
    majority = Counter(r['relation'] for r in train).most_common(1)[0][0]
    base = sum(1 for r in test if r['relation'] == majority) / len(test)
    # 规则基线：事实里出现哪种标记就选哪种关系（优先级同 relation_of）
    def rule(row):
        text = '；'.join(row['facts'])
        for rel, chars in (('dialogue', '‘“「'), ('causal', '因为所以于是'), ('contrast', '却但'), ('sequence', '先后来'), ('negation', '没有不')):
            if any(ch in text for ch in chars):
                return rel
        return 'coordination'
    rule_acc = sum(1 for r in test if rule(r) == r['relation']) / len(test)

    vec = DictVectorizer(sparse=True)
    X = vec.fit_transform([row_features(r) for r in train])
    y = np.array([RELATIONS.index(r['relation']) for r in train])
    model = LogisticRegression(max_iter=2000, class_weight='balanced').fit(X, y)
    pred = model.predict(vec.transform([row_features(r) for r in test]))
    model_acc = sum(1 for r, p in zip(test, pred) if RELATIONS[int(p)] == r['relation']) / len(test)
    out = {'rows': len(rows), 'train': len(train), 'test': len(test),
           'distribution': dict(dist), 'majority': majority, 'majorityAcc': round(base, 3),
           'ruleAcc': round(rule_acc, 3), 'modelAcc': round(model_acc, 3)}
    print(json.dumps(out, ensure_ascii=False))
    (HERE / 'frames-relation-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    for r, p in zip(test, pred):
        if RELATIONS[int(p)] != r['relation']:
            print('MISS', r['id'], r['pattern'], 'gold', r['relation'], 'pred', RELATIONS[int(p)], '|', r['facts'][0][:30])


if __name__ == '__main__':
    main()
