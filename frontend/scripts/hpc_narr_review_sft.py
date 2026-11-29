# -*- coding: utf-8 -*-
"""LoRA reviewer: fine-tune Qwen3-0.6B to accept/reject T50 prose pairs."""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

PROMPT = """判断正文是否只能使用下面的事实。
事实：
{facts}
正文：
{prose}
正文里如果出现事实没有的动作、原因、归属、否定、未发生的事件，或者把人物知道的范围写大了，就判不通过。
只输出一行：通过 或 不通过。
"""


def facts_text(row):
    return '；'.join(f'{item["id"]} {item["text"]}' for item in row['facts'])


def chat_prefix(tok, prompt):
    messages = [{'role': 'user', 'content': prompt}]
    try:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                       enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def target_of(row):
    return '不通过' if row['label'] == 'reject' else '通过'


def batch(tok, rows, device):
    prefixes = [chat_prefix(tok, PROMPT.format(facts=facts_text(r), prose=r['prose'])) for r in rows]
    texts = [p + target_of(r) + tok.eos_token for p, r in zip(prefixes, rows)]
    lens = [len(tok(p, add_special_tokens=False)['input_ids']) for p in prefixes]
    enc = tok(texts, return_tensors='pt', padding=True, truncation=True, max_length=2048,
              add_special_tokens=False)
    labels = enc['input_ids'].clone()
    for i, n in enumerate(lens):
        labels[i, :min(n, labels.size(1))] = -100
    labels[enc['attention_mask'] == 0] = -100
    return {k: v.to(device) for k, v in enc.items()}, labels.to(device)


def train(tok, model_path, rows, device, epochs, lr):
    model = AutoModelForCausalLM.from_pretrained(model_path, torch_dtype=torch.bfloat16,
                                                 local_files_only=True).to(device)
    lora = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05,
                      target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj'],
                      task_type='CAUSAL_LM')
    model = get_peft_model(model, lora)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr)
    for epoch in range(epochs):
        model.train()
        torch.manual_seed(epoch)
        order = torch.randperm(len(rows)).tolist()
        for start in range(0, len(rows), 4):
            chunk = [rows[i] for i in order[start:start + 4]]
            inputs, labels = batch(tok, chunk, device)
            loss = model(**inputs, labels=labels).loss
            opt.zero_grad(); loss.backward(); opt.step()
    model.eval()
    return model


def predict(tok, model, rows, device):
    out = []
    for row in rows:
        prefix = chat_prefix(tok, PROMPT.format(facts=facts_text(row), prose=row['prose']))
        inputs = tok(prefix, return_tensors='pt', truncation=True, max_length=2000,
                     add_special_tokens=False).to(device)
        with torch.no_grad():
            gen = model.generate(**inputs, max_new_tokens=6, do_sample=False,
                                 pad_token_id=tok.pad_token_id)
        text = tok.decode(gen[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True).strip()
        verdict = 'reject' if '不通过' in text else ('accept' if '通过' in text else 'unknown')
        out.append({'id': row['id'], 'label': row['label'], 'types': row.get('types') or [],
                    'verdict': verdict})
    return out


def metrics(preds):
    known = [p for p in preds if p['verdict'] != 'unknown']
    tp = sum(1 for p in known if p['verdict'] == 'reject' and p['label'] == 'reject')
    fp = sum(1 for p in known if p['verdict'] == 'reject' and p['label'] == 'accept')
    fn = sum(1 for p in known if p['verdict'] == 'accept' and p['label'] == 'reject')
    tn = sum(1 for p in known if p['verdict'] == 'accept' and p['label'] == 'accept')
    prec = tp / max(1, tp + fp); rec = tp / max(1, tp + fn)
    return {'n': len(known), 'acc': round((tp + tn) / max(1, len(known)), 3),
            'rejectP': round(prec, 3), 'rejectR': round(rec, 3),
            'rejectF1': round(2 * prec * rec / max(1e-9, prec + rec), 3),
            'acceptR': round(tn / max(1, tn + fp), 3)}


def group_of(row):
    return tuple(f['text'] for f in row['facts'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--aux', default=None)
    ap.add_argument('--out', required=True)
    ap.add_argument('--epochs', type=int, default=6)
    ap.add_argument('--aux-epochs', type=int, default=2)
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    rows = [json.loads(line) for line in open(args.data, encoding='utf8') if line.strip()]
    aux = []
    if args.aux:
        aux = [json.loads(line) for line in open(args.aux, encoding='utf8') if line.strip()]
    groups = sorted({group_of(r) for r in rows})
    folds = [set(groups[i::5]) for i in range(5)]
    out = {'rows': len(rows), 'aux': len(aux), 'runs': []}
    for mode, train_extra, epochs in [('t50', [], args.epochs),
                                      ('t50+t46', aux, args.aux_epochs)]:
        fold_metrics, type_hits = [], defaultdict(lambda: [0, 0])
        for held in folds:
            train_rows = [r for r in rows if group_of(r) not in held] + train_extra
            test = [r for r in rows if group_of(r) in held]
            model = train(tok, args.model, train_rows, device, epochs, 1e-4)
            preds = predict(tok, model, test, device)
            del model
            torch.cuda.empty_cache()
            fold_metrics.append(metrics(preds))
            for p in preds:
                if p['label'] != 'reject':
                    continue
                for kind in p['types'] or ['unknown']:
                    type_hits[kind][1] += 1
                    type_hits[kind][0] += 1 if p['verdict'] == 'reject' else 0
        res = {'mode': mode, 'foldMean': {k: round(statistics.mean(m[k] for m in fold_metrics), 3)
                                          for k in ('acc', 'rejectP', 'rejectR', 'rejectF1', 'acceptR')},
               'typeRecall': {k: round(v[0] / max(1, v[1]), 2) for k, v in type_hits.items()}}
        out['runs'].append(res)
        print(json.dumps(res, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
