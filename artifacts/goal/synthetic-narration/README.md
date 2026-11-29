# Synthetic-scene narration set (T19)

Four program-constructed points in a new scene (an estuary rescue station at
night) with four new characters, plus one hand-written reference each, all
passing the N16 grounding checker (0 problems).

This is a **synthetic training source**, not evaluation data and not gold. It
exists to cover scene and character diversity that the drill world's real runs
do not contain; the state is authored, so nothing here can support a
generalization claim by itself.

## Files

| file | purpose |
| --- | --- |
| `points.jsonl` | 4 point rows in the narration schema (`playerLine`, `resultLines`, `factsText`). |
| `references.json` | One reference per point; every clause cites source fragment indices. |
| `check_synth.py` | Runs the N16 checker with the four names added locally; the shared checker is not edited. |

## Points

| point | event | outcome | clauses | chars |
| --- | --- | --- | --- | --- |
| `synth-harbor-p1` | throw a life ring to the person below the pier | no success (rope snagged) | 4 | 113 |
| `synth-harbor-p2` | pull the person to the ladder with 林鸥 | partial (cannot climb) | 5 | 119 |
| `synth-harbor-p3` | swap the backup battery and start the pump (老鲁) | no success (corroded terminal) | 5 | 100 |
| `synth-harbor-p4` | call 阿澈 to bring the med kit | 阿澈 does not act | 5 | 85 |

19 clauses, 417 chars (104/point), verbatim source-to-clause similarity 0.958;
0 exact clause overlap with the real expansion batches.

## How to use

```bash
PYTHONUTF8=1 python -X utf8 artifacts/goal/synthetic-narration/check_synth.py
```

- Train-only. Never mix into evaluation; report it separately from real-run
  data.
- Proposed experiment: train the same narration model with and without this
  set, evaluate on the mistport cross-world set (T02, test-only) and the W1
  holdout; a gain on mistport with no loss on W1 is the only accepted evidence
  that synthetic scenes transfer.
- Single annotator (this session); facts and references authored together, so
  the checker verifies grounding, not realism.

## Boundaries

Four points, one synthetic scene, one annotator; no engine run produced this
state. The checker's attribute and result rules are the same N16 rules used for
real points; names are extended locally because the shared name list is built
from the drill world.
