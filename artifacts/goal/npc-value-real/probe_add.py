# -*- coding: utf-8 -*-
"""Does adding real-template NPC sets improve ranking on real-template test sets?
Pointwise char LR: chosen candidate = 1, others = 0; pick argmax per set."""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load_base():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value/rows.jsonl', encoding='utf8')
            if l.strip()]
    return [{'state': r['state'] + '。' + r.get('goal', '') + '。' + r.get('actor', ''),
             'cands': [c['action'] for c in r['candidates']], 'choice': r['choice'],
             'split': r['split']} for r in rows]


def load_real():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    return [{'state': r['context'] + '。' + r['goal'] + '。' + r['actorName'],
             'cands': [c['action'] for c in r['candidates']], 'choice': r['choice'],
             'split': r['split']} for r in rows]


def train(sets):
    texts, ys = [], []
    for s in sets:
        for c in s['cands']:
            texts.append(s['state'] + '。' + c)
            ys.append(1 if c == s['choice'] else 0)
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform(texts)
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, ys)
    return lambda s: max(s['cands'], key=lambda c: clf.decision_function(
        vec.transform([s['state'] + '。' + c]))[0])


def acc(score, sets):
    if not sets:
        return None
    return round(sum(1 for s in sets if score(s) == s['choice']) / len(sets), 3), len(sets)


def main():
    base, real = load_base(), load_real()
    arms = {
        'baseOnly': [s for s in base if s['split'] == 'train'],
        'basePlusReal': [s for s in base if s['split'] == 'train'] + [s for s in real if s['split'] == 'train'],
        'realOnly': [s for s in real if s['split'] == 'train'],
    }
    out = {}
    for name, train_sets in arms.items():
        score = train(train_sets)
        out[name] = {'realTest': acc(score, [s for s in real if s['split'] == 'test']),
                     'baseTest': acc(score, [s for s in base if s['split'] == 'test']),
                     'trainSets': len(train_sets)}
    out['note'] = ('top-1 choice accuracy; real train 31/test 9 sets; base train 79/test 21. '
                   'Base states are long authored descriptions, real contexts are short runtime-style.')
    (HERE / 'probe-add.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
