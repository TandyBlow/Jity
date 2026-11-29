"""S49 control: char-ngram logistic regression on the same T56 rows.

Same split and labels as train_psyche_minirbt.py; no tuning on the test rows.
"""
import json
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
ROWS = Path('D:/others/Jity/artifacts/goal/psyche-transition/rows.jsonl')
OUT = HERE / 'psyche-lr.json'
SEVERITY = ['zero', 'small', 'severe', 'death', 'positive']


def severity(delta):
    if delta == 0:
        return 'zero'
    if delta > 0:
        return 'positive'
    if delta >= -2:
        return 'small'
    if delta >= -8:
        return 'severe'
    return 'death'


def text_of(row):
    base = row['baseline']
    return (f"人格：{base['personality']} 理智：{base['sanity']}"
            f" 关系：{base.get('relationships', '')} 事件：{row['event']}")


def run(train, test, label):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    matrix = vec.fit_transform([text_of(row) for row in train])
    model = LogisticRegression(max_iter=3000, class_weight='balanced').fit(matrix, [label(row) for row in train])
    pred = model.predict(vec.transform([text_of(row) for row in test])).tolist()
    true = [label(row) for row in test]
    labels = sorted(set(true))
    confusion = {a: {b: sum(1 for x, y in zip(true, pred) if x == a and y == b) for b in labels} for a in labels}
    return {
        'acc': round(accuracy_score(true, pred), 3),
        'macro_f1': round(f1_score(true, pred, average='macro'), 3),
        'pred': dict(Counter(pred)), 'true': dict(Counter(true)), 'confusion': confusion,
    }


def main():
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    train = [row for row in rows if row['split'] == 'train']
    test = [row for row in rows if row['split'] == 'test']
    report = {
        'rows': {'train': len(train), 'test': len(test)},
        'test_majority_update': round(max(Counter(row['judgment']['update'] for row in test).values()) / len(test), 3),
        'test_majority_severity': round(max(Counter(severity(row['judgment']['sanityDelta']) for row in test).values()) / len(test), 3),
        'update': run(train, test, lambda row: row['judgment']['update']),
        'severity': run(train, test, lambda row: severity(row['judgment']['sanityDelta'])),
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
