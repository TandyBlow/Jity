# -*- coding: utf-8 -*-
"""Does adding two new worlds to training improve the third held-out world?
Train T49-train + the other two cross-world worlds; test the held-out world."""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIELDS = ('personality', 'sanity', 'tasks', 'knowledge', 'experience')
LABELS = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']


def text(r):
    return r['input'] + '。' + '；'.join(r['condition'][k] for k in FIELDS)


def main():
    t49 = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl', encoding='utf8')
           if l.strip()]
    t49_train = [r for r in t49 if r['split'] == 'train']
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    out = {}
    for held in ('space', 'siege', 'rig'):
        train = t49_train + [r for r in rows if r['world'] != held]
        test = [r for r in rows if r['world'] == held]
        vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=3000)
        x = vec.fit_transform([text(r) for r in train])
        clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(
            x, [r['decision'] for r in train])
        pred = clf.predict(vec.transform([text(r) for r in test])).tolist()
        out[held] = {'trainRows': len(train), 'testRows': len(test),
                     'acc': round(accuracy_score([r['decision'] for r in test], pred), 3),
                     'f1macro': round(f1_score([r['decision'] for r in test], pred,
                                               average='macro', labels=LABELS), 3)}
    (HERE / 'probe-diversity.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
