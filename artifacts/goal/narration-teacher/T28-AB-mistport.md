# Cross-world A/B on mistport (T28)

Do the harbor teacher rows (T23) transfer to a different unseen world? The two
T26 adapters are evaluated on the 8 mistport points (T02, test-only, different
characters and locations) with the hand-written A references as targets.

| metric | A (base) | B (base+teacher) |
| --- | --- | --- |
| charF1 | 0.531 | **0.819** |
| word order ratio | 0.352 | 0.552 |
| fact-word coverage | 0.765 | 0.933 |
| invented words | 9.0 | **4.8** |
| per-point wins | — | **8/8** |

Per-point charF1 rises on every point (+0.171 to +0.502); invented words fall on
7/8. B never saw mistport; the gain is a cross-world effect of the 53 harbor
teacher rows.

Caveats: mistport is hand-authored test-only data, 8 points, one annotator;
single training seed; the A references are one reasonable writing, not gold for
style.

Raw outputs stay in `.local/narr-train/` (untracked).
