# -*- coding: utf-8 -*-
"""T98: add real T61 runtime negatives (shard 1) to the gate; test the fire rate
on held-out T61 shard 2, plus T60 and T56."""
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


def load_pos(path):
    rows = [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]
    return [{'text': r['text'], 'y': 1} for r in rows]


def load_t61_labels(shard):
    acts = {json.loads(l)['id']: json.loads(l)['action']
            for l in open(ROOT / f'.local/model-eval/t98-label-{shard}.jsonl', encoding='utf8') if l.strip()}
    labels = [json.loads(l) for l in open(ROOT / f'.local/model-eval/t98-label-out-{shard}.jsonl',
                                          encoding='utf8') if l.strip()]
    return [{'text': acts[r['id']], 'y': 1 if r['update'] == 'yes' else 0, 'id': r['id']}
            for r in labels]


def fit(train):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform([r['text'] for r in train])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['y'] for r in train])
    return vec, clf


def ev(vec, clf, rows):
    p = clf.predict(vec.transform([r['text'] for r in rows]))
    return {'n': len(rows), 'trueYes': sum(r['y'] for r in rows), 'predYes': int(sum(p)),
            'acc': round(sum(int(v) == r['y'] for v, r in zip(p, rows)) / len(rows), 3)}


def main():
    t56, t60 = load56(), load60()
    base = ([r for r in t56 if r['split'] == 'train']
            + [r for r in t60 if r['split'] == 'train-run']
            + load_pos(ROOT / 'artifacts/goal/sanity-runtime-transfer/runtime-pos.jsonl')
            + load_pos(ROOT / 'artifacts/goal/sanity-runtime-transfer/runtime-pos-2.jsonl'))
    t61a, t61b = load_t61_labels(1), load_t61_labels(2)
    t56_test = [r for r in t56 if r['split'] == 'test']
    t60_test = [r for r in t60 if r['split'] == 'test-scenario']
    out = {}
    for name, extra in (('t95', []), ('plusT61a', t61a)):
        vec, clf = fit(base + extra)
        out[name] = {'train': len(base) + len(extra),
                     't61bHeldout': ev(vec, clf, t61b),
                     't60Test': ev(vec, clf, t60_test),
                     't56Test': ev(vec, clf, t56_test)}
    (HERE / 'probe-t98.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
