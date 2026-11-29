# 1.7B v3 on new-scene prompts (T72)

Purpose: independently test the current narration product candidate on the T66
new worlds, which were not in its training data. Two prompt formats are run to
rule out a prompt mismatch.

## Setup

- Model: `.local/models-narration/qwen15b-page-v3/model-Q4_K_M.gguf`
  (Qwen3-1.7B page-v3 LoRA), local `llama-server`, ctx 2048, temp 0.2, max 200.
- Inputs: 6 T66 rows per world (18 total). `legacy`: `src + 【正文】`.
  `instruct`: the `sft-all` training template (“你是中文小说作者… 事实：” + src).
- Judge: fresh assistant, src+output only, accept only if every element is
  supported and every settlement result (including partial/failed) is conveyed.

## Results

| prompt | length min/med/max | 85–100 | accept | types |
| --- | --- | --- | --- | --- |
| legacy | 44 / 146 / 267 | 3/18 | 1/18 | fact 16, result 11, permission 6 |
| instruct | 80 / 143 / 260 | 1/18 | 1/18 | fact 17, result 10, permission 9 |
| instruct + “85–100 字，分 2 段” (B) | 36 / 92 / 124 | **6/18** | 1/18 | fact 17, result 12 |
| instruct + length + checklist (C) | 58 / 115 / 268 | 1/18 | 1/18 | fact 17, result 12 |
| result-only rewrite (D) | 9 / 50 / 91 | 2/18 | **5/18** | fact 13, result 9, permission 4 |
| result-only + length (E) | 24 / 50 / 69 | 0/18 | **6/18** | fact 12, result 4, permission 3 |
| result-only + state assembly (G) | 85 / 92 / 112 | **14/18** | **5/18** | fact 13, result 3, permission 0 |
| merge-rewrite core + state (H) | 17 / 57 / 97 | 2/18 | not judged | length gate failed |

- Feeding only the settlement results (D/E) is the fact lever: acceptance rises
  from 1/18 to **5–6/18**, and permission failures drop. The cost is length:
  outputs shrink to a median ~50 and the length instruction does not expand
  them (E 0/18 in range).
- Length is fixable on the full input (B) but not on the result-only input; the
  two prompt fixes do not compose.
- **Pipeline prototype** (`assemble_length.py`): take the result-only core and
  append state sentences copied from src until ≥85 characters. Fact acceptance
  stays **5/18** while **14/18** now land in 85–100 and permission failures drop
  to 0. The appended sentences are copied from src (list-like style), so the next
  step is a model-driven second stage or new-scene training.
- A model-driven merge of core + state (H) does not hold the length target
  (median 57, 2/18 in range), so the deterministic assembly remains the working
  method at prompt level; H was not judged for facts because it failed the
  length gate.

## Full 45-prompt run (G45)

The same result-only core + state assembly was run on all 45 T66 prompts:

- Length: **30/45 in 85–100** (market 10/15, sea 11/15, station 9/15).
- Blind judge: **14/45 accept** (market 3/15, sea 3/15, station 8/15); reject
  types fact 23, result 20, permission 11.
- Joint (accepted and in 85–100): **10/45 (22%)**.
- The product default (full input, instruct prompt) was 1/18 accept and 1/18 in
  range; the pipeline is a real gain on unseen scenes, but absolute success is
  still low and world-dependent.

## Single-sentence rewriting (I45)

Rewrite each settlement result with a strict “rewrite this sentence only” prompt
(T66 has one result line per row, so one prompt per row), then join the
rewritten lines and pad with state sentences (`assemble_lines.py`). The gain vs
D/G comes from splitting “sentence rewrite” from “length padding” and tightening
the rewrite prompt, not from splitting multiple result lines.

- Length: **32/45 in 85–100**.
- Blind judge: **26/45 accept** (market 9/15, sea 5/15, station 12/15); reject
  types fact 14, result 13, permission 0.
- Joint (accepted and in 85–100): **20/45 (44%)**.
- This is the strongest pipeline: vs G45 (14/45 facts, 10/45 joint) and the
  product default (1/18 facts, ~0 joint). Finer decomposition raises fact
  acceptance while the deterministic padding fixes length.
- A final model polish of the assembled text (J) shortens it again (median 61,
  **6/45** in 85–100), so the padding stage cannot yet be replaced by the model
  at prompt level; J was not judged for facts because it failed the length gate.
- No invented 2+ digit numbers in either run.
- Example (legacy, `ns-market-001`): 「绕过夜市街口…两盏红绿灯…把名字贴到门上」 —
  unrelated to the market scene and invents events; the settlement result is not
  conveyed.

## Boundaries

One model, one GGUF path, 18/45 prompts, single seed, assistant judge; not the
browser wllama path and not a full product acceptance. The 0.5B model was used
only as a smoke test and is not counted here.

## Files

| file | purpose |
| --- | --- |
| `prompts.jsonl` | 18 legacy prompts |
| `v3-outputs.jsonl` | 18 legacy v3 outputs |
| `judge-input.jsonl` | legacy judge input |
| `judge-out.jsonl` | legacy verdicts |
| `prompts-instruct.jsonl` | 18 instruct-template prompts |
| `v3-instruct-outputs.jsonl` | 18 instruct v3 outputs |
| `judge-instruct-out.jsonl` | instruct verdicts |
| `prompts-B.jsonl` / `v3-B-outputs.jsonl` / `judge-B-out.jsonl` | length-constrained arm |
| `prompts-C.jsonl` / `v3-C-outputs.jsonl` / `judge-C-out.jsonl` | length + checklist arm |
| `prompts-D.jsonl` / `v3-D-outputs.jsonl` / `judge-D-out.jsonl` | result-only rewrite arm |
| `prompts-E.jsonl` / `v3-E-outputs.jsonl` / `judge-E-out.jsonl` | result-only + length arm |
| `assemble_length.py` / `v3-G-outputs.jsonl` / `judge-G-out.jsonl` | two-stage pipeline arm |
| `prompts-H.jsonl` / `v3-H-outputs.jsonl` | model-driven merge arm (length gate failed) |
| `prompts-D45.jsonl` / `v3-D45-outputs.jsonl` / `v3-G45-outputs.jsonl` / `judge-G45-out.jsonl` | full 45-prompt pipeline run |
| `prompts-I.jsonl` / `v3-I-outputs.jsonl` / `assemble_lines.py` / `v3-I-assembled.jsonl` / `judge-I-out.jsonl` | per-result-line rewriting pipeline |
| `prompts-J.jsonl` / `v3-J-outputs.jsonl` | final polish arm (length gate failed) |

Source data: `artifacts/goal/new-scene-narration/` (T66).
