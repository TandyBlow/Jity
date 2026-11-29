# -*- coding: utf-8 -*-
"""T85: pairwise vs pointwise NPC ranking, trained on T70 real-template sets,
tested on the three T71 cross-world sets. Same features as T71's probe."""
import json
import re
from collections import defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load_scale():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value-scale/rows.jsonl', encoding='utf8')
            if l.strip()]
    return [{'state': r['context'] + '。' + r['goal'] + '。' + r['actorName'],
             'cands': r['candidates'], 'choice': r['choice'], 'split': r['split']} for r in rows]


def load_cross():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value-crossworld/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'world': r['world'],
             'state': r['context'] + '。' + r['goal'] + '。' + r['actorName'],
             'cands': r['candidates'], 'choice': r['choice']} for r in rows]


def grams(text):
    text = re.sub(r'\s+', '', text)
    return {text[i:i + 2] for i in range(len(text) - 1)}


def lexical(s):
    goal = grams(s['state'])
    return max(s['cands'], key=lambda c: len(grams(c['action']) & goal) /
               max(len(grams(c['action']) | goal), 1))['action']


def fit_vec(sets):
    texts = [s['state'] + '。' + c['action'] for s in sets for c in s['cands']]
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    vec.fit(texts)
    return vec


def arm_pointwise(train_sets):
    vec = fit_vec(train_sets)
    texts, ys = [], []
    for s in train_sets:
        for c in s['cands']:
            texts.append(s['state'] + '。' + c['action'])
            ys.append(1 if c['action'] == s['choice'] else 0)
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(vec.transform(texts), ys)
    return lambda s: max(s['cands'], key=lambda c: clf.decision_function(
        vec.transform([s['state'] + '。' + c['action']]))[0])['action']


def arm_pairwise(train_sets, hard=False):
    vec = fit_vec(train_sets)
    diffs, ys = [], []
    for s in train_sets:
        xs = {c['action']: vec.transform([s['state'] + '。' + c['action']]) for c in s['cands']}
        pos = xs[s['choice']]
        for c in s['cands']:
            if c['action'] == s['choice']:
                continue
            if hard and c.get('reasonable', 5) < 4:
                continue
            d = pos - xs[c['action']]
            diffs.append(d)
            ys.append(1)
            diffs.append(-d)
            ys.append(0)
    if not diffs:
        return arm_pointwise(train_sets)
    clf = LogisticRegression(max_iter=3000, fit_intercept=False)
    from scipy.sparse import vstack
    clf.fit(vstack(diffs), ys)
    return lambda s: max(s['cands'], key=lambda c: clf.decision_function(
        vec.transform([s['state'] + '。' + c['action']]))[0])['action']


def evaluate(score, cross):
    per = defaultdict(lambda: [0, 0])
    ok = 0
    for s in cross:
        hit = score(s) == s['choice']
        per[s['world']][0] += hit
        per[s['world']][1] += 1
        ok += hit
    out = {w: round(a / n, 3) for w, (a, n) in per.items()}
    out['all'] = round(ok / len(cross), 3)
    return out


def main():
    scale = [s for s in load_scale() if s['split'] == 'train']
    cross = load_cross()
    out = {
        'trainSets': len(scale),
        'rows': len(cross),
        'pointwise': evaluate(arm_pointwise(scale), cross),
        'pairwise': evaluate(arm_pairwise(scale), cross),
        'pairwiseHard': evaluate(arm_pairwise(scale, hard=True), cross),
        'lexical': evaluate(lexical, cross),
        'chance': 0.333,
    }
    (HERE / 'probe-pairwise.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
