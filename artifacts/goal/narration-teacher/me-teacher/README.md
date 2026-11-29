# Assistant-as-teacher narration batch 1 (T42)

The local Qwen3-4B teacher is blocked by the memory guard, so this source uses
the assistant itself as the teacher: 45 hand-written paragraphs over three
batches (t072–t116), grounded in the point fragments.

- All 45 pass the same free-text check as the 4B samples (result binding,
  success/failure cues, sentence grounding >= 0.2, no out-of-source names or
  numbers, length 60–500; batch 1 had one rewrite).
- `sft-batch{1,2}.jsonl` add the product-style prompt for direct training use.

Provenance: assistant-written (not a deployed model, not gold). Throughput is
bounded by the session context, so this arrives in batches; each batch is
checked before merging. Use it as a separate source and compare it with the 4B
teacher and self-generated data before mixing.

| file | purpose |
| --- | --- |
| `batch1.jsonl`..`batch3.jsonl` | 15 pointId/text rows each. |
| `sft-batch1.jsonl`..`sft-batch3.jsonl` | Same rows with the product prompt and target. |

## Training arm M (T42)

Base+30 assistant rows: harbor charF1 0.632 (check 4/16), drill holdout 0.824,
mistport 0.776. Helps over the 0.410 base but underperforms 53 4B rows
(0.891/13-16); the copy-oriented checker penalizes the assistant's paraphrase.

