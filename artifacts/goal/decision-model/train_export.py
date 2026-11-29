"""S48: train the protagonist decision model on the data Agent's condition grid.

Input: artifacts/goal/decision-grid/rows.jsonl on the agent branch (120 rows,
24 scenarios x 5 conditions, assistant labels, scenario-grouped 95/25 split).
Model: char 1-3 gram TF-IDF + multinomial logistic regression (43k weights),
exported as JSON for the browser scorer. The program rule in
micro/protagonist.ts stays the recorded control arm.
"""
import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT_ROWS = Path('D:/others/Jity/artifacts/goal/decision-grid/rows.jsonl')
LABELS = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']


def text_of(row):
    condition = row['condition']
    return row['input'] + ' ' + ' '.join(f'{key}={value}' for key, value in condition.items())


def ts_scores(terms, idf, coef, intercept, text):
    """Replicate the browser scorer: sorted feature indices, float64 accumulation."""
    index = {term: i for i, term in enumerate(terms)}
    counts = Counter()
    lowered = text.lower()
    for n in (1, 2, 3):
        for i in range(len(lowered) - n + 1):
            term = lowered[i:i + n]
            if term in index:
                counts[index[term]] += 1
    norm = np.sqrt(sum((count * idf[i]) ** 2 for i, count in counts.items()))
    scores = list(intercept)
    if norm > 0:
        for i in sorted(counts):
            value = counts[i] * idf[i] / norm
            for c in range(len(scores)):
                scores[c] += value * coef[c][i]
    return scores


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rows', default=str(DEFAULT_ROWS))
    parser.add_argument('--weights', default=str(ROOT / 'frontend/public/micro/decision-grid-lr.json'))
    parser.add_argument('--fixture', default=str(ROOT / 'frontend/src/lib/world-engine/local/micro/decision-grid-test-fixture.json'))
    args = parser.parse_args()

    source = Path(args.rows)
    raw = source.read_bytes()
    rows = [json.loads(line) for line in raw.decode('utf-8').splitlines() if line.strip()]
    train = [row for row in rows if row['split'] == 'train']
    test = [row for row in rows if row['split'] == 'test']
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    matrix = vec.fit_transform([text_of(row) for row in train])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(
        matrix, [row['decision'] for row in train])
    test_matrix = vec.transform([text_of(row) for row in test])
    sklearn_pred = clf.predict(test_matrix).tolist()
    labels = [row['decision'] for row in test]

    terms = vec.get_feature_names_out().tolist()
    idf = vec.idf_.tolist()
    coef = clf.coef_.tolist()
    intercept = clf.intercept_.tolist()
    ts_pred = []
    for row in test:
        scores = ts_scores(terms, idf, coef, intercept, text_of(row))
        ts_pred.append(clf.classes_[int(np.argmax(scores))])

    confusion = confusion_matrix(labels, sklearn_pred, labels=LABELS).tolist()
    misses = [
        {'id': row['id'], 'scenario': row['scenario'], 'label': row['decision'],
         'pred': pred, 'condition': row['condition']}
        for row, pred in zip(test, sklearn_pred) if pred != row['decision']
    ]
    report = {
        'data': {
            'source': str(source),
            'sha256': hashlib.sha256(raw).hexdigest(),
            'rows': len(rows),
            'train': len(train),
            'test': len(test),
            'scenarios': len({row['scenario'] for row in rows}),
        },
        'model': {
            'kind': 'char-1-3-tfidf + multinomial logistic regression',
            'vocabulary': len(terms),
            'parameters': int(np.size(clf.coef_) + np.size(clf.intercept_)),
        },
        'test': {
            'accuracy': round(accuracy_score(labels, sklearn_pred), 3),
            'macro_f1': round(f1_score(labels, sklearn_pred, average='macro', labels=LABELS), 3),
            'majority': round(Counter(row['decision'] for row in train).most_common(1)[0][1] / len(train), 3),
            'confusion_labels': LABELS,
            'confusion': confusion,
            'misses': misses,
            'parity_ts': int(sum(1 for a, b in zip(ts_pred, sklearn_pred) if a == b)) / len(test),
        },
    }
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    shutil.copyfile(source, HERE / 'decision-grid-rows.jsonl')
    weights = {
        'format': 'decision-grid-lr-v1',
        'classes': clf.classes_.tolist(),
        'terms': terms,
        'idf': [float(value) for value in idf],
        'coef': coef,
        'intercept': intercept,
        'meta': {'trainRows': len(train), 'testAccuracy': report['test']['accuracy'],
                 'sourceSha256': report['data']['sha256']},
    }
    Path(args.weights).write_text(json.dumps(weights, ensure_ascii=False), encoding='utf-8')
    fixture = [
        {'id': row['id'], 'text': text_of(row), 'decision': row['decision'],
         'expected': pred, 'scenario': row['scenario']}
        for row, pred in zip(test, sklearn_pred)
    ]
    Path(args.fixture).write_text(json.dumps(fixture, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('data', 'model', 'test')}, ensure_ascii=False, indent=1))
    print('weights bytes', Path(args.weights).stat().st_size)


if __name__ == '__main__':
    main()
