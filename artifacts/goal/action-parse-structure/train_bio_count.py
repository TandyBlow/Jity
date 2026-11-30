# -*- coding: utf-8 -*-
"""S64b: open action parse as char-level BIO tagging (B/I/O per character).

Same rows as train_span2 (T63+T81 train + 12 T111 rows); a span run = one
action, so boundaries are local decisions. Evaluates count (run count) and
span exact on T63 dev/test, talk-dev and the 10 unseen T111 inputs.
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


class BioModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 3)
        self.count = nn.Linear(self.bert.config.hidden_size, 5)

    def forward(self, ids, mask):
        states = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state
        maskf = mask.unsqueeze(-1).float()
        pooled = (states * maskf).sum(1) / maskf.sum(1).clamp(min=1)
        return self.out(states), self.count(pooled)


def load_rows():
    rows = [json.loads(line) for line in (HERE / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    rows += [json.loads(line) for line in (HERE / 't111-train.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    unseen = []
    for line in (HERE / 'unseen-test.jsonl').read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        r['actions'] = [{'span': a['span'], 'start': a['start'], 'end': a['end']} for a in r['spans']]
        r['actionCount'] = r['count']
        r['compound'] = r['count'] > 1
        r['split'] = 'unseen'
        unseen.append(r)
    return rows + unseen


def char_labels(text, actions):
    labels = [0] * len(text)
    for act in actions:
        for index in range(act['start'], min(act['end'], len(text))):
            labels[index] = 2 if index > act['start'] else 1
    return labels


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    rows = load_rows()
    tok = BertTokenizerFast.from_pretrained(SNAP)
    model = BioModel()
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5)
    ce = nn.CrossEntropyLoss()
    train = [r for r in rows if r['split'] in ('train', 't111-train')]
    for epoch in range(EPOCHS):
        random.shuffle(train)
        total = 0.0
        for start in range(0, len(train), 8):
            chunk = train[start:start + 8]
            encoded = []
            for r in chunk:
                enc = tok(r['text'], return_offsets_mapping=True, add_special_tokens=True)
                encoded.append(enc)
            maxlen = max(len(e['input_ids']) for e in encoded)
            ids = torch.zeros(len(chunk), maxlen, dtype=torch.long)
            mask = torch.zeros(len(chunk), maxlen, dtype=torch.long)
            tag = torch.zeros(len(chunk), maxlen, dtype=torch.long)
            for i, (r, enc) in enumerate(zip(chunk, encoded)):
                ii = enc['input_ids']
                ids[i, :len(ii)] = torch.tensor(ii)
                mask[i, :len(ii)] = torch.tensor(enc['attention_mask'])
                labels = char_labels(r['text'], r['actions'])
                for token_index, (cs, ce_) in enumerate(enc['offset_mapping']):
                    if cs == ce_:
                        tag[i, token_index] = 0
                        continue
                    tag[i, token_index] = labels[cs] if cs < len(labels) else 0
            logits, counts = model(ids, mask)
            loss = ce(logits.view(-1, 3), tag.view(-1))
            gold_counts = torch.tensor([min(len(r['actions']), 4) for r in chunk])
            loss = loss + ce(counts, gold_counts)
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
            if not subset:
                continue
            count_ok = span_ok = span_total = compound_ok = 0
            for r in subset:
                enc = tok(r['text'], return_offsets_mapping=True, add_special_tokens=True)
                logits, counts = model(torch.tensor([enc['input_ids']]), torch.tensor([enc['attention_mask']]))
                pred_count = int(counts[0].argmax())
                preds = logits[0].argmax(-1).tolist()
                spans = []
                cur = None
                for token_index, (cs, ce_) in enumerate(enc['offset_mapping']):
                    if cs == ce_:
                        continue
                    tag = preds[token_index]
                    if tag == 1:
                        if cur is not None:
                            spans.append(cur)
                        cur = [cs, ce_]
                    elif tag == 2 and cur is not None:
                        cur[1] = ce_
                    else:
                        if cur is not None:
                            spans.append(cur)
                            cur = None
                if cur is not None:
                    spans.append(cur)
                spans.sort()
                while len(spans) > max(1, pred_count):
                    gaps = [(spans[i + 1][0] - spans[i][1], i) for i in range(len(spans) - 1)]
                    _, index = min(gaps)
                    spans[index] = [spans[index][0], spans[index + 1][1]]
                    del spans[index + 1]
                while len(spans) < pred_count:
                    widest = max(range(len(spans)), key=lambda i: spans[i][1] - spans[i][0])
                    start_c, end_c = spans[widest]
                    if end_c - start_c < 2:
                        break
                    mid = (start_c + end_c) // 2
                    spans[widest:widest + 1] = [[start_c, mid], [mid, end_c]]
                count_ok += int(len(spans) == r['actionCount'])
                compound_ok += int((len(spans) > 1) == r['compound'])
                for act in r['actions'][:4]:
                    span_total += 1
                    span_ok += int(any(abs(s - act['start']) <= 1 and abs(e - act['end']) <= 1 for s, e in spans))
            report['splits'][split] = {
                'rows': len(subset),
                'countAccuracy': round(count_ok / len(subset), 3),
                'compoundAccuracy': round(compound_ok / len(subset), 3),
                'spanTol1Rate': round(span_ok / span_total, 3) if span_total else None,
            }
    OUT.mkdir(parents=True, exist_ok=True)
    torch.save(model, OUT / 'action-bio-count-minirbt.pt')
    (HERE / 'bio-count-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
