# -*- coding: utf-8 -*-
"""Can expected (none/partial/full/wrong) be predicted from before+event+
proposal? Group split by scene; compare with the 25% majority baseline."""
import json
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
LABELS = ['none', 'partial', 'full', 'wrong']


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    train = [r for r in rows if r['split'] == 'train']
    test = [r for r in rows if r['split'] == 'test']
    y = [r['judgment']['expected'] for r in test]
    majority = Counter(r['judgment']['expected'] for r in train).most_common(1)[0][0]
    out = {'rows': {'train': len(train), 'test': len(test)},
           'majority': {'label': majority, 'acc': round(sum(1 for v in y if v == majority) / len(y), 3)}}
    views = {'full': lambda r: f"{r['before']} {r['event']} {r['proposal']['entity']} {r['proposal']['change']}",
             'beforeEvent': lambda r: f"{r['before']} {r['event']}",
             'proposal': lambda r: f"{r['proposal']['entity']} {r['proposal']['change']}"}
    for name, view in views.items():
        vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
        clf = LogisticRegression(max_iter=2000, class_weight='balanced')
        clf.fit(vec.fit_transform([view(r) for r in train]), [r['judgment']['expected'] for r in train])
        pred = clf.predict(vec.transform([view(r) for r in test])).tolist()
        out[name] = {'acc': round(accuracy_score(y, pred), 3),
                     'f1macro': round(f1_score(y, pred, average='macro', labels=LABELS), 3),
                     'pred': dict(Counter(pred))}
    (HERE / 'probe.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
