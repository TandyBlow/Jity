# -*- coding: utf-8 -*-
"""Fine-tune Randeng-T5 (encoder-decoder) on the adjust generation task."""
import argparse
import json
import random
import time
from pathlib import Path

import torch
from transformers import T5ForConditionalGeneration, T5Tokenizer


def load_rows(path):
    return [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--epochs', type=int, default=10)
    ap.add_argument('--lr', type=float, default=1e-4)
    ap.add_argument('--batch', type=int, default=8)
    ap.add_argument('--max-in', type=int, default=384)
    ap.add_argument('--max-out', type=int, default=96)
    ap.add_argument('--seed', type=int, default=20261201)
    ap.add_argument('--predictions', default=None)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    rows = load_rows(args.data)
    train = [r for r in rows if r['split'] == 'train']
    tok = T5Tokenizer.from_pretrained(args.model, legacy=True)
    if args.check:
        enc = tok([r['prompt'] for r in train[:2]], padding=True, truncation=True, max_length=args.max_in, return_tensors='pt')
        lab = tok([r['target'] for r in train[:2]], padding=True, truncation=True, max_length=args.max_out, return_tensors='pt')
        print('check ok', enc['input_ids'].shape, lab['input_ids'].shape,
              tok.decode(enc['input_ids'][0][:24]))
        return
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = T5ForConditionalGeneration.from_pretrained(args.model).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
    for epoch in range(args.epochs):
        model.train()
        random.shuffle(train)
        total = 0.0
        for start in range(0, len(train), args.batch):
            chunk = train[start:start + args.batch]
            enc = tok([r['prompt'] for r in chunk], padding=True, truncation=True,
                      max_length=args.max_in, return_tensors='pt').to(device)
            lab = tok([r['target'] for r in chunk], padding=True, truncation=True,
                      max_length=args.max_out, return_tensors='pt').input_ids.to(device)
            lab[lab == tok.pad_token_id] = -100
            out = model(input_ids=enc['input_ids'], attention_mask=enc['attention_mask'], labels=lab)
            out.loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            opt.zero_grad()
            total += float(out.loss)
        print(json.dumps({'epoch': epoch + 1, 'loss': round(total / max(1, len(train) // args.batch), 4)}), flush=True)
    model.save_pretrained(args.out)
    tok.save_pretrained(args.out)
    model.eval()
    preds = []
    started = time.time()
    for split in ('eval', 'train'):
        subset = [r for r in rows if r['split'] == split]
        for r in subset:
            enc = tok(r['prompt'], return_tensors='pt', truncation=True, max_length=args.max_in).to(device)
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=args.max_out, num_beams=1, do_sample=False)
            text = tok.decode(out[0], skip_special_tokens=True).strip()
            preds.append({'id': r['id'], 'split': split, 'prompt': r['prompt'],
                          'target': r['target'], 'pred': text})
        print(json.dumps({'split': split, 'rows': len(subset)}), flush=True)
    summary = {'rows': len(preds), 'seconds': round(time.time() - started, 1),
               'params': sum(p.numel() for p in model.parameters())}
    print(json.dumps({'eval': summary}, ensure_ascii=False))
    if args.predictions:
        Path(args.predictions).write_text(
            json.dumps({'summary': summary, 'rows': preds}, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
