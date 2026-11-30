# -*- coding: utf-8 -*-
"""Zero-shot / LoRA pretrained reviewer on T50 natural-error pairs."""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

PROMPT = """判断正文是否只能使用下面的事实。
事实：
{facts}
正文：
{prose}
正文里如果出现事实没有的动作、原因、归属、否定、未发生的事件，或者把人物知道的范围写大了，就判不通过。
只输出一行：通过 或 不通过。
"""


def text_of(row):
    if isinstance(row['facts'], str):
        return row['facts']
    return '；'.join(f'{item["id"]} {item["text"]}' for item in row['facts'])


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
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--adapter', default=None)
    ap.add_argument('--max-len', type=int, default=2048)
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16,
                                                 local_files_only=True).to(device)
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()
    rows = [json.loads(line) for line in open(args.data, encoding='utf8') if line.strip()]
    preds = []
    for row in rows:
        prompt = PROMPT.format(facts=text_of(row), prose=row['prose'])
        prefix = chat_prefix(tok, prompt)
        inputs = tok(prefix, return_tensors='pt', truncation=True,
                     max_length=args.max_len - 32, add_special_tokens=False).to(device)
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=8, do_sample=False,
                                 pad_token_id=tok.pad_token_id)
        text = tok.decode(out[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True).strip()
        verdict = 'reject' if '不通过' in text else ('accept' if '通过' in text else 'unknown')
        preds.append({'id': row['id'], 'label': row['label'], 'types': row.get('types') or [],
                      'text': text[:20], 'verdict': verdict})
    known = [p for p in preds if p['verdict'] != 'unknown']
    tp = sum(1 for p in known if p['verdict'] == 'reject' and p['label'] == 'reject')
    fp = sum(1 for p in known if p['verdict'] == 'reject' and p['label'] == 'accept')
    fn = sum(1 for p in known if p['verdict'] == 'accept' and p['label'] == 'reject')
    tn = sum(1 for p in known if p['verdict'] == 'accept' and p['label'] == 'accept')
    by_type = defaultdict(lambda: [0, 0])
    for p in known:
        if p['label'] != 'reject':
            continue
        for kind in p['types'] or ['unknown']:
            by_type[kind][1] += 1
            by_type[kind][0] += 1 if p['verdict'] == 'reject' else 0
    summary = {
        'rows': len(rows), 'parsed': len(known),
        'acc': round((tp + tn) / max(1, len(known)), 3),
        'rejectR': round(tp / max(1, tp + fn), 3),
        'acceptR': round(tn / max(1, tn + fp), 3),
        'rejectP': round(tp / max(1, tp + fp), 3),
        'typeRecall': {k: round(v[0] / max(1, v[1]), 2) for k, v in by_type.items()},
    }
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps({'summary': summary, 'rows': preds},
                                         ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
