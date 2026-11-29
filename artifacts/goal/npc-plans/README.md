# NPC continuous plans (T96)

Fills the NPC-planning gap (continuous plans, collaboration, knowledge limits,
failure feedback) in two new worlds.

- `rows.jsonl` — 40 records: `npc{name,role,personality}, state, recent[3],
  goal, plan[2-4 {step,condition}], collaboration[{with,what}],
  knowledgeLimits[], failureFeedback`; split by world: 20 train (port) /
  20 dev (rescue).
- Coverage: 120 plan steps, 52 collaboration links, 80 knowledge limits; no
  duplicate states.
- `check_t96.py` — structural gate: plan size 2-4, recent exactly 3,
  collaboration 0-2, knowledge 1-3, non-empty fallback, split.
- Audit (assistant-authored, independent assistant):
  - `audit-first.jsonl` — 14 sampled records, **12 OK**; two problems:
    np96a-011 plan step duplicated a recent action; np96b-019 condition
    contradicted the plan.
  - Both fixed; `audit-recheck.jsonl` — **2/2 OK**.

```bash
python artifacts/goal/npc-plans/check_t96.py
```

Label source: assistant-authored plans, independent assistant audit; not rule
gold. Use for training/eval of plan continuation, collaboration and knowledge
limits.
