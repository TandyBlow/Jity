# -*- coding: utf-8 -*-
"""Few-shot generation with a larger pretrained model (teacher probe)."""
import argparse
import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

HEAD = """你是中文小说作者。下面是这一回合已经结算的事实，请写成{name}视角的小说正文，按这一回合的内容决定长短。
要求：只写事实里明确出现的动作、位置、外观和结果；不要复述清单；不要新增人物、地点、物品、事件、数字、伤情、往事或心理活动；事实里没有直接引用的原话时不要写对白；短句，分 2 到 3 段。
"""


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
    ap.add_argument('--split', required=True)
    ap.add_argument('--shots', type=int, default=3)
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
    shots = [r for r in rows if r['split'] == 'train' and '路明非' in r['prompt']][:args.shots]
    eval_rows = [r for r in rows if r['split'] == args.split]
    if args.limit:
        eval_rows = eval_rows[:args.limit]
    out = []
    for row in eval_rows:
        parts = []
        for shot in shots:
            parts.append(HEAD.format(name='路明非') + '事实：\n' + shot['prompt'].split('事实：', 1)[-1]
                         .rsplit('正文：', 1)[0].strip() + '\n正文：\n' + shot['target'] + '\n\n')
        facts = row['prompt'].split('事实：', 1)[-1].rsplit('正文：', 1)[0].strip()
        parts.append(HEAD.format(name='路明非') + '事实：\n' + facts + '\n正文：\n')
        prefix = chat_prefix(tok, ''.join(parts))
        inputs = tok(prefix, return_tensors='pt', truncation=True, max_length=3000,
                     add_special_tokens=False).to(device)
        with torch.no_grad():
            gen = model.generate(**inputs, max_new_tokens=200, do_sample=False,
                                 pad_token_id=tok.pad_token_id)
        text = tok.decode(gen[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True).strip()
        out.append({'id': row['id'], 'prompt': row['prompt'], 'target': row['target'], 'pred': text})
    Path(args.out).write_text(json.dumps({'rows': out, 'shots': args.shots},
                                         ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({'rows': len(out),
                      'meanChars': round(sum(len(r['pred']) for r in out) / max(1, len(out)), 1)},
                     ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
