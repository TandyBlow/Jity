# Tagger micro-model test (T37)

Does the harbor teacher data help a deployable ~0.5M edit tagger, not just the
1.7B LoRA? Uses the narration lane's `hpc_narr_edit_gen.py` (1M config; 545k to
591k params), seed 0, 200 epochs.

| run | train | test | sim | copy |
| --- | --- | --- | --- | --- |
| drill holdout E, base | 89 | 29 | 0.440 | 0.352 |
| drill holdout E, +harbor | 142 | 29 | **0.449** | 0.352 |
| harbor eval, base | 118 | 16 | 0.599 | 0.683 |
| harbor eval, +harbor | 171 | 16 | **0.781** | 0.683 |

- Harbor eval: 0.599 → 0.781 with the 53 harbor rows, above copy (0.683).
- Drill holdout E: 0.440 → 0.449, no regression (copy 0.352).

Caveats: 16 harbor eval points, template-like targets, single seed; the tagger
is an edit model whose high similarity partly reflects keeping source text.

## Files

| file | purpose |
| --- | --- |
| `build_combined.py` | Rebuilds the four datasets in `.local/tagger-t37/`. |
| `out-E-base.json`, `out-E-aug.json`, `out-H-base.json`, `out-H-aug.json` | Raw run outputs (metrics + samples, no cluster paths). |

The training script (`frontend/scripts/hpc_narr_edit_gen.py`) is the narration
lane's; the local helper used to submit is untracked.
