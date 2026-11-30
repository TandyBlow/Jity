# -*- coding: utf-8 -*-
"""T107: fine-tune 77M T5 on real committed runtime prose; evaluate on the 19
T105 held-out prompts against both the T61 target and the best real variant."""
import argparse
import json
from collections import Counter
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Dataset
from transformers import T5ForConditionalGeneration, T5Tokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = ROOT / '.local/models'


class Rows(Dataset):
    def __init__(self, rows, tok):
        self.rows, self.tok = rows, tok

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        x = self.tok(r['prompt'], max_length=512, truncation=True, padding='max_length',
                     return_tensors='pt')
        y = self.tok(r['target'], max_length=200, truncation=True, padding='max_length',
                     return_tensors='pt')
        labels = y.input_ids[0].clone()
        labels[labels == self.tok.pad_token_id] = -100
        return {'input_ids': x.input_ids[0], 'attention_mask': x.attention_mask[0],
                'labels': labels}


def char_f1(a, b):
    ca, cb = Counter(a), Counter(b)
    common = sum((ca & cb).values())
    if not common:
        return 0.0
    p, r = common / max(1, len(a)), common / max(1, len(b))
    return 2 * p * r / (p + r)


def load(p):
    return [json.loads(l) for l in open(p, encoding='utf8') if l.strip()]


def evaluate(model, tok, rows):
    model.eval()
    out = []
    with torch.no_grad():
        for r in rows:
            x = tok(r['prompt'], max_length=512, truncation=True, return_tensors='pt')
            ids = model.generate(**x, max_new_tokens=180, do_sample=False)
            out.append({'id': r['id'], 'pred': tok.decode(ids[0], skip_special_tokens=True).strip()})
    f1 = sum(char_f1(o['pred'], t['target']) for o, t in zip(out, rows)) / len(rows)
    ref = [max(char_f1(o['pred'], s) for s in t['real']) for o, t in zip(out, rows) if t['real']]
    lens = [len(o['pred']) for o in out]
    return out, {'n': len(out), 'charF1': round(f1, 3),
                 'realF1': round(sum(ref) / len(ref), 3) if ref else None,
                 'realN': len(ref),
                 'lenMean': round(sum(lens) / len(lens), 1),
                 'inBand': sum(1 for x in lens if 85 <= x <= 100)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--epochs', type=int, default=10)
    ap.add_argument('--lr', type=float, default=5e-4)
    ap.add_argument('--tag', default='')
    args = ap.parse_args()
    train = load(HERE / 'sft-real.jsonl')
    test = load(HERE / 'test-real.jsonl')
    tok = T5Tokenizer.from_pretrained(MODEL, local_files_only=True)
    model = T5ForConditionalGeneration.from_pretrained(MODEL, local_files_only=True)
    loader = DataLoader(Rows(train, tok), batch_size=4, shuffle=True)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
    model.train()
    for epoch in range(args.epochs):
        total = 0.0
        for batch in loader:
            loss = model(**batch).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); opt.zero_grad()
            total += float(loss)
        print('epoch', epoch + 1, 'loss', round(total / len(loader), 4), flush=True)
    out, metrics = evaluate(model, tok, test)
    suffix = f'-{args.tag}' if args.tag else ''
    (HERE / f'ft-preds{suffix}.jsonl').write_text(
        ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in out), encoding='utf8')
    metrics.update({'trainRows': len(train), 'testRows': len(test),
                    'epochs': args.epochs, 'lr': args.lr})
    (HERE / f'metrics{suffix}.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(metrics, ensure_ascii=False))


if __name__ == '__main__':
    main()
