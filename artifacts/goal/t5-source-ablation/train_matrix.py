# -*- coding: utf-8 -*-
"""T106: data-source ablation with the local 77M T5. Train on T66 only, runtime
only, or both; evaluate on T66 dev-market and runtime held-out sessions."""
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


def load(path):
    return [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]


def train(rows, tok, epochs, lr):
    model = T5ForConditionalGeneration.from_pretrained(MODEL, local_files_only=True)
    loader = DataLoader(Rows(rows, tok), batch_size=4, shuffle=True)
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    model.train()
    for epoch in range(epochs):
        total = 0.0
        for batch in loader:
            loss = model(**batch).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); opt.zero_grad()
            total += float(loss)
        print('epoch', epoch + 1, 'loss', round(total / len(loader), 4), flush=True)
    return model


def evaluate(model, tok, rows):
    model.eval()
    out = []
    with torch.no_grad():
        for r in rows:
            x = tok(r['prompt'], max_length=512, truncation=True, return_tensors='pt')
            ids = model.generate(**x, max_new_tokens=180, do_sample=False)
            out.append({'id': r['id'], 'pred': tok.decode(ids[0], skip_special_tokens=True).strip()})
    f1 = sum(char_f1(o['pred'], t['target']) for o, t in zip(out, rows)) / len(rows)
    lens = [len(o['pred']) for o in out]
    return out, {'n': len(rows), 'charF1': round(f1, 3),
                 'lenMean': round(sum(lens) / len(lens), 1),
                 'inBand': sum(1 for x in lens if 85 <= x <= 100)}


def main():
    tok = T5Tokenizer.from_pretrained(MODEL, local_files_only=True)
    t66 = load(ROOT / 'artifacts/goal/new-scene-narration/sft-t66.jsonl')
    rt = load(HERE.parent / 't5-runtime/sft-runtime.jsonl')
    t66_train = [r for r in t66 if r['split'] == 'train']
    t66_dev = [r for r in t66 if r['split'] == 'dev-market']
    rt_train = [r for r in rt if r['split'] == 'train']
    rt_test = [r for r in rt if r['split'] == 'test']
    arms = {
        't66': (t66_train, 6),
        'rt': (rt_train, 10),
        'both': (t66_train + rt_train, 8),
    }
    out = {}
    for name, (rows, epochs) in arms.items():
        model = train(rows, tok, epochs, 5e-4)
        for eval_name, eval_rows in (('t66', t66_dev), ('rt', rt_test)):
            preds, metrics = evaluate(model, tok, eval_rows)
            (HERE / f'{name}-on-{eval_name}-preds.jsonl').write_text(
                ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in preds), encoding='utf8')
            out[f'{name}-on-{eval_name}'] = metrics
    (HERE / 'matrix.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
