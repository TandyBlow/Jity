# 1.7B v3 on new-scene prompts (T72)

Purpose: independently test the current narration product candidate on the T66
new worlds, which were not in its training data.

## Setup

- Model: `.local/models-narration/qwen15b-page-v3/model-Q4_K_M.gguf`
  (Qwen3-1.7B page-v3 LoRA), local `llama-server`, ctx 2048, temp 0.2, max 200.
- Inputs: 6 T66 rows per world (18 total), each `src` (product facts string) +
  `【正文】`.
- Judge: fresh assistant, src+output only, accept only if every element is
  supported and every settlement result (including partial/failed) is conveyed.

## Results

- Length: min 44, **median 146**, max 267; only **3/18** inside the 85–100
  training range; no invented 2+ digit numbers.
- Blind judge: **1/18 accept, 17/18 reject**; type counts fact 16, result 11,
  permission 6.
- Example (`ns-market-001`): the v3 model writes 「绕过夜市街口…两盏红绿灯…
  把名字贴到门上」 — unrelated to the market-stall scene, with invented events;
  the settlement result (asked around, nobody could say where the crate went)
  is not conveyed.

## Boundaries

One model, one GGUF path, 18/45 prompts, single seed, assistant judge; not the
browser wllama path and not a full product acceptance. The 0.5B model was used
only as a smoke test and is not counted here.

## Files

| file | purpose |
| --- | --- |
| `prompts.jsonl` | 18 prompts (id, src + 【正文】) |
| `v3-outputs.jsonl` | 18 v3 outputs |
| `judge-input.jsonl` | id/world/src/output for the blind judge |
| `judge-out.jsonl` | 18 verdicts with types and short reasons |

Source data: `artifacts/goal/new-scene-narration/` (T66).
