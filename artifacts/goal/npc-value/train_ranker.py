"""S50: rank legal NPC candidates with the data Agent's npc-value labels.

100 sets / 400 candidates (79 train / 21 test), assistant labels for
reasonable/executable/taskGain/risk and a chosen action. Model: char 1-3 gram
TF-IDF + binary logistic regression on (state, goal, candidate) -> chosen,
exported as JSON for the browser ranker. The program template order stays the
control.
"""
import json
import hashlib
import shutil
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = Path('D:/others/Jity/artifacts/goal/npc-value/rows.jsonl')
WEIGHTS = ROOT / 'frontend/public/micro/npc-ranker-lr.json'
FIXTURE = ROOT / 'frontend/src/lib/world-engine/local/micro/npc-ranker-test-fixture.json'


def text_of(row, candidate):
    return (f"世界：{row['world']} 状态：{row['state']} 角色：{row['actor']}"
            f" 目标：{row['goal']} 候选：{candidate['action']}")


def main():
    raw = SOURCE.read_bytes()
    rows = [json.loads(line) for line in raw.decode('utf-8').splitlines() if line.strip()]
    train = [row for row in rows if row['split'] == 'train']
    test = [row for row in rows if row['split'] == 'test']
    texts, labels = [], []
    for row in train:
        for candidate in row['candidates']:
            texts.append(text_of(row, candidate))
            labels.append(1 if candidate['action'] == row['choice'] else 0)
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    matrix = vec.fit_transform(texts)
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(matrix, labels)

    def score(row, candidate):
        return float(clf.decision_function(vec.transform([text_of(row, candidate)]))[0])

    misses, correct = [], 0
    for row in test:
        scores = [score(row, candidate) for candidate in row['candidates']]
        pick = row['candidates'][int(np.argmax(scores))]['action']
        if pick == row['choice']:
            correct += 1
        else:
            misses.append({'id': row['id'], 'choice': row['choice'], 'pick': pick})
    report = {
        'data': {'source': str(SOURCE), 'sha256': hashlib.sha256(raw).hexdigest(), 'rows': len(rows),
                 'train': len(train), 'test': len(test), 'candidates': sum(len(row['candidates']) for row in rows)},
        'model': {'kind': 'char-1-3 tfidf + binary logistic regression',
                  'vocabulary': len(vec.vocabulary_), 'parameters': int(np.size(clf.coef_) + np.size(clf.intercept_))},
        'test': {'choice_accuracy': round(correct / len(test), 3),
                 'random': round(float(np.mean([1 / len(row['candidates']) for row in test])), 3),
                 'misses': misses},
    }
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    shutil.copyfile(SOURCE, HERE / 'rows.jsonl')
    weights = {
        'format': 'npc-ranker-lr-v1',
        'terms': vec.get_feature_names_out().tolist(),
        'idf': [float(value) for value in vec.idf_],
        'coef': [float(value) for value in clf.coef_[0]],
        'intercept': float(clf.intercept_[0]),
        'meta': {'trainSets': len(train), 'choiceAccuracy': report['test']['choice_accuracy']},
    }
    WEIGHTS.write_text(json.dumps(weights, ensure_ascii=False), encoding='utf-8')
    fixture = []
    for row in test:
        scores = [score(row, candidate) for candidate in row['candidates']]
        fixture.append({
            'id': row['id'], 'world': row['world'], 'state': row['state'], 'actor': row['actor'],
            'goal': row['goal'], 'choice': row['choice'],
            'candidates': [{'text': candidate['action'], 'score': round(value, 6)}
                           for candidate, value in zip(row['candidates'], scores)],
        })
    FIXTURE.write_text(json.dumps(fixture, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print('weights bytes', WEIGHTS.stat().st_size)


if __name__ == '__main__':
    main()
