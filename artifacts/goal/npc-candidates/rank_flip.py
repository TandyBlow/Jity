"""S30b flip screen: would a learned value model change the rule's top pick?

Train on the 1153 exact-pair actions with the feature subset present in the
candidate log (verb/task/object/target/location/stage/delegated), then score the
top-5 candidates of the 6-turn space run and compare argmax with the rule's
top-1. Labels are the settlement classifier's opinions (S30b caveat); this is a
screening experiment, not a shippable ranker.
"""
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import Ridge

HERE = Path(__file__).resolve().parent
DATA = Path('D:/others/Jity-semantic/artifacts/goal/action-value-v1/action-value-v1.jsonl')
EVIDENCE = Path('D:/others/Jity-semantic/results/product/evidence/smoke-candidates2-space-extra6-20261129.json')
LINE = re.compile(r'\[world-local space-candidates\] (\w+) n=(\d+) (.+)$')
PROGRESS = {'achieved': 2.0, 'partial': 1.0, 'failed': 0.0, 'blocked': 0.0}


def features(row):
    def norm(value):
        if isinstance(value, float) and value != value:
            return None
        return None if value in (None, '-', '') else str(value)
    out = {
        'verb': norm(row.get('verb')), 'task': norm(row.get('task')),
        'object': norm(row.get('object')), 'target': norm(row.get('target')),
        'location': norm(row.get('location')), 'stage': norm(row.get('planStage', row.get('stage'))),
    }
    # DictVectorizer encodes None as NaN in this sklearn version; omit missing.
    return {key: value for key, value in out.items() if value is not None} | (
        {'delegated': 'yes'} if row.get('delegated') else {}
    )


def parse_rows(body):
    out = []
    for part in body.split('|'):
        fields = part.split('/')
        if len(fields) != 8:
            continue
        verb, task, stage, location, obj, target, delegated, score = fields
        out.append({
            'verb': verb, 'task': task, 'stage': stage, 'location': location,
            'object': obj, 'target': target, 'delegated': delegated == 'D', 'score': float(score),
        })
    return out


def main():
    rows = [json.loads(line) for line in DATA.read_text(encoding='utf-8').splitlines() if line.strip()]
    train = [row for row in rows if row.get('label') in PROGRESS]
    vec = DictVectorizer()
    matrix = vec.fit_transform([features(row) for row in train])
    target = np.array([PROGRESS[row['label']] for row in train])
    model = Ridge(alpha=1.0)
    model.fit(matrix, target)

    evidence = json.loads(EVIDENCE.read_text(encoding='utf-8'))
    decisions = []
    for turn in evidence.get('turns') or []:
        for line in turn.get('console') or []:
            match = LINE.search(line)
            if match:
                decisions.append({'actor': match.group(1), 'rows': parse_rows(match.group(3))})
    flips, ties, scored = [], 0, 0
    examples = []
    for decision in decisions:
        candidates = decision['rows']
        if len(candidates) < 2:
            continue
        rule_top = max(range(len(candidates)), key=lambda i: candidates[i]['score'])
        predictions = model.predict(vec.transform([features(row) for row in candidates]))
        model_top = int(np.argmax(predictions))
        scored += 1
        if abs(predictions[model_top] - predictions[rule_top]) < 1e-9:
            ties += 1
        if model_top != rule_top:
            flips.append((decision['actor'], candidates[rule_top], candidates[model_top], float(predictions[rule_top]), float(predictions[model_top])))
            if len(examples) < 8:
                examples.append({
                    'actor': decision['actor'],
                    'rule': {k: candidates[rule_top][k] for k in ('verb', 'task', 'location', 'object', 'target')},
                    'model': {k: candidates[model_top][k] for k in ('verb', 'task', 'location', 'object', 'target')},
                    'rule_pred': round(float(predictions[rule_top]), 2),
                    'model_pred': round(float(predictions[model_top]), 2),
                })
    report = {
        'train_rows': len(train),
        'decisions': scored,
        'flipRate': round(len(flips) / max(1, scored), 3),
        'flips': len(flips),
        'exactTies': ties,
        'flipByRuleVerb': Counter(row[1]['verb'] for row in flips).most_common(),
        'examples': examples,
    }
    (HERE / 'flip-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
