# -*- coding: utf-8 -*-
"""T104: fine-tune the local 77M T5 on T66 SFT (30 train), evaluate on dev-market
(15) against the base model: charF1 and length band."""
import argparse
import json
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Dataset
from transformers import T5ForConditionalGeneration, T5Tokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = ROOT / '.local/models'
DATA = ROOT / 'artifacts/goal/new-scene-narration/sft-t66.jsonl'


class Rows(Dataset):
    def __init__(self, rows, tok):
        self.rows, self.tok = rows, tok

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        x = self.tok(r['prompt'], max_length=512, truncation=True, padding='max_length',
                     return_tensors='pt')
        y = self.tok(r['target'], max_length=160, truncation=True, padding='max_length',
                     return_tensors='pt')
        labels = y.input_ids[0].clone()
        labels[labels == self.tok.pad_token_id] = -100
        return {'input_ids': x.input_ids[0], 'attention_mask': x.attention_mask[0],
                'labels': labels}


def char_f1(a, b):
    from collections import Counter
    ca, cb = Counter(a), Counter(b)
    common = sum((ca & cb).values())
    if not common:
        return 0.0
    p, r = common / max(1, len(a)), common / max(1, len(b))
    return 2 * p * r / (p + r)


def evaluate(model, tok, rows):
    model.eval()
    out = []
    with torch.no_grad():
        for r in rows:
            x = tok(r['prompt'], max_length=512, truncation=True, return_tensors='pt')
            ids = model.generate(**x, max_new_tokens=140, do_sample=False)
            text = tok.decode(ids[0], skip_special_tokens=True).strip()
            out.append({'id': r['id'], 'pred': text, 'target': r['target']})
    f1 = sum(char_f1(o['pred'], o['target']) for o in out) / len(out)
    lens = [len(o['pred']) for o in out]
    return out, {'n': len(out), 'charF1': round(f1, 3),
                 'lenMean': round(sum(lens) / len(lens), 1),
                 'inBand': sum(1 for x in lens if 85 <= x <= 100)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--epochs', type=int, default=3)
    ap.add_argument('--lr', type=float, default=3e-4)
    ap.add_argument('--tag', default='')
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(DATA, encoding='utf8') if l.strip()]
    train = [r for r in rows if r['split'] == 'train']
    dev = [r for r in rows if r['split'] == 'dev-market']
    tok = T5Tokenizer.from_pretrained(MODEL, local_files_only=True)
    model = T5ForConditionalGeneration.from_pretrained(MODEL, local_files_only=True)
    base_out, base = evaluate(model, tok, dev)
    loader = DataLoader(Rows(train, tok), batch_size=4, shuffle=True)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
    model.train()
    for epoch in range(args.epochs):
        total = 0.0
        for batch in loader:
            out = model(**batch)
            loss = out.loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); opt.zero_grad()
            total += float(loss)
        print('epoch', epoch + 1, 'loss', round(total / len(loader), 4), flush=True)
    ft_out, ft = evaluate(model, tok, dev)
    suffix = f'-{args.tag}' if args.tag else ''
    (HERE / f'base-preds{suffix}.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in base_out), encoding='utf8')
    (HERE / f'ft-preds{suffix}.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in ft_out), encoding='utf8')
    metrics = {'trainRows': len(train), 'devRows': len(dev), 'epochs': args.epochs,
               'lr': args.lr, 'base': base, 'ft': ft}
    (HERE / f'metrics{suffix}.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(metrics, ensure_ascii=False))


if __name__ == '__main__':
    main()
