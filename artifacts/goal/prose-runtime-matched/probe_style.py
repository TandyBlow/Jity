# -*- coding: utf-8 -*-
"""T62 pilot: can content features pick the defective side when style is held
constant by construction? Compare char n-grams with a style-only baseline under
leave-one-turn-out CV."""
import json
import re
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
ROWS = HERE / 'rows.jsonl'
QUOTES = ('“', '”', '「', '」')


def style_features(text):
    paras = [p for p in text.split('\n') if p.strip()]
    sents = [s for s in re.split(r'[。！？]', text) if s.strip()]
    lens = [len(s) for s in sents] or [0]
    quoted = sum(1 for ch in text if ch in QUOTES) / 2
    return [
        len(text), len(paras), len(sents),
        text.count('，'), text.count('。'), text.count('！'), text.count('？'),
        text.count('、'), text.count('：'), text.count('；'), quoted,
        text.count('我'), text.count('他'), text.count('她'), text.count('你'),
        text.count('的'), text.count('了'), text.count('着'), text.count('是'),
        sum(lens) / len(lens), max(lens),
    ]


def fit_predict(train, test, kind):
    if kind == 'content':
        vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=5000)
        x_train = vec.fit_transform([t for t, _ in train])
        x_test = vec.transform([t for t, _ in test])
    else:
        vec = StandardScaler()
        x_train = vec.fit_transform([style_features(t) for t, _ in train])
        x_test = vec.transform([style_features(t) for t, _ in test])
    clf = LogisticRegression(C=2.0, max_iter=2000)
    clf.fit(x_train, [y for _, y in train])
    return clf.decision_function(x_test), clf


def main():
    rows = [json.loads(l) for l in open(ROWS, encoding='utf8') if l.strip()]
    out = {}
    for kind in ('content', 'style'):
        correct = 0
        for i, r in enumerate(rows):
            train = [(x['accept'], 0) for j, x in enumerate(rows) if j != i]
            train += [(x['reject'], 1) for j, x in enumerate(rows) if j != i]
            score, _ = fit_predict(train, [(r['accept'], 0), (r['reject'], 1)], kind)
            correct += int(score[1] > score[0])
        out[kind] = {'pairAcc': round(correct / len(rows), 3), 'rows': len(rows)}
    # in-sample context
    for kind in ('content', 'style'):
        train = [(t, y) for r in rows for t, y in ((r['accept'], 0), (r['reject'], 1))]
        score, _ = fit_predict(train, train, kind)
        pred = [int(s > 0) for s in score]
        out[kind]['inSampleAcc'] = round(float(np.mean([p == y for p, (_, y) in zip(pred, train)])), 3)
    (HERE / 'probe-style.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
