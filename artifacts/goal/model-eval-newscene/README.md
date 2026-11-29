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

- The explicit length instruction works for length only: median 92 and 6/18 in
  range (vs 1/18), but fact failures stay 17/18. Adding the “check each fact”
  checklist (C) hurts length (median 115) without improving facts.
- No prompt wording tested here lifts fact acceptance; the model needs training
  on new scenes or a structural fact constraint, not more prompt clauses.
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

Source data: `artifacts/goal/new-scene-narration/` (T66).
