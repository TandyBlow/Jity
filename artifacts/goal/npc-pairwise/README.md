# NPC pairwise ranking probe (T85)

T71 showed T70-scale pointwise ranking transfers to new worlds at 0.467, below
the lexical baseline 0.567. Test whether a pairwise objective (the Goal's
"matched-pair training" axis) fixes the cross-world gap.

- Train: T70 real-template sets, `split=train` (63 sets), same char 1-3 gram
  TF-IDF on `state + candidate` as T71's probe.
- Test: T71 cross-world sets (60; three worlds).
- Arms: pointwise (replication), pairwise (chosen vs each other), pairwise with
  hard negatives (negative reasonable >= 4), lexical bigram overlap (baseline).

## Results

| arm | polar | inn | ship | all |
| --- | --- | --- | --- | --- |
| pointwise | 0.50 | 0.50 | 0.40 | 0.467 |
| pairwise | 0.50 | 0.55 | 0.40 | **0.483** |
| pairwise + hard neg | 0.50 | 0.50 | 0.45 | 0.483 |
| lexical bigram | 0.70 | 0.40 | 0.60 | **0.567** |
| chance | — | — | — | 0.333 |

- Pairwise improves the pointwise arm by ~1.6 points overall (inn +0.05), but
  remains below the lexical baseline by 8.4 points.
- Hard negatives do not add beyond plain pairwise (ship +0.05, inn -0.05).
- The lexical baseline wins on polar/ship and loses on inn; no learned arm
  overtakes it overall.

## Reading

- The training objective is not the cross-world bottleneck: switching pointwise
  → pairwise moves the needle by ~1.5 points, far less than the 10-point lexical
  gap. The representation (`state + candidate` TF-IDF) and the labels are.
- Lexical overlap remains a strong confound on polar/ship; inn is where the
  learned arms do better (0.55 vs 0.40), so world-level effects dominate.
- Next: structured state/action features or a stronger encoder; do not keep
  tuning the loss. Do not report 0.483 as cross-world capability.

Label source: T70 assistant ratings/choice; T71 test-only assistant sets.
