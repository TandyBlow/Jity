# -*- coding: utf-8 -*-
"""LoRA fine-tune a pretrained small model on the merged narration SFT set."""
import argparse
import json
import statistics
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer


def load_rows(path, split_filter=None):
    rows = [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]
    if split_filter:
        rows = [row for row in rows if row['split'] == split_filter]
    return rows


def chat_prefix(tok, prompt):
    messages = [{'role': 'user', 'content': prompt}]
    try:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                       enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def batch(tok, rows, max_len, device):
    prefixes = [chat_prefix(tok, row['prompt']) for row in rows]
    texts = [prefix + row['target'] + tok.eos_token for prefix, row in zip(prefixes, rows)]
    prompt_lens = [len(tok(prefix, add_special_tokens=False)['input_ids']) for prefix in prefixes]
    enc = tok(texts, return_tensors='pt', padding=True, truncation=True,
              max_length=max_len, add_special_tokens=False)
    labels = enc['input_ids'].clone()
    for i, n in enumerate(prompt_lens):
        labels[i, :min(n, labels.size(1))] = -100
    labels[enc['attention_mask'] == 0] = -100
    return {k: v.to(device) for k, v in enc.items()}, labels.to(device)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--epochs', type=int, default=3)
    ap.add_argument('--lr', type=float, default=2e-4)
    ap.add_argument('--lora-r', type=int, default=16)
    ap.add_argument('--max-len', type=int, default=1024)
    ap.add_argument('--batch', type=int, default=2)
    ap.add_argument('--grad-accum', type=int, default=8)
    ap.add_argument('--eval-split', default=None)
    ap.add_argument('--predictions', default=None)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--max-new', type=int, default=160)
    ap.add_argument('--adapter', default=None)
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16,
                                                 local_files_only=True).to(device)
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    if args.epochs == 0:
        model.eval()
    lora = LoraConfig(r=args.lora_r, lora_alpha=2 * args.lora_r, lora_dropout=0.05,
                      target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj',
                                      'gate_proj', 'up_proj', 'down_proj'],
                      task_type='CAUSAL_LM')
    if args.epochs > 0:
        model = get_peft_model(model, lora)
    train = [row for row in load_rows(args.data) if row['split'] == 'train']
    if args.limit:
        train = train[:args.limit]
    opt = None
    if args.epochs > 0:
        opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr)
    step = 0
    for epoch in range(args.epochs):
        model.train()
        torch.manual_seed(epoch)
        order = torch.randperm(len(train)).tolist()
        for start in range(0, len(train), args.batch):
            chunk = [train[i] for i in order[start:start + args.batch]]
            inputs, labels = batch(tok, chunk, args.max_len, device)
            out = model(**inputs, labels=labels)
            loss = out.loss / args.grad_accum
            loss.backward()
            step += 1
            if step % args.grad_accum == 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step(); opt.zero_grad()
            if step % 20 == 0:
                print(json.dumps({'step': step, 'loss': round(float(loss) * args.grad_accum, 4)}), flush=True)
    if opt is not None:
        opt.step(); opt.zero_grad()
        model.save_pretrained(args.out)
        tok.save_pretrained(args.out)
    if args.eval_split:
        rows = load_rows(args.data, args.eval_split)
        model.eval()
        preds = []
        started = time.time()
        for row in rows:
            prefix = chat_prefix(tok, row['prompt'])
            inputs = tok(prefix, return_tensors='pt', truncation=True,
                         max_length=args.max_len - 200, add_special_tokens=False).to(device)
            with torch.no_grad():
                out = model.generate(**inputs, max_new_tokens=args.max_new, do_sample=False,
                                     pad_token_id=tok.pad_token_id)
            text = tok.decode(out[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True)
            preds.append({'id': row['id'], 'prompt': row['prompt'], 'target': row['target'],
                          'pred': text.strip()})
        elapsed = round(time.time() - started, 1)
        summary = {'rows': len(preds), 'seconds': elapsed,
                   'meanChars': round(statistics.mean(len(p['pred']) for p in preds), 1)}
        print(json.dumps({'eval': summary}, ensure_ascii=False))
        if args.predictions:
            Path(args.predictions).write_text(
                json.dumps({'summary': summary, 'rows': preds}, ensure_ascii=False, indent=1),
                encoding='utf8')


if __name__ == '__main__':
    main()
