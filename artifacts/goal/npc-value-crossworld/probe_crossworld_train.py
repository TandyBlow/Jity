# -*- coding: utf-8 -*-
"""Does cross-world training data fix the T71 failure? Leave-one-world-out over
the three T71 worlds: train on drill-world sets + the other two worlds, test the
held-out world; compare with drill-only and the lexical baseline."""
import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load_drill():
    sets = []
    for rel in ('artifacts/goal/npc-value-scale/rows.jsonl', 'artifacts/goal/npc-value-real/rows.jsonl'):
        for line in open(ROOT / rel, encoding='utf8'):
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get('split') != 'train':
                continue
            sets.append({'state': r['context'] + '。' + r['goal'] + '。' + r['actorName'],
                         'cands': [c['action'] for c in r['candidates']], 'choice': r['choice']})
    return sets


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


def acc(score, sets):
    return round(sum(1 for s in sets if score(s) == s['choice']) / len(sets), 3), len(sets)


def main():
    drill, cross = load_drill(), load_cross()
    out = {}
    for held in ('polar', 'inn', 'ship'):
        others = [s for s in cross if s['world'] != held]
        test = [s for s in cross if s['world'] == held]
        arms = {
            'drillOnly': drill,
            'crossOthersOnly': others,
            'drillPlusCrossOthers': drill + others,
        }
        out[held] = {name: acc(train(sets), test) for name, sets in arms.items()}
        out[held]['lexical'] = acc(lexical, test)
        out[held]['trainSizes'] = {name: len(sets) for name, sets in arms.items()}
    (HERE / 'probe-crossworld-train.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
