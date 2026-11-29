# -*- coding: utf-8 -*-
"""Eval with an explicit unresolved-item constraint appended to prompts."""
import argparse
import json
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

LINE = '注意：本回合的尝试没有成功，相关方向或结果仍是未知；正文不得写出结论。\n正文：\n'


def chat_prefix(tok, prompt):
    messages = [{'role': 'user', 'content': prompt}]
    try:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                       enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--adapter', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--split', default='dev-n2')
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16,
                                                 local_files_only=True).to(device)
    model = PeftModel.from_pretrained(model, args.adapter).eval()
    rows = [json.loads(line) for line in open(args.data, encoding='utf8') if line.strip()]
    rows = [r for r in rows if r['split'] == args.split]
    out = []
    for row in rows:
        prompt = row['prompt']
        if '（没有成功）' in prompt:
            prompt = prompt.replace('正文：\n', LINE)
        prefix = chat_prefix(tok, prompt)
        inputs = tok(prefix, return_tensors='pt', truncation=True, max_length=1000,
                     add_special_tokens=False).to(device)
        with torch.no_grad():
            gen = model.generate(**inputs, max_new_tokens=160, do_sample=False,
                                 pad_token_id=tok.pad_token_id)
        text = tok.decode(gen[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True).strip()
        out.append({'id': row['id'], 'prompt': row['prompt'], 'target': row['target'],
                    'constrained': '（没有成功）' in row['prompt'], 'pred': text})
    Path(args.out).write_text(json.dumps({'rows': out}, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({'rows': len(out),
                      'meanChars': round(sum(len(r['pred']) for r in out) / max(1, len(out)), 1)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
