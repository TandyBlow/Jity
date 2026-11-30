# -*- coding: utf-8 -*-
"""Open action parse as span pointers instead of free JSON (S64).

K=3 slots; each slot predicts start/end positions over the input characters
plus negated/hypothetical flags; a count head predicts 1-4 actions. Trains on
the T63+T81 rows (train split), evaluates on dev and the 12 real test rows.
Success test: structure is valid by construction; span exact / count accuracy
must beat the majority baselines to justify the representation.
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
K = 3
EPOCHS = 30
SEED = 20261130


class SpanModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        hidden = self.bert.config.hidden_size
        self.start = nn.ModuleList([nn.Linear(hidden, 1) for _ in range(K)])
        self.end = nn.ModuleList([nn.Linear(hidden, 1) for _ in range(K)])
        self.flags = nn.ModuleList([nn.Linear(hidden, 2) for _ in range(K)])
        self.count = nn.Linear(hidden, 5)

    def forward(self, ids, mask):
        states = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state
        maskf = mask.unsqueeze(-1).float()
        pooled = (states * maskf).sum(1) / maskf.sum(1).clamp(min=1)
        starts = [self.start[k](states).squeeze(-1).masked_fill(mask == 0, -1e4) for k in range(K)]
        ends = [self.end[k](states).squeeze(-1).masked_fill(mask == 0, -1e4) for k in range(K)]
        flags = [self.flags[k](pooled) for k in range(K)]
        return torch.stack(starts, 1), torch.stack(ends, 1), torch.stack(flags, 1), self.count(pooled)


def encode(tok, text):
    enc = tok(text, return_offsets_mapping=True, add_special_tokens=True)
    offsets = enc['offset_mapping']
    mapping = {}
    for token_index, (start, end) in enumerate(offsets):
        for char in range(start, end):
            mapping.setdefault(char, token_index)
    return enc['input_ids'], enc['attention_mask'], offsets, mapping


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    rows = [json.loads(line) for line in (HERE / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    rows += [json.loads(line) for line in (HERE / 't111-train.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    tok = BertTokenizerFast.from_pretrained(SNAP)
    model = SpanModel()
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5)
    ce = nn.CrossEntropyLoss()
    bce = nn.BCEWithLogitsLoss()
    train = [r for r in rows if r['split'] in ('train', 't111-train')]
    for epoch in range(EPOCHS):
        random.shuffle(train)
        total = 0.0
        for start in range(0, len(train), 8):
            chunk = train[start:start + 8]
            encoded = [encode(tok, r['text']) for r in chunk]
            maxlen = max(len(e[0]) for e in encoded)
            ids = torch.zeros(len(chunk), maxlen, dtype=torch.long)
            mask = torch.zeros(len(chunk), maxlen, dtype=torch.long)
            for i, (ii, mm, _, _) in enumerate(encoded):
                ids[i, :len(ii)] = torch.tensor(ii)
                mask[i, :len(mm)] = torch.tensor(mm)
            starts, ends, flags, count = model(ids, mask)
            loss = torch.tensor(0.0)
            for i, r in enumerate(chunk):
                acts = r['actions'][:K]
                loss = loss + ce(count[i:i + 1], torch.tensor([min(r['actionCount'], 4)]))
                for k in range(K):
                    target_s = acts[k]['start'] if k < len(acts) else 0
                    target_e = acts[k]['end'] if k < len(acts) else 0
                    loss = loss + ce(starts[i, k].unsqueeze(0), torch.tensor([target_s]))
                    loss = loss + ce(ends[i, k].unsqueeze(0), torch.tensor([target_e]))
                    if k < len(acts):
                        target = torch.tensor([[float(acts[k]['negated']), float(acts[k]['hypothetical'])]])
                        loss = loss + bce(flags[i, k].unsqueeze(0), target)
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += float(loss)
        if epoch % 5 == 0 or epoch == EPOCHS - 1:
            print(json.dumps({'epoch': epoch + 1, 'loss': round(total / max(1, len(train)), 3)}), flush=True)
    model.eval()
    report = {'splits': {}}
    with torch.no_grad():
        for split in ('train', 'dev', 't111-train', 'talk-dev', 'test', 'unseen'):
            subset = [r for r in rows if r['split'] == split]
                if split == 'unseen':
                    subset = [json.loads(line) for line in (HERE / 'unseen-test.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
                    for r in subset:
                        r['actions'] = [{'span': a['span'], 'start': a['start'], 'end': a['end'], 'negated': False, 'hypothetical': False} for a in r['spans']]
                        r['actionCount'] = r['count']
                        r['compound'] = r['count'] > 1
            if not subset:
                continue
            count_ok = span_ok = span_total = compound_ok = 0
            for r in subset:
                ii, mm, offsets, mapping = encode(tok, r['text'])
                starts, ends, flags, count = model(torch.tensor([ii]), torch.tensor([mm]))
                predicted_count = int(count[0].argmax())
                count_ok += int(predicted_count == min(r['actionCount'], 4))
                compound_ok += int((predicted_count > 1) == r['compound'])
                for k, act in enumerate(r['actions'][:K]):
                    s_index = int(starts[0, k].argmax())
                    e_index = int(ends[0, k].argmax())
                    pred_start = offsets[s_index][0]
                    pred_end = offsets[e_index][1]
                    span_total += 1
                    span_ok += int((pred_start, pred_end) == (act['start'], act['end']))
            report['splits'][split] = {
                'rows': len(subset),
                'countAccuracy': round(count_ok / len(subset), 3),
                'compoundAccuracy': round(compound_ok / len(subset), 3),
                'spanExactRate': round(span_ok / span_total, 3) if span_total else None,
            }
    OUT.mkdir(parents=True, exist_ok=True)
    torch.save(model, OUT / 'action-span-minirbt-v2.pt')
    (HERE / 'span-report-v2.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
