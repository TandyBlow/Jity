# Apply: matched-pair contrastive support training

Suggested change to `artifacts/goal/micro-workflow/train_support_head.py`.
Not applied; the semantic lane owns the trainer.

## 1. Build the pair map after loading rows

```python
pair_map = {}
for row in rows:
    if row['label'] and row.get('reason') == 'verified_present':
        pair_map[row['claim']] = row
neg_map = {}
for row in rows:
    if (not row['label']) and row.get('reason') == 'other_fact_set':
        neg_map.setdefault(row['claim'], row)
```

Use only rows in the training split; never include the holdout prefix
(`sm10-` info, `sm6-` env) in the pair map.

## 2. Add the pair term in the training loop

After the per-row CE loss:

```python
loss = lossf(logits, torch.tensor([label], device=device))
if label and row['claim'] in neg_map:
    neg = neg_map[row['claim']]
    text_neg = f"主张：{neg['claim']}\n结算事实：{neg['facts']}"
    nids, nmask = encode(tok, text_neg)
    nlogits = model(nids.to(device), nmask.to(device))
    s_pos = logits[0, 1] - logits[0, 0]
    s_neg = nlogits[0, 1] - nlogits[0, 0]
    loss = loss + torch.nn.functional.softplus(-(s_pos - s_neg))
loss.backward()
```

## 3. Route by field and rule

- Info: rule `claim in facts` (punctuation-stripped) scores 0.871; use it first.
  For rule misses, use the model (20 hard negatives are the target).
- Env: the rule scores 0.509; use the pairwise model (CV 0.705).
- Cross-world: rule first (mistport 12/12); model only on rule misses.

## 4. Expected evidence and checks

- Info CV: 0.663 → 0.782 acc, F1 0.577 → 0.698 (still below the 0.871 rule).
- Env CV: 0.532 → 0.705 acc, F1 0.648 → 0.751 (above the 0.509 rule).
- Fixed holdout: 5/10 → 9/10 across 3 seeds.
- Acceptance: rerun the deployment parity gate; report rule and model numbers
  separately; keep `support-pairs.jsonl` as the pair view.
