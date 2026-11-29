# -*- coding: utf-8 -*-
"""Cross-world NPC ranking: train on real-template sets (T70/T65), test on the
three new worlds. Compare with a lexical-overlap baseline and chance."""
import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load_scale():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value-scale/rows.jsonl', encoding='utf8')
            if l.strip()]
    return [{'state': r['context'] + '。' + r['goal'] + '。' + r['actorName'],
             'cands': [c['action'] for c in r['candidates']], 'choice': r['choice'],
             'split': r['split']} for r in rows]


def load_real():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value-real/rows.jsonl', encoding='utf8')
            if l.strip()]
    return [{'state': r['context'] + '。' + r['goal'] + '。' + r['actorName'],
             'cands': [c['action'] for c in r['candidates']], 'choice': r['choice'],
             'split': r['split']} for r in rows]


def load_base():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value/rows.jsonl', encoding='utf8')
            if l.strip()]
    return [{'state': r['state'] + '。' + r.get('goal', '') + '。' + r.get('actor', ''),
             'cands': [c['action'] for c in r['candidates']], 'choice': r['choice'],
             'split': r['split']} for r in rows]


def load_cross():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    return [{'world': r['world'],
             'state': r['context'] + '。' + r['goal'] + '。' + r['actorName'],
             'cands': [c['action'] for c in r['candidates']], 'choice': r['choice']} for r in rows]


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


def grams(text):
    text = re.sub(r'\s+', '', text)
    return {text[i:i + 2] for i in range(len(text) - 1)}


def lexical(s):
    goal = grams(s['state'])
    return max(s['cands'], key=lambda c: len(grams(c) & goal) / max(len(grams(c) | goal), 1))


def main():
    cross = load_cross()
    arms = {
        'scaleOnly': [s for s in load_scale() if s['split'] == 'train'],
        'scalePlusReal': [s for s in load_scale() if s['split'] == 'train'] +
                         [s for s in load_real() if s['split'] == 'train'],
        'baseOnly': [s for s in load_base() if s['split'] == 'train'],
    }
    out = {}
    for name, train_sets in arms.items():
        score = train(train_sets)
        out[name] = {w: round(sum(1 for s in cross if s['world'] == w and score(s) == s['choice']) /
                              max(sum(1 for s in cross if s['world'] == w), 1), 3)
                     for w in ('polar', 'inn', 'ship')}
        out[name]['all'] = round(sum(1 for s in cross if score(s) == s['choice']) / len(cross), 3)
        out[name]['trainSets'] = len(train_sets)
    out['lexical'] = {w: round(sum(1 for s in cross if s['world'] == w and lexical(s) == s['choice']) /
                               max(sum(1 for s in cross if s['world'] == w), 1), 3)
                      for w in ('polar', 'inn', 'ship')}
    out['lexical']['all'] = round(sum(1 for s in cross if lexical(s) == s['choice']) / len(cross), 3)
    out['chance'] = 1 / 3
    out['rows'] = len(cross)
    (HERE / 'probe-crossworld.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
