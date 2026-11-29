# -*- coding: utf-8 -*-
"""T87: eventType classifier trained on T56 events, tested on T56 held-out and on
the 33 T60 runtime contexts (labels: 32 neutral, 1 expected_danger)."""
import json
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load56():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-transition/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['event'] + '。' + r['baseline']['personality'], 'y': r['eventType'],
             'split': r['split']} for r in rows]


def load60():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-runtime/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['input'], 'y': r['label']['eventType']} for r in rows]


def run(balanced):
    t56, t60 = load56(), load60()
    train = [r for r in t56 if r['split'] == 'train']
    test = [r for r in t56 if r['split'] == 'test']
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform([r['text'] for r in train])
    clf = LogisticRegression(max_iter=3000,
                             class_weight='balanced' if balanced else None).fit(x, [r['y'] for r in train])
    p56 = clf.predict(vec.transform([r['text'] for r in test]))
    p60 = clf.predict(vec.transform([r['text'] for r in t60]))
    return {
        'arm': 'balanced' if balanced else 'plain',
        't56Acc': round(accuracy_score([r['y'] for r in test], p56), 3),
        't56MacroF1': round(f1_score([r['y'] for r in test], p56, average='macro'), 3),
        't60Acc': round(accuracy_score([r['y'] for r in t60], p60), 3),
        't60Majority': round(sum(1 for r in t60 if r['y'] == 'neutral') / len(t60), 3),
        't60Pred': dict(Counter(p60)),
        't60PositiveHit': bool(p60[[i for i, r in enumerate(t60) if r['y'] == 'expected_danger'][0]]
                               == 'expected_danger'),
    }


def main():
    out = {'rows': {'t56': 170, 't60': 33}, 'arms': [run(True), run(False)]}
    (HERE / 'probe-eventtype.json').write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                               encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
