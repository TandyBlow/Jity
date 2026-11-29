# -*- coding: utf-8 -*-
"""T95: train the gate with runtime positives set 1, test detection on held-out
runtime positives set 2 plus the T60 runtime split."""
import json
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
    return [{'text': r['input'], 'y': 1 if r['label']['update'] == 'yes' else 0,
             'split': r['split'], 'id': r['id']} for r in rows]


def load_pos(path, prefix):
    rows = [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]
    return [{'text': r['text'], 'y': 1, 'id': r['id']} for r in rows]


def main():
    t56, t60 = load56(), load60()
    pos1 = load_pos(ROOT / 'artifacts/goal/sanity-runtime-transfer/runtime-pos.jsonl', 'rp')
    pos2 = load_pos(ROOT / '.local/model-eval/runtime-pos-2.jsonl', 'rp2')
    train = ([r for r in t56 if r['split'] == 'train']
             + [r for r in t60 if r['split'] == 'train-run'] + pos1)
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform([r['text'] for r in train])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['y'] for r in train])

    def ev(rows):
        p = clf.predict(vec.transform([r['text'] for r in rows]))
        return {'n': len(rows), 'trueYes': sum(r['y'] for r in rows), 'predYes': int(sum(p)),
                'acc': round(sum(int(v) == r['y'] for v, r in zip(p, rows)) / len(rows), 3),
                'missIds': [r.get('id', i) for i, (r, v) in enumerate(zip(rows, p))
                            if r['y'] == 1 and int(v) == 0]}

    out = {'pos1Train': len(pos1), 'pos2Test': len(pos2),
           't56Test': ev([r for r in t56 if r['split'] == 'test']),
           't60Test': ev([r for r in t60 if r['split'] == 'test-scenario']),
           'pos2': ev(pos2)}
    (HERE / 'probe-runtime-pos2.json').write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                  encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
