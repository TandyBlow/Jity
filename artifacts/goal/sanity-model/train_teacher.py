"""S37/T22: can the teacher's sanity deltas be predicted from personality alone?

33 teacher rows have currentSanity, personality text, achieved task ids and the
teacher's value; they do not carry the settled facts (the prompt was built from
the evidence at run time). This LOO probe asks whether a text model on
personality+tasks beats predicting zero; it is a data-sufficiency check, not a
product model (the program's S35 value is the zero baseline on these rows).
"""
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import LeaveOneOut

ROWS = Path('D:/others/Jity/artifacts/goal/sanity-teacher/seed.jsonl')


def text(row):
    personality = ' '.join(row.get('personality') or [])
    tasks = ' '.join(row.get('tasksAchieved') or [])
    return f"{personality} 任务 {tasks}"


def main():
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    texts = [text(row) for row in rows]
    sanity = np.array([row['currentSanity'] for row in rows], dtype=float)
    delta = np.array([row['delta'] for row in rows], dtype=float)
    sign = (delta > 0).astype(int)
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 3), min_df=1)
    reg_pred, sign_pred = [], []
    for train_index, test_index in LeaveOneOut().split(texts):
        train_texts = [texts[i] for i in train_index]
        test_text = [texts[test_index[0]]]
        matrix = vec.fit_transform(train_texts)
        test_matrix = vec.transform(test_text)
        # sanity as a numeric feature through a tiny dense append
        x_train = np.hstack([matrix.toarray(), sanity[train_index][:, None] / 100.0])
        x_test = np.hstack([test_matrix.toarray(), sanity[test_index][:, None] / 100.0])
        reg = Ridge(alpha=1.0)
        reg.fit(x_train, delta[train_index])
        reg_pred.append(float(reg.predict(x_test)[0]))
        if len(set(sign[train_index])) > 1:
            clf = LogisticRegression(max_iter=500, class_weight='balanced')
            clf.fit(x_train, sign[train_index])
            sign_pred.append(int(clf.predict(x_test)[0]))
        else:
            sign_pred.append(int(sign[train_index][0]))
    reg_pred = np.array(reg_pred)
    sign_pred = np.array(sign_pred)
    zero_mae = float(np.abs(delta).mean())
    model_mae = float(np.abs(delta - reg_pred).mean())
    report = {
        'rows': len(rows),
        'delta': {'mean': round(float(delta.mean()), 2), 'min': float(delta.min()), 'max': float(delta.max())},
        'zero_baseline_mae': round(zero_mae, 2),
        'model_mae': round(model_mae, 2),
        'program_baseline_mae': round(zero_mae, 2),
        'sign_accuracy_program': round(float((sign == 0).mean()), 3),
        'sign_accuracy_model': round(float((sign_pred == sign).mean()), 3),
        'correlation': round(float(np.corrcoef(reg_pred, delta)[0, 1]), 3) if delta.std() > 0 else None,
        'per_split': {
            split: {
                'rows': sum(1 for row in rows if row.get('split') == split),
                'mean_delta': round(float(np.mean([row['delta'] for row in rows if row.get('split') == split])), 2),
            }
            for split in sorted({row.get('split') for row in rows})
        },
    }
    out = Path(__file__).resolve().parent / 'report.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
