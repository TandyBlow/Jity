"""T13 cross-turn supports through the product goal-verifier ONNX.

Rows are on the agent branch; labels are the old verifier's yes/no/partial.
Only train-run rows with a label are scored. The model input matches the
browser: `${goal} ␟ ${joined facts}`, BertTokenizer, max length 192.
"""
import json
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from transformers import BertTokenizer

ROWS = Path('D:/others/Jity/artifacts/goal/task-cross-turn/task-cross-turn.jsonl')
HERE = Path(__file__).resolve().parent
WORK = Path('D:/others/Jity-semantic/frontend/public/micro')
VOCAB = WORK / 'minirbt-vocab.txt'
MODEL = WORK / 'goal-verifier-v1-int8.onnx'


def main():
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    usable = [
        row for row in rows
        if row.get('split') == 'train-run' and row.get('verified') in ('yes', 'no', 'partial')
        and row.get('basisText')
    ]
    tok = BertTokenizer(vocab_file=str(VOCAB), do_lower_case=True)
    session = ort.InferenceSession(str(MODEL), providers=['CPUExecutionProvider'])
    scores, golds, meta = [], [], []
    for row in usable:
        text = f"{row['goal']} ␟ {row['basisText']}"
        enc = tok(text, truncation=True, max_length=192)
        ids = np.array([enc['input_ids']], dtype=np.int64)
        mask = np.array([enc['attention_mask']], dtype=np.int64)
        logits = session.run(None, {'input_ids': ids, 'attention_mask': mask})[0][0]
        prob = float(np.exp(logits[1]) / (np.exp(logits[0]) + np.exp(logits[1])))
        scores.append(prob)
        golds.append(1 if row['verified'] == 'yes' else 0)
        meta.append(row)
    scores = np.array(scores)
    golds = np.array(golds)
    pred = (scores >= 0.5).astype(int)
    program = np.array([
        1 if all((condition.get('state') == 'satisfied') for condition in (row.get('conditions') or [])) else 0
        for row in meta
    ])
    report = {
        'rows': len(usable),
        'positives': int(golds.sum()),
        'model': {
            'accuracy': round(float((pred == golds).mean()), 3),
            'precision': round(float(((pred == 1) & (golds == 1)).sum() / max(1, (pred == 1).sum())), 3),
            'recall': round(float(((pred == 1) & (golds == 1)).sum() / max(1, (golds == 1).sum())), 3),
            'mean_score_yes': round(float(scores[golds == 1].mean()), 3) if (golds == 1).any() else None,
            'mean_score_no': round(float(scores[golds == 0].mean()), 3) if (golds == 0).any() else None,
        },
        'program': {
            'accuracy': round(float((program == golds).mean()), 3),
            'predicted_yes': int(program.sum()),
        },
        'errors': [
            {
                'turn': row['turnId'], 'task': row['taskId'], 'gold': int(gold),
                'score': round(float(score), 3), 'goal': row['goal'],
                'basis': row['basisText'][:120],
            }
            for row, gold, score in zip(meta, golds, scores)
            if int(score >= 0.5) != int(gold)
        ][:12],
    }
    (HERE / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
