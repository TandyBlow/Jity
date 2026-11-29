# -*- coding: utf-8 -*-
"""Train the T50 reviewer on all rows, save it, then apply to generation outputs and T46."""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

import torch
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

PROMPT = """判断正文是否只能使用下面的事实。
事实：
{facts}
正文：
{prose}
正文里如果出现事实没有的动作、原因、归属、否定、未发生的事件，或者把人物知道的范围写大了，就判不通过。
只输出一行：通过 或 不通过。
"""


def facts_of(row):
    if isinstance(row.get('facts'), list):
        return '；'.join(f'{item["id"]} {item["text"]}' for item in row['facts'])
    return row['facts']


def chat_prefix(tok, prompt):
    messages = [{'role': 'user', 'content': prompt}]
    try:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                       enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def target_of(row):
    return '不通过' if row['label'] == 'reject' else '通过'


def train(tok, model_path, rows, device, epochs, lr):
    model = AutoModelForCausalLM.from_pretrained(model_path, torch_dtype=torch.bfloat16,
                                                 local_files_only=True).to(device)
    model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05,
                                             target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj'],
                                             task_type='CAUSAL_LM'))
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr)
    for epoch in range(epochs):
        model.train()
        torch.manual_seed(epoch)
        order = torch.randperm(len(rows)).tolist()
        for start in range(0, len(rows), 4):
            chunk = [rows[i] for i in order[start:start + 4]]
            prefixes = [chat_prefix(tok, PROMPT.format(facts=facts_of(r), prose=r['prose'])) for r in chunk]
            texts = [p + target_of(r) + tok.eos_token for p, r in zip(prefixes, chunk)]
            lens = [len(tok(p, add_special_tokens=False)['input_ids']) for p in prefixes]
            enc = tok(texts, return_tensors='pt', padding=True, truncation=True, max_length=2048,
                      add_special_tokens=False)
            labels = enc['input_ids'].clone()
            for i, n in enumerate(lens):
                labels[i, :min(n, labels.size(1))] = -100
            labels[enc['attention_mask'] == 0] = -100
            loss = model(**{k: v.to(device) for k, v in enc.items()}, labels=labels.to(device)).loss
            opt.zero_grad(); loss.backward(); opt.step()
    model.eval()
    return model


def predict(tok, model, rows, device):
    out = []
    for row in rows:
        prefix = chat_prefix(tok, PROMPT.format(facts=facts_of(row), prose=row['prose']))
        inputs = tok(prefix, return_tensors='pt', truncation=True, max_length=2000,
                     add_special_tokens=False).to(device)
        with torch.no_grad():
            gen = model.generate(**inputs, max_new_tokens=6, do_sample=False,
                                 pad_token_id=tok.pad_token_id)
        text = tok.decode(gen[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True).strip()
        verdict = 'reject' if '不通过' in text else ('accept' if '通过' in text else 'unknown')
        out.append({**{k: row[k] for k in ('id', 'arm') if k in row}, 'verdict': verdict})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--eval-data', required=True)
    ap.add_argument('--t46', default=None)
    ap.add_argument('--adapter-out', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--epochs', type=int, default=6)
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    rows = [json.loads(line) for line in open(args.data, encoding='utf8') if line.strip()]
    model = train(tok, args.model, rows, device, args.epochs, 1e-4)
    model.save_pretrained(args.adapter_out)
    tok.save_pretrained(args.adapter_out)
    gen = [json.loads(line) for line in open(args.eval_data, encoding='utf8') if line.strip()]
    preds = predict(tok, model, gen, device)
    by_arm = defaultdict(lambda: defaultdict(int))
    for p in preds:
        by_arm[p.get('arm', 'unknown')][p['verdict']] += 1
    by_world = defaultdict(lambda: defaultdict(int))
    for p in preds:
        by_world[(p.get('world', '?'), p.get('arm', '?'))][p['verdict']] += 1
    result = {'gen': {arm: dict(counts) for arm, counts in by_arm.items()},
              'genByWorld': {f'{k[0]}/{k[1]}': dict(v) for k, v in by_world.items()}}
    if args.t46:
        t46 = [json.loads(line) for line in open(args.t46, encoding='utf8') if line.strip()]
        t46 = [r for r in t46 if r.get('label') in ('accept', 'reject')]
        tpred = predict(tok, model, t46, device)
        labels = {r['id']: r['label'] for r in t46}
        tp = fp = fn = tn = 0
        for p in tpred:
            y = labels[p['id']]
            if p['verdict'] == 'reject' and y == 'reject': tp += 1
            elif p['verdict'] == 'reject' and y == 'accept': fp += 1
            elif p['verdict'] == 'accept' and y == 'reject': fn += 1
            elif p['verdict'] == 'accept' and y == 'accept': tn += 1
        result['t46'] = {'n': len(tpred), 'acc': round((tp + tn) / max(1, len(tpred)), 3),
                         'rejectR': round(tp / max(1, tp + fn), 3),
                         'acceptR': round(tn / max(1, tn + fp), 3)}
    print(json.dumps(result, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps({'result': result, 'preds': preds},
                                         ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
