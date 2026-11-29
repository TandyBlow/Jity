# -*- coding: utf-8 -*-
"""Per-fact zero-shot reviewer: ask the model about each fact separately, OR the violations."""
import argparse
import json
import re

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

PROMPT = """事实：{fact}
正文：{prose}
正文是否与这条事实冲突？正文没有写到这条事实时不算冲突。
只输出一行：冲突 或 不冲突。
"""


def chat_prefix(tok, prompt):
    messages = [{'role': 'user', 'content': prompt}]
    try:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                       enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def facts_of(row):
    if isinstance(row['facts'], list):
        return [(f.get('id', str(i)), f['text']) for i, f in enumerate(row['facts'])]
    body = row['facts'].split('这一回合的结算结果：', 1)[-1]
    parts = [p.strip() for p in re.split('[；;。]', body) if len(p.strip()) >= 4]
    return [(str(i), p) for i, p in enumerate(parts)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16,
                                                 local_files_only=True).to(device)
    model.eval()
    rows = [json.loads(line) for line in open(args.data, encoding='utf8') if line.strip()]
    if args.limit:
        rows = rows[:args.limit]
    out = []
    for row in rows:
        flags = []
        for fid, fact in facts_of(row):
            prefix = chat_prefix(tok, PROMPT.format(fact=fact, prose=row['prose']))
            inputs = tok(prefix, return_tensors='pt', truncation=True, max_length=2000,
                         add_special_tokens=False).to(device)
            with torch.no_grad():
                gen = model.generate(**inputs, max_new_tokens=6, do_sample=False,
                                     pad_token_id=tok.pad_token_id)
            text = tok.decode(gen[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True).strip()
            if '不冲突' in text:
                flag = False
            elif '冲突' in text:
                flag = True
            else:
                flag = False
            if flag:
                flags.append(fid)
        verdict = 'reject' if flags else 'accept'
        out.append({'id': row['id'], 'label': row.get('label'), 'verdict': verdict,
                    'flagged': flags, 'violated': row.get('violated') or []})
    known = [p for p in out if p['label'] in ('accept', 'reject')]
    tp = sum(1 for p in known if p['verdict'] == 'reject' and p['label'] == 'reject')
    fp = sum(1 for p in known if p['verdict'] == 'reject' and p['label'] == 'accept')
    fn = sum(1 for p in known if p['verdict'] == 'accept' and p['label'] == 'reject')
    tn = sum(1 for p in known if p['verdict'] == 'accept' and p['label'] == 'accept')
    gold_hit = hit = 0
    for p in known:
        if p['label'] != 'reject' or not p['violated']:
            continue
        gold_hit += 1
        hit += 1 if set(p['flagged']) & set(p['violated']) else 0
    summary = {'rows': len(out), 'n': len(known),
               'acc': round((tp + tn) / max(1, len(known)), 3),
               'rejectR': round(tp / max(1, tp + fn), 3),
               'acceptR': round(tn / max(1, tn + fp), 3),
               'localization': round(hit / max(1, gold_hit), 3)}
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    with open(args.out, 'w', encoding='utf8') as f:
        json.dump({'summary': summary, 'rows': out}, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
