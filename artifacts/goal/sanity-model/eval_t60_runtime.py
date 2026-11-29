"""S49 calibration: run the T56 update gate on the data Agent's T60 runtime rows.

No training. The T60 rows are real runtime projection contexts (input,
personality, current sanity) with independent labels; this measures whether the
gate that said yes on 4/13 page characters is calibrated against the runtime
base rate (32 no / 1 yes).
"""
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
CHECKPOINT = ROOT / '.local/micro-heads/psyche-update.pt'
ROWS = Path('D:/others/Jity/artifacts/goal/sanity-runtime/rows.jsonl')
OUT = HERE / 't60-runtime-eval.json'
MAXLEN = 128


class Heads(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        hidden = self.bert.config.hidden_size
        self.update = nn.Linear(hidden, 2)
        self.severity = nn.Linear(hidden, 5)

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.update(cls), self.severity(cls)


def text_of(row):
    personality = '，'.join(row.get('personality') or []) or '无'
    return f"人格：{personality} 理智：{row['currentSanity']} 关系： 事件：{row.get('input') or ''}"


def main():
    tok = BertTokenizer(vocab_file=str(SNAP / 'vocab.txt'))
    model = Heads()
    model.load_state_dict(torch.load(CHECKPOINT, map_location='cpu'))
    model.eval()
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    results = []
    with torch.no_grad():
        for row in rows:
            enc = tok(text_of(row), truncation=True, padding='max_length', max_length=MAXLEN)
            ids = torch.tensor([enc['input_ids']])
            mask = torch.tensor([enc['attention_mask']])
            update, _ = model(ids, mask)
            probs = torch.softmax(update, 1)[0].tolist()
            predict = 'yes' if probs[0] >= 0.5 else 'no'
            label = row['label']['update']
            results.append({'id': row['id'], 'split': row.get('split'), 'label': label,
                            'predict': predict, 'pYes': round(probs[0], 3), 'delta': row['label']['delta']})
    tp = sum(1 for row in results if row['label'] == 'yes' and row['predict'] == 'yes')
    fp = sum(1 for row in results if row['label'] == 'no' and row['predict'] == 'yes')
    fn = sum(1 for row in results if row['label'] == 'yes' and row['predict'] == 'no')
    tn = sum(1 for row in results if row['label'] == 'no' and row['predict'] == 'no')
    neutral = [row['pYes'] for row in results if row['label'] == 'no']
    report = {
        'rows': len(results), 'labels': {'yes': tp + fn, 'no': tn + fp},
        'predicted': {'yes': tp + fp, 'no': tn + fn}, 'confusion': {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn},
        'accuracy': round((tp + tn) / len(results), 3),
        'neutralPYes': {'min': round(min(neutral), 3), 'max': round(max(neutral), 3),
                        'mean': round(float(np.mean(neutral)), 3)},
        'positives': [row for row in results if row['label'] == 'yes'],
        'results': results,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('rows', 'labels', 'predicted', 'confusion', 'accuracy', 'neutralPYes', 'positives')},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
