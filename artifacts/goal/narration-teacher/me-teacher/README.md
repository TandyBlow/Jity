# Assistant-as-teacher narration batch 1 (T42)

The local Qwen3-4B teacher is blocked by the memory guard, so this batch uses
the assistant itself as the teacher: 15 hand-written paragraphs for the first
unattempted harbor points (t072–t086), grounded in the point fragments.

- All 15 pass the same free-text check as the 4B samples (result binding,
  success/failure cues, sentence grounding >= 0.2, no out-of-source names or
  numbers, length 60–500).
- `sft-batch1.jsonl` adds the product-style prompt for direct training use.

Provenance: assistant-written (not a deployed model, not gold). Throughput is
bounded by the session context, so this arrives in batches; each batch is
checked before merging. Use it as a separate source and compare it with the 4B
teacher and self-generated data before mixing.

| file | purpose |
| --- | --- |
| `batch1.jsonl` | 15 pointId/text rows. |
| `sft-batch1.jsonl` | Same rows with the product prompt and target. |
