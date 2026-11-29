"""S48 pre-registration: score the five runtime request rows before any labels.

Uses the exported decision-grid weights and the same text the browser model
receives. Writes decisions, scores and top-two margins only; no labels are
read or produced. The data Agent can then label blind and the comparison is
not tuned after seeing the answers.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REQUEST = HERE / 'runtime-request.jsonl'
WEIGHTS = ROOT / 'frontend/public/micro/decision-grid-lr.json'
OUT = HERE / 'runtime-request-predictions.json'


def score(weights, text):
    index = {term: i for i, term in enumerate(weights['terms'])}
    counts = Counter()
    lowered = text.lower()
    for n in (1, 2, 3):
        for i in range(len(lowered) - n + 1):
            position = index.get(lowered[i:i + n])
            if position is not None:
                counts[position] += 1
    norm = sum((count * weights['idf'][position]) ** 2 for position, count in counts.items()) ** 0.5
    scores = list(weights['intercept'])
    if norm:
        for position in sorted(counts):
            value = counts[position] * weights['idf'][position] / norm
            for row in range(len(scores)):
                scores[row] += value * weights['coef'][row][position]
    order = sorted(range(len(scores)), key=lambda row: scores[row], reverse=True)
    return {
        'decision': weights['classes'][order[0]],
        'scores': {weights['classes'][row]: round(scores[row], 4) for row in range(len(scores))},
        'margin': round(scores[order[0]] - scores[order[1]], 4),
    }


def main():
    raw = REQUEST.read_bytes()
    rows = [json.loads(line) for line in raw.decode('utf-8').splitlines() if line.strip()]
    weights = json.loads(WEIGHTS.read_text(encoding='utf-8'))
    predictions = []
    for row in rows:
        result = score(weights, row['modelTextCurrentPort'])
        predictions.append({'id': row['id'], 'condition': row['condition'], **result})
    report = {
        'request': str(REQUEST), 'requestSha256': hashlib.sha256(raw).hexdigest(),
        'weights': str(WEIGHTS), 'weightsSha256': hashlib.sha256(WEIGHTS.read_bytes()).hexdigest(),
        'labels': 'none; pre-registered before independent labeling',
        'predictions': predictions,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(predictions, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
