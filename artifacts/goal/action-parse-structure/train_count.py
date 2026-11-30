# -*- coding: utf-8 -*-
"""S64c: standalone action-count classifier (MiniRBT CLS, 1-4 actions).

Separates the count decision from span tagging; evaluates on the same splits
as the BIO tagger. If it beats the BIO run count on unseen/plan rows, the
product composition is BIO spans + this classifier, without splitting hacks.
"""
import json
import os
import random
from pathlib import Path

import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizerFast

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/action-parse-structure'
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
OUT = ROOT / '.local/action-parse-structure'
EPOCHS = 30
SEED = 20261130


class CountModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 5)

    def forward(self, ids, mask):
        states = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state
        maskf = mask.unsqueeze(-1).float()
        pooled = (states * maskf).sum(1) / maskf.sum(1).clamp(min=1)
        return self.out(pooled)


def load_rows():
    rows = [json.loads(line) for line in (HERE / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    for name in ('t111-train.jsonl', 't111-train2.jsonl', 't111-train3.jsonl', 't111-train4.jsonl', 't111-train5.jsonl', 't111-train6.jsonl'):
        rows += [json.loads(line) for line in (HERE / name).read_text(encoding='utf-8').splitlines() if line.strip()]
    unseen = []
    for line in (HERE / 'unseen-test.jsonl').read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        r['actionCount'] = r['count']
        r['compound'] = r['count'] > 1
        r['split'] = 'unseen'
        unseen.append(r)
    return rows + unseen


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    rows = load_rows()
    tok = BertTokenizerFast.from_pretrained(SNAP)
    model = CountModel()
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5)
    ce = nn.CrossEntropyLoss()
    train = [r for r in rows if r['split'] in ('train', 't111-train')]
    for epoch in range(EPOCHS):
        random.shuffle(train)
        total = 0.0
        for start in range(0, len(train), 8):
            chunk = train[start:start + 8]
            enc = tok([r['text'] for r in chunk], padding=True, truncation=True, return_tensors='pt')
            labels = torch.tensor([min(r['actionCount'], 4) for r in chunk])
            logits = model(enc['input_ids'], enc['attention_mask'])
            loss = ce(logits, labels)
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += float(loss) * len(chunk)
        if epoch % 5 == 0 or epoch == EPOCHS - 1:
            print(json.dumps({'epoch': epoch + 1, 'loss': round(total / max(1, len(train)), 3)}), flush=True)
    model.eval()
    report = {'splits': {}}
    with torch.no_grad():
        for split in ('train', 'dev', 't111-train', 'talk-dev', 'plan-dev', 'test', 'unseen'):
            subset = [r for r in rows if r['split'] == split]
            if not subset:
                continue
            correct = compound = 0
            for r in subset:
                enc = tok([r['text']], padding=True, truncation=True, return_tensors='pt')
                pred = int(model(enc['input_ids'], enc['attention_mask'])[0].argmax())
                correct += int(pred == min(r['actionCount'], 4))
                compound += int((pred > 1) == r['compound'])
            report['splits'][split] = {'rows': len(subset), 'countAccuracy': round(correct / len(subset), 3),
                                       'compoundAccuracy': round(compound / len(subset), 3)}
    OUT.mkdir(parents=True, exist_ok=True)
    torch.save(model, OUT / 'action-count-minirbt.pt')
    (HERE / 'count-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
