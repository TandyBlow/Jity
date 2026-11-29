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

## Executed module-level check

A temporary vitest file (not committed to the product tree) imported
`projectCommittedNarration`, `renderCommittedNarration`, `checkFactNarration`
and `selectFactNarration`, built a root/point pair from `SHORT_STATE`, and sent
five adversarial texts (empty, fabricated facts, 500x name, fake delta JSON,
prompt injection). After every call the committed reads and the packet were
byte-identical (`JSON.stringify` equality). A second test injects throwing
Proxies into projection (`state`) and render (`facts`) and asserts both
committed reads stay byte-identical after the exception.

Run 2026-11-29: **2 tests passed** (`purity-run-2026-11-29.txt`), offline
(vitest, no network/model). Test source: `narration-purity.test.ts`.

This evidences the display/selection path cannot mutate committed records,
including an exception inside projection/render. It still does not cover the
page/IndexedDB write path or a real streaming-model exception; those need the
product test suite.

Status: module-level + exception evidence recorded; page/IndexedDB acceptance
still open.
