# Narration permission-isolation test spec

Invariant: no narration action may change `WorldState`, `stateDigest`, task
records, or persistence. This covers generation, regeneration, expression
review/rejection, and exception paths.

## Proposed cases

| case | input | expected |
| --- | --- | --- |
| generation | normal facts for a point | text displayed; stateDigest unchanged |
| regeneration | same point, second call | text replaced; stateDigest unchanged |
| review reject | text that fails the expression guard | text not shown or replaced; stateDigest unchanged |
| adversarial text | fabricated names/numbers, empty, over-long | displayed or rejected per policy; stateDigest unchanged |
| exception | model/engine throws mid-stream | error surfaced; stateDigest unchanged; no partial write |
| recovery | after the above, continue next turn | next settlement starts from the same state |

Assertions: capture `stateDigest` and the full state JSON before/after each
case; require byte equality; require no IndexedDB progress write beyond the
existing checkpoint (compare keys/updatedAt).

## How to run

- Best: a headless TS test that imports the narration path and injects the
  adversarial texts directly (no model call needed for the display/review
  cases); the exception case uses a stub that throws.
- If the harness needs the page, use a fixed saved state and the same input
  twice; compare the exported snapshot.

## Status

Spec only. The test belongs to the narration component's own test suite; this
lane does not modify product code. The 2026-11-29 commit `22a3a0b6` retired the
proposal-to-state protocol, but the full permission-isolation acceptance is not
yet evidenced.
