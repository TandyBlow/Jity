# -*- coding: utf-8 -*-
"""Zero-shot consistency: score facts under the prose with the base LM."""
import argparse
import json
import math
import statistics

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def facts_of(row):
    if isinstance(row['facts'], list):
        return [f['text'] for f in row['facts']]
    body = row['facts'].split('这一回合的结算结果：', 1)[-1]
    return [p.strip() for p in body.replace('；', '。').split('。') if len(p.strip()) >= 4]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16,
                                                 local_files_only=True).to(device)
    model.eval()
    rows = [json.loads(line) for line in open(args.data, encoding='utf8') if line.strip()]
    if args.limit:
        rows = rows[:args.limit]
    out = []
    for row in rows:
        scores = []
        for fact in facts_of(row):
            prefix = f'正文：{row["prose"]}\n事实：'
            prefix_ids = tok(prefix, add_special_tokens=False)['input_ids']
            full_ids = tok(prefix + fact, add_special_tokens=False)['input_ids']
            n_fact = len(full_ids) - len(prefix_ids)
            if n_fact <= 0:
                continue
            ids = torch.tensor([full_ids], device=device)
            with torch.no_grad():
                logits = model(ids).logits[0].float()
            logp = torch.log_softmax(logits[:-1], dim=-1)
            targets = ids[0, 1:]
            token_lp = logp.gather(1, targets.unsqueeze(1)).squeeze(1)
            fact_lp = token_lp[-n_fact:].mean().item()
            scores.append(fact_lp)
        out.append({'id': row['id'], 'label': row.get('label'), 'arm': row.get('arm'),
                    'world': row.get('world'),
                    'score': round(statistics.mean(scores), 4) if scores else None,
                    'facts': len(scores)})
    def auc(pos, neg):
        wins = ties = 0
        for a in pos:
            for b in neg:
                if a > b:
                    wins += 1
                elif a == b:
                    ties += 1
        return round((wins + 0.5 * ties) / max(1, len(pos) * len(neg)), 3)

    def kind(row):
        return 'rej' if row['id'].endswith('-rej') else ('ctl' if row['id'].endswith('-ctl') else 'org')

    known = [r for r in out if r['label'] in ('accept', 'reject') and r['score'] is not None]
    accept = [r['score'] for r in known if r['label'] == 'accept']
    reject = [r['score'] for r in known if r['label'] == 'reject']
    ctl = [r['score'] for r in known if kind(r) == 'ctl']
    org = [r['score'] for r in known if kind(r) == 'org']
    summary = {'n': len(known), 'acceptMean': round(statistics.mean(accept), 3) if accept else None,
               'rejectMean': round(statistics.mean(reject), 3) if reject else None,
               'auc': auc(accept, reject),
               'ctlMean': round(statistics.mean(ctl), 3) if ctl else None,
               'ctlAuc': auc(ctl, reject) if ctl else None,
               'orgAuc': auc(org, reject) if org else None}
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    with open(args.out, 'w', encoding='utf8') as f:
        json.dump({'summary': summary, 'rows': out}, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
