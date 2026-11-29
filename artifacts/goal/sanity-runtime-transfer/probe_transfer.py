# -*- coding: utf-8 -*-
"""T86: train the sanity update gate on T56 authored events, test on T56 held-out
and on the 33 real runtime recalc contexts (T60). Text-only features."""
import json
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load56():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-transition/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['event'] + '。' + r['baseline']['personality'],
             'y': 1 if r['judgment']['update'] == 'yes' else 0, 'split': r['split']} for r in rows]


def load60():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-runtime/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['input'], 'y': 1 if r['label']['update'] == 'yes' else 0} for r in rows]


def main():
    t56, t60 = load56(), load60()
    train = [r for r in t56 if r['split'] == 'train']
    test = [r for r in t56 if r['split'] == 'test']
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform([r['text'] for r in train])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['y'] for r in train])

    def predict(rows):
        p = clf.predict(vec.transform([r['text'] for r in rows]))
        return sum(int(v) == r['y'] for v, r in zip(p, rows)) / len(rows), int(sum(p))

    t56_acc, _ = predict(test)
    t60_acc, t60_yes = predict(t60)
    out = {
        'train': len(train), 't56Test': len(test), 't60': len(t60),
        't56TrainYes': Counter(r['y'] for r in train)[1],
        't56TestYes': Counter(r['y'] for r in test)[1],
        't56TestAcc': round(t56_acc, 3),
        't60Acc': round(t60_acc, 3),
        't60MajorityAcc': round(sum(1 for r in t60 if r['y'] == 0) / len(t60), 3),
        't60PredictedYes': t60_yes,
        't60TrueYes': sum(r['y'] for r in t60),
    }
    (HERE / 'probe-transfer.json').write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                              encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
