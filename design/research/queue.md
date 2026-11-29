# Research queue (data, distillation, generalization)

Third lane: training data, teacher/program labels, independent evaluation. Update
after each round; one line per item with status and evidence.

Date: 2026-11-29.

| item | status | next / evidence |
| --- | --- | --- |
| Cross-world narration set and transfer probe | done | N52: 8 points, 13 references, 0 checker problems; grouping AUC 0.56-0.65; projection 4/37; multi-reference label agreement 0.731. Next: expand to 20 points and 2 annotators. |
| Multi-reference evaluation protocol | pilot | 5 points with two references; report the reference-variance band beside every edit/grouping arm. Next: apply to the N27/N51 arms on world 1. |
| Cross-world semantic heads | open | Reuse `cross-world/world.json` (mistport names) for env/info existence probes; needs engine-format rows, not narration rows. |
| Semantic partial-state data (env_partial) | open | One train positive from E26; the partial-to-complete transition still yields a conflict fix set. |
| Teacher-label quality without an external teacher | open | Current "teacher" frames are search-fitted from hand gold (N40/N43). Next: compare search-fitted frames vs hand-written frames on the same fact sets. |
| Data-size curve on the narration corpus | paused | E41/E43/E46: 290 vs 339 rows no gain; needs new human/verified targets, not more template variants. |
