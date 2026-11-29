# Copy-then-edit clause repair (T99)

T84's one-shot feedback rewrite fixed none of the five flagged clauses. Test a
stronger prompt: first copy the record's result verbatim, then apply only the
stated problem as a minimal edit.

- `prompts.jsonl` — 5 copy-then-edit prompts built from T84's flagged clauses
  (record + old rewrite + problem).
- `outputs.jsonl` — Qwen3-1.7B page-v3 outputs (chat endpoint).
- `audit-input.jsonl` / `audit-out.jsonl` — independent audit of the 5 repairs.

## Results

- **0/5 OK.** The known errors persist:
  - hd4-013: still says 书房 (the wrong location);
  - hd4-004: the outermost-row contradiction remains;
  - hd4-003: the ice-blocking action is still assigned to 老麦;
  - hd4-007: the unsupported "没有机会" state judgment remains;
  - hd4-005: rewritten as "没有去看", contradicting the record.

## Reading

- Copy-then-edit does not help at 1.7B: the model copies the old sentence's
  errors instead of the record, or invents new content.
- Prompt-level repair is exhausted. Clause repair needs constrained editing
  against the record, a stronger teacher, training, or human edits.
- Keep T84's audit trail as the source of the 5 problem cases; do not claim a
  repair loop.

Label source: assistant audit; records from T80/T84.
