# -*- coding: utf-8 -*-
"""T94: add 20 authored runtime stress positives to the T88 mixed gate and test
on T60 test-scenario (1 positive), T56 held-out and T64."""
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


def load64():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-crossworld/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['event'] + '。' + str(r['baseline'].get('personality', '')),
             'y': 1 if r['judgment']['update'] == 'yes' else 0} for r in rows]


def load_pos():
    rows = [json.loads(l) for l in open(ROOT / '.local/model-eval/runtime-pos.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['text'], 'y': 1, 'id': r['id']} for r in rows]


def run(train, t56_test, t60_test, t64):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform([r['text'] for r in train])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['y'] for r in train])

    def ev(rows):
        p = clf.predict(vec.transform([r['text'] for r in rows]))
        return {'n': len(rows), 'trueYes': sum(r['y'] for r in rows), 'predYes': int(sum(p)),
                'acc': round(sum(int(v) == r['y'] for v, r in zip(p, rows)) / len(rows), 3),
                'predYesIds': [r.get('id', f'row{i}') for i, (r, v) in enumerate(zip(rows, p))
                               if int(v) == 1]}

    return {'t56Test': ev(t56_test), 't60Test': ev(t60_test), 't64': ev(t64)}


def main():
    t56, t60, t64 = load56(), load60(), load64()
    t56_train = [r for r in t56 if r['split'] == 'train']
    t60_neg = [r for r in t60 if r['split'] == 'train-run']
    pos = load_pos()
    out = {
        'runtimePos': len(pos),
        'mixedT88': run(t56_train + t60_neg, [r for r in t56 if r['split'] == 'test'],
                        [r for r in t60 if r['split'] == 'test-scenario'], t64),
        'mixedPlusPos': run(t56_train + t60_neg + pos, [r for r in t56 if r['split'] == 'test'],
                            [r for r in t60 if r['split'] == 'test-scenario'], t64),
    }
    (HERE / 'probe-runtime-pos.json').write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                 encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
