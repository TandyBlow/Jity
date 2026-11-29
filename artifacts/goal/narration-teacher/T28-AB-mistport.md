# Cross-world A/B on mistport (T28)

Do the harbor teacher rows (T23) transfer to a different unseen world? The T26
adapters are evaluated on the 8 mistport points (T02, test-only, different
characters and locations) with the hand-written A references as targets.

| metric | A2 base (same round) | B +53 s0 | S1 +53 s1 |
| --- | --- | --- | --- |
| charF1 | 0.560 | 0.819 | **0.864** |
| word order ratio | 0.401 | 0.552 | 0.583 |
| fact-word coverage | 0.807 | 0.933 | 0.927 |
| invented words | 8.5 | **4.8** | 7.1 |
| per-point wins vs A2 | — | **8/8** | **8/8** |

The older v13 adapter (previous round) scored 0.531 for reference.

B and S1 never saw mistport; both improve every point (+0.17 to +0.50) over the
same-round base. The effect replicates across two seeds.

Caveats: mistport is hand-authored test-only data, 8 points, one annotator;
single teacher; the A references are one reasonable writing, not style gold.
Raw outputs are published in `gen/{A2,B,S1}-mist.jsonl`.
