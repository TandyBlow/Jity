"""S44 follow-up: teacher sanity deltas with the turn input text included.

The 33 T22 events carry the player action, active personality changes, achieved
task ids and current sanity; the teacher's value is independent of the S35
program. LOO probe: does adding the input text beat personality-only and zero?
"""
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import LeaveOneOut

EVENTS = Path('D:/others/Jity/artifacts/goal/sanity-recalc/events.jsonl')
SEED = Path('D:/others/Jity/artifacts/goal/sanity-teacher/seed.jsonl')
OUT = Path(__file__).resolve().parent / 'report-with-input.json'


def main():
    events = {row['id']: row for row in (json.loads(line) for line in EVENTS.read_text(encoding='utf-8').splitlines() if line.strip())}
    seed = [json.loads(line) for line in SEED.read_text(encoding='utf-8').splitlines() if line.strip()]
    rows = []
    for row in seed:
        event = events.get(row['id'])
        if not event:
            continue
        rows.append({
            'input': event.get('input') or '',
            'personality': ' '.join(row.get('personality') or []),
            'tasks': ' '.join(row.get('tasksAchieved') or []),
            'sanity': float(row['currentSanity']),
            'delta': float(row['teacherValue']) - float(row['currentSanity']),
        })
    texts = [f"行动 {row['input']} 个性 {row['personality']} 任务 {row['tasks']}" for row in rows]
    sanity = np.array([row['sanity'] for row in rows], dtype=float)
    delta = np.array([row['delta'] for row in rows], dtype=float)
    sign = (delta > 0).astype(int)
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 3), min_df=1)
    reg_pred, sign_pred = [], []
    for train_index, test_index in LeaveOneOut().split(texts):
        matrix = vec.fit_transform([texts[i] for i in train_index]).toarray()
        test = vec.transform([texts[test_index[0]]]).toarray()
        x_train = np.hstack([matrix, sanity[train_index][:, None] / 100.0])
        x_test = np.hstack([test, sanity[test_index][:, None] / 100.0])
        reg = Ridge(alpha=1.0).fit(x_train, delta[train_index])
        reg_pred.append(float(reg.predict(x_test)[0]))
        if len(set(sign[train_index])) > 1:
            clf = LogisticRegression(max_iter=500, class_weight='balanced').fit(x_train, sign[train_index])
            sign_pred.append(int(clf.predict(x_test)[0]))
        else:
            sign_pred.append(int(sign[train_index][0]))
    reg_pred = np.array(reg_pred)
    report = {
        'rows': len(rows),
        'zero_mae': round(float(np.abs(delta).mean()), 2),
        'model_mae': round(float(np.abs(delta - reg_pred).mean()), 2),
        'sign_baseline': round(float((sign == 0).mean()), 3),
        'sign_model': round(float((np.array(sign_pred) == sign).mean()), 3),
        'correlation': round(float(np.corrcoef(reg_pred, delta)[0, 1]), 3) if delta.std() > 0 else None,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
