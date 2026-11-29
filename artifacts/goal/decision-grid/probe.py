# -*- coding: utf-8 -*-
"""Does the condition vector actually drive the decision label? Group split by
scenario; compare full text, input-only, majority, and condition-shuffled."""
import json
import random
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
LABELS = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']


def text_of(row, with_condition=True):
    if not with_condition:
        return row['input']
    c = row['condition']
    return row['input'] + ' ' + ' '.join(f'{k}={v}' for k, v in c.items())


def fit(train, test, with_condition=True):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    x_train = vec.fit_transform([text_of(r, with_condition) for r in train])
    x_test = vec.transform([text_of(r, with_condition) for r in test])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced')
    clf.fit(x_train, [r['decision'] for r in train])
    pred = clf.predict(x_test).tolist()
    y = [r['decision'] for r in test]
    return {'acc': round(accuracy_score(y, pred), 3),
            'f1macro': round(f1_score(y, pred, average='macro', labels=LABELS), 3),
            'pred': dict(Counter(pred))}


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    train = [r for r in rows if r['split'] == 'train']
    test = [r for r in rows if r['split'] == 'test']
    majority = Counter(r['decision'] for r in train).most_common(1)[0][0]
    rng = random.Random(17)
    shuffled = [dict(r) for r in train]
    for r in shuffled:
        r['condition'] = dict(rng.choice(train)['condition'])
    out = {'rows': {'train': len(train), 'test': len(test)},
           'majority': {'label': majority,
                        'acc': round(sum(1 for r in test if r['decision'] == majority) / len(test), 3)},
           'full': fit(train, test, True),
           'inputOnly': fit(train, test, False),
           'conditionShuffledTrain': fit(shuffled, test, True)}
    (HERE / 'probe.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
