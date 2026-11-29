"""S48 representation experiment: score the same five runtime rows under
shorter projections derived from the training distribution.

No labels are read or produced. The model weights stay fixed; the variants
change only field length/wording. Condition sensitivity (distinct decisions and
margins) is the pre-label signal; the data Agent's labels decide correctness.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REQUEST = HERE / 'runtime-request.jsonl'
WEIGHTS = ROOT / 'frontend/public/micro/decision-grid-lr.json'
OUT = HERE / 'projection-variants.json'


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


def first_clause(text, limit):
    cut = len(text)
    for mark in '。；;！？!?':
        at = text.find(mark)
        if at >= 0:
            cut = min(cut, at)
    return text[:cut][:limit]


def variant_rows(row):
    fields = row['modelInputCurrentPort']
    personality = fields['personality'][0] if fields['personality'] else '无'
    tasks = fields['tasks']
    knowledge = fields['knowledge']
    short_people = first_clause(personality, 40)
    short_task = (tasks[0] if tasks else '无')[:40]
    short_knowledge = '；'.join(knowledge)[:60] or '无'
    return {
        'current': {'text': row['modelTextCurrentPort']},
        'short': {'text': f"{fields['text']} personality={short_people} sanity=理智 {fields['sanity']}/100"
                          f" tasks={short_task} knowledge={short_knowledge} experience=无"},
        'grid_like': {'text': f"{fields['text']} personality={short_people} sanity=清醒 {fields['sanity']}/100"
                              f" tasks={short_task} knowledge={short_knowledge} experience=无"},
        'knowledge_only': {'text': f"{fields['text']} personality={short_people} sanity=理智 {fields['sanity']}/100"
                                   f" tasks=无 knowledge={short_knowledge} experience=无"},
    }


def main():
    raw = REQUEST.read_bytes()
    rows = [json.loads(line) for line in raw.decode('utf-8').splitlines() if line.strip()]
    weights = json.loads(WEIGHTS.read_text(encoding='utf-8'))
    variants = {}
    for name in ('current', 'short', 'grid_like', 'knowledge_only'):
        predictions = []
        for row in rows:
            text = variant_rows(row)[name]['text']
            predictions.append({'id': row['id'], 'condition': row['condition'], 'text': text, **score(weights, text)})
        decisions = {entry['decision'] for entry in predictions}
        variants[name] = {
            'predictions': predictions,
            'distinctDecisions': sorted(decisions),
            'decisionCount': len(decisions),
            'maxMargin': max(entry['margin'] for entry in predictions),
        }
    report = {
        'request': str(REQUEST), 'requestSha256': hashlib.sha256(raw).hexdigest(),
        'weights': str(WEIGHTS), 'weightsSha256': hashlib.sha256(WEIGHTS.read_bytes()).hexdigest(),
        'labels': 'none; representation variants only',
        'variants': variants,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    for name, data in variants.items():
        print(name, 'decisions', data['decisionCount'], data['distinctDecisions'], 'maxMargin', data['maxMargin'])
        for entry in data['predictions']:
            print(' ', entry['condition'], entry['decision'], entry['margin'])


if __name__ == '__main__':
    main()
