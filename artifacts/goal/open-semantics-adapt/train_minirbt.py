"""S43 input-representation experiment: MiniRBT multi-task flags vs TF-IDF.

Same four flags (negation, condition, reference, compound) on the 60 template
rows; external test on the 24 conditional rows and 50 real annotations. No
hyperparameter search on the external sets; one fixed configuration.
"""
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

HERE = Path(__file__).resolve().parent
SNAP = Path('D:/others/Jity-semantic/artifacts/benchmark/minirbt-h256-snapshot')
AGENT = Path('D:/others/Jity/artifacts/goal/open-semantics/rows.jsonl')
V2 = Path('D:/others/Jity-semantic/artifacts/goal/parse-v1/parse-annotations.v2-conditional.jsonl')
V1 = Path('D:/others/Jity-semantic/artifacts/goal/parse-v1/parse-annotations.v1.jsonl')
FIELDS = ['negation', 'condition', 'reference', 'compound']


class MultiHead(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, len(FIELDS))

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.out(cls)


def t38_rows():
    rows = [json.loads(line) for line in AGENT.read_text(encoding='utf-8').splitlines() if line.strip()]
    texts, labels = [], []
    for row in rows:
        parse = row['parse']
        acts = parse.get('acts') or []
        texts.append(row['surface'])
        labels.append([
            1 if parse.get('negation') else 0,
            1 if parse.get('condition') else 0,
            1 if parse.get('reference') else 0,
            1 if len(acts) >= 2 else 0,
        ])
    return texts, np.array(labels, dtype=np.float32)


def external(path, v2):
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    texts, labels = [], []
    for row in rows:
        if v2:
            texts.append(row['text'])
            labels.append([
                1 if row.get('negation') else 0,
                1 if row.get('condition') else 0,
                0,
                1 if len(row.get('sequence') or []) >= 2 else 0,
            ])
        else:
            neg = row.get('negation')
            texts.append(row['text'])
            labels.append([
                1 if isinstance(neg, str) and neg.strip() else 0,
                1 if (row.get('condition') or '').strip() else 0,
                0,
                1 if len(row.get('sequence') or []) >= 2 else 0,
            ])
    return texts, np.array(labels, dtype=np.float32)


def encode(tok, texts, max_len=96):
    enc = tok(texts, truncation=True, max_length=max_len, padding=True, return_tensors='pt')
    return enc['input_ids'], enc['attention_mask']


def main():
    texts, labels = t38_rows()
    v2_texts, v2_labels = external(V2, True)
    v1_texts, v1_labels = external(V1, False)
    tok = BertTokenizer.from_pretrained(SNAP)
    model = MultiHead()
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model.to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    lossf = nn.BCEWithLogitsLoss()
    torch.manual_seed(20261129)
    ids, mask = encode(tok, texts)
    target = torch.tensor(labels, device=device)
    for epoch in range(24):
        model.train()
        opt.zero_grad()
        logits = model(ids.to(device), mask.to(device))
        loss = lossf(logits, target)
        loss.backward()
        opt.step()
    model.eval()

    def predict(eval_texts):
        eids, emask = encode(tok, eval_texts)
        with torch.no_grad():
            return (torch.sigmoid(model(eids.to(device), emask.to(device))).cpu().numpy() >= 0.5).astype(np.float32)

    def report(name, gold, pred):
        out = {}
        for index, field in enumerate(FIELDS):
            g, p = gold[:, index], pred[:, index]
            if field == 'reference' and not g.any() and not p.any():
                out[field] = {'skipped': True}
                continue
            out[field] = {
                'accuracy': round(float((g == p).mean()), 3),
                'positives': int(g.sum()),
                'predicted': int(p.sum()),
            }
        return out

    train_pred = predict(texts)
    v2_pred = predict(v2_texts)
    v1_pred = predict(v1_texts)
    result = {
        'train_rows': len(texts),
        'model': 'MiniRBT-H256 + 4-logit BCE, 24 epochs, lr 2e-5',
        't38_train': report('t38', labels, train_pred),
        'v2': report('v2', v2_labels, v2_pred),
        'v1': report('v1', v1_labels, v1_pred),
    }
    (HERE / 'report-minirbt.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
