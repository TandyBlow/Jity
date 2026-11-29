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

## Device offline page load (2026-11-29)

Edge 158 headless on this Windows 11 machine, Next dev on `127.0.0.1:3010`,
Playwright routed every non-3010 request to `abort` (so the save server at
`127.0.0.1:8000` was blocked). Result: HTTP 200, DOMContentLoaded 8.9 s, load
10.3 s, 0 page errors; the page shell rendered ("正在加载本地模型…上限 600s",
"重新开始", task panel, IndexedDB note). Raw record:
`device-offline-load-2026-11-29.json`.

Not tested: model inference ( `frontend/public/models/` is empty), a real
streaming exception, IndexedDB writes/restores, and the two-device path. The
dev server was stopped by its port PID after the run.

## Session-level failure and recovery (2026-11-29)

Ran the existing `failure-recovery.test.ts` (narration model throws four times
after a committed point; session must recover and continue) and
`session-recovery.test.ts`: **21 tests passed** in 2.86 s, offline. Record:
`failure-and-session-recovery-2026-11-29.txt`.

This covers a throwing narration engine at the session layer and the recovery
sequence, but still uses a stub model and the memory/in-session store, not the
real wllama stream or browser IndexedDB.

## Progress sync and reconnect (2026-11-29)

Ran `progress-sync` + `reconnect-chain` + `product-wiring` tests offline:
**40 passed / 4 skipped** in 0.53 s (`progress-sync-2026-11-29.txt`). This covers
lineage, branch/reconnect and sync queue behavior at the module level; the
product-wiring suite was skipped and no two real browser pages were driven.

## IndexedDB backend (2026-11-29)

Ran `IndexedDbProgressBackend` against `fake-indexeddb` (dev-only, not saved to
package files): write → read → list → delete; a transaction that puts then
throws leaves no record; lease put/get round-trips. **1 test passed** in 1.46 s
(`indexeddb-backend-2026-11-29.txt`, source `indexeddb-backend.test.ts`).

This tests the real backend code and transaction semantics, not the browser's
IndexedDB or the page's restore path. Running it again needs
`npm install --no-save fake-indexeddb` in `frontend/`.

## Real model turn + browser IndexedDB restore (2026-11-29)

Edge 158 headless, Next dev 127.0.0.1:3011, every non-3011 request aborted
(save server at 8000 blocked). The page loaded the default Qwen3-1.7B narration
LoRA (the `?model=semantic` query did not switch it), reached "本地世界已就绪"
in ~15 s, then one submitted action completed in **143.1 s**, first prose at
12.7 s, 4 committed points, 4 history entries, `已行动：1 次`.

IndexedDB `jity-local-progress`: revision **102**, digest
`978448d6…c2480f`, 524 KB snapshot. After `page.reload()`, the page showed
"已恢复本地存档，继续上次的进度。" with the same 4 history points and the same
revision/digest. 0 page errors. Raw record:
`device-model-turn-restore-2026-11-29.json`.

This covers a real wllama stream, a committed turn, browser IndexedDB write and
reload restore with the save server blocked. Not covered: two real browsers /
device fork, non-headless phone, and a forced exception during the real stream.

## Two-browser partial (2026-11-29)

Context A completed a real turn; its IndexedDB record was copied into a second
browser context B, which reloaded offline and showed "已恢复本地存档" with the
same 4 history points (revision 99). After an attempted divergent turn, B's
record was revision 110 / digest `c6642b74…` while A stayed revision 102 /
digest `978448d6…`. However both submit loops hit the 240 s harness timeout,
so this is evidence of offline snapshot copy + restore and storage divergence,
not a clean completed-turn fork. Raw record:
`device-two-browser-2026-11-29.json`.

## Semantic 0.6B path (2026-11-29)

`?narrationModel=semantic` was confirmed: only
`/models/Qwen3-0.6B-Q4_K_M.gguf` was requested, ready in 28.2 s. One real turn:
**220.9 s**, first prose 13.3 s, 850–931 characters, 4 committed points,
IndexedDB revision 102 / digest `978448d6…` restored after reload, 0 page
errors. The accepted prose copies the fact list almost verbatim, repeats whole
paragraphs, and leaks "他没有成功" into the body; it is not usable narration.

Raw record: `device-semantic-turn-2026-11-29.json`. `narrationModel` is the
correct query parameter; `model=semantic` is ignored.

## Mid-stream abort (2026-11-29)

Persistent Edge profile, semantic 0.6B page, one turn submitted; the tab was
closed at **14.2 s**, right after the first prose appeared. Reopening the same
profile offline restored the save with **1 committed point**, revision 18 /
digest `61ef6176…`, and showed "这一句没有结算成功；已结算的部分仍然保留，
可以重试" while the point's prose was still marked "正文生成中". 0 page errors.
Record: `device-abort-2026-11-29.json`.

This covers a client-side mid-stream abort; the engine-throw path is covered by
the 21 session/failure tests. It does not cover a server/worker crash.

Status: module-level + exception + offline page-shell + session recovery +
sync/lineage + IndexedDB backend + real 1.7B turn/restore + semantic 0.6B
turn/restore + mid-stream abort recovery + partial two-browser
restore/divergence recorded; a clean two-browser completed-turn fork still open.
The clean-fork attempt was stopped by the system memory guard (dev server
killed, 2026-11-29); it was not restarted on our own.
