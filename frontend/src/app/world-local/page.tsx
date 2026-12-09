'use client';

/** Browser-only playable loop. No HTTP game API: the page loads the static
 * world, creates the local transport/controller, runs the two GGUF engines
 * (semantic Qwen3-0.6B + narration Qwen3-1.7B) and stores the committed
 * snapshot in IndexedDB. The server, if present, is never called. */
import { useCallback, useEffect, useRef, useState } from 'react';
import { WllamaInferenceEngine } from '@/lib/world-engine/runtime/wllama-engine';
import { WebLlmInferenceEngine } from '@/lib/world-engine/runtime/webllm-engine';
import type { InferenceEngine } from '@/lib/world-engine/runtime/engine';
import { LocalGameModel } from '@/lib/world-engine/local/game-model';
import { createMicroTargets } from '@/lib/world-engine/local/micro/targets';
import { createItemPairModel } from '@/lib/world-engine/local/micro/item-pair';
import { createMicroResults } from '@/lib/world-engine/local/micro/results';
import { createMicroExistence } from '@/lib/world-engine/local/micro/existence';
import { createMicroExtraction } from '@/lib/world-engine/local/micro/extraction';
import { warmMicroSession } from '@/lib/world-engine/local/micro/runtime';
import { getMicroTokenizer } from '@/lib/world-engine/local/micro/shared';
import { createMicroUpdates } from '@/lib/world-engine/local/micro/updates';
import { createMicroBehavior } from '@/lib/world-engine/local/micro/behavior';
import { createBehaviorJudge, judgeContext } from '@/lib/world-engine/local/micro/judges';
import { createMicroContinuation } from '@/lib/world-engine/local/micro/continuation';
import { createMicroReaction } from '@/lib/world-engine/local/micro/reaction';
import { createMicroTaskVerifier } from '@/lib/world-engine/local/micro/task-progress';
import { createMicroTaskProposer, type TaskLedgerSnapshot } from '@/lib/world-engine/local/micro/task-proposer';
import { createMicroGoalTasks, type GoalTaskLedgerSnapshot } from '@/lib/world-engine/local/micro/goal-verifier';
import { createProgramSubtasks } from '@/lib/world-engine/local/micro/subtasks';
import { loadDecisionModel, runtimeDecisionText } from '@/lib/world-engine/local/micro/decision-model';
import { createSanityUpdate } from '@/lib/world-engine/local/micro/sanity-update';
import { loadNpcRanker } from '@/lib/world-engine/local/micro/npc-ranker';
import { createSubtaskJudge, createJudgedSubtasks } from '@/lib/world-engine/local/micro/subtask-judge';
import { LocalGameSession, type LocalGameSnapshot } from '@/lib/world-engine/local/session';
import { openLocalProgressStore, migrateLegacySnapshot, type LocalProgressStore } from '@/lib/world-engine/local/persistence';
import { SessionLeaseHeldError } from '@/lib/world-engine/local/persistence/types';
import type { GenerationEvidence, ModelLoadEvidence } from '@/lib/world-engine/local/runtime-diagnostics/types';
import { createProductSync, type ProductSync } from '@/lib/world-engine/local/progress-sync/product';
import type { ProgressConflictError } from '@/lib/world-engine/local/progress-sync/types';
import { MISSING_NARRATION_NOTE, restoredEntries, type RestoredTurn } from '@/lib/world-engine/local/history';
import { HistoryPanel, NarrationView, ProgressStatus, historyEntriesFromPoints, type HistoryEntry, type NarrationState, type SaveStatus, type SyncState } from '@/components/world-local';
import { locationName, roomOf, visibleCharacters } from '@/lib/world-engine/local/prompt';
import { loadStaticWorld, StaticWorldError } from '@/lib/world-engine/local/world-loader';
import { stateDigest } from '@/lib/world-engine/local/state';
import { STATIC_WORLD_ASSET, STATIC_WORLD_REGISTRATION } from '@/lib/world-engine/local/static-world-registration';
import { MISTPORT_WORLD_ASSET, MISTPORT_WORLD_REGISTRATION } from '@/lib/world-engine/local/static-world-registration-mistport';
import type { WorldState } from '@/lib/world-engine/types';
import styles from './page.module.css';
import PhoneEvidencePanel from './phone-evidence';

const SAVE_KEY = 'jity.world.local.snapshot.v1';
const SEMANTIC_MODEL = '/models/Qwen3-0.6B-Q4_K_M.gguf';
// Sizes and hashes of the exact files this product serves (measured here). A
// truncated fetch is rejected before wllama parses it; the full SHA-256 check
// belongs to 09's host runner.
const SEMANTIC_MODEL_BYTES = 396_705_472;
/** D-022 runtime prototype: WebLLM prebuilt MLC artifacts (allowlist). */
const WEBLLM_MODELS = ['Qwen3-0.6B-q4f16_1-MLC', 'Qwen3-1.7B-q4f16_1-MLC', 'Qwen3-4B-q4f16_1-MLC', 'Qwen3-8B-q4f16_1-MLC', 'Qwen2.5-3B-Instruct-q4f16_1-MLC'] as const;
const WEBLLM_MODEL = WEBLLM_MODELS[2];

/** Narration model variants the internal arm switch may select. The default is
 * the shipped LoRA checkpoint; `qwen3-1.7b` is lane 02's prose-facts arm model.
 * A variant is only a file the product serves, never a silent weight swap. */
const NARRATION_MODELS = {
  'qwen25-1.5b-narr': {
    url: '/models/qwen25-1.5b-narr-Q4_K_M.gguf', bytes: 986_048_096, contextSize: 3072,
    sha256: '6ed2268db2e1277933094c8b3af3348c18d6c0689244679a393c2008a1af5a0b',
  },
  'qwen3-1.7b': {
    url: '/models/Qwen3-1.7B-Q4_K_M.gguf', bytes: 1_107_409_472, contextSize: 4096,
    sha256: 'b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897',
  },
  // D-028 product default (user decision 2026-11-24): the v13 hand-written
  // LoRA. The base entry below stays available as an evaluation arm.
  'qwen3-1.7b-narr-lora': {
    // Narration prompts measured <=427 tokens plus <=480 output; 2048 covers
    // them with margin and halves the f16 KV cache.
    url: '/models/qwen3-1.7b-narr-lora-Q4_K_M.gguf', bytes: 1_107_408_768, contextSize: 2048,
    sha256: '82e513db5f76c8008fd90c3a67ffa4fe7f88de0d01b8969b78aaae704acf525a',
  },
  // Research arm: Qwen3-1.7B LoRA trained on 705 verified fact->prose rows
  // (v3 data, 2026-11-29). Blind panel: fact 3.25, permission 4.04 vs 0.6B 2.33/3.00.
  'qwen3-1.7b-narr-v3': {
    url: '/models/qwen3-1.7b-narr-v3-Q4_K_M.gguf', bytes: 1_107_408_832, contextSize: 2048,
    sha256: '4fe07e5839bec84c6430367d69c3518e969fafd32e0fb4353eb1f84e39173bcc',
  },
  // Evaluation arm: a 1.5B checkpoint trained on the page narration format
  // (page-v3, local build 2026-11-10). Not a product default.
  'qwen15b-page-v3': {
    url: '/models/qwen15b-page-v3-Q4_K_M.gguf', bytes: 986_048_064, contextSize: 3072,
    sha256: 'a03bcfeaa4837d6754257a5f6e71cd24ac3ebce4bb26ee92fc2280d096c5632f',
  },
  // Evaluation arm (D-007): the semantic 0.6B also writes the narration, in
  // the same engine instance. One set of weights instead of two; quality must
  // be measured against the 1.7B before it can become a default.
  'semantic': {
    url: '/models/Qwen3-0.6B-Q4_K_M.gguf', bytes: 396_705_472, contextSize: 12_288,
    sha256: 'ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a',
  },
} as const;
// Semantic context default: E42 measured at most 6,797 tokens across 64k calls;
// 20-input, 8-scenario and offline gates all pass at 8192 (D-142).
const DEFAULT_SEMANTIC_CTX = 8_192;
type NarrationModelKey = keyof typeof NARRATION_MODELS;
// 2026-11-30 user decision: v3 is the temporary default narration arm; the
// lora arm stays selectable via ?narrationModel=qwen3-1.7b-narr-lora.
const DEFAULT_NARRATION_MODEL: NarrationModelKey = 'qwen3-1.7b-narr-v3';
type Phase = 'loading' | 'ready' | 'thinking' | 'streaming' | 'error';
const isPhoneBrowser = (): boolean => typeof navigator !== 'undefined' && /Mobi|Android|iPhone/i.test(navigator.userAgent);

/** Per-turn evidence record, mirrored on window.__worldTurns so an automated
 * acceptance run reads timings from the product instead of scraping DOM text. */
interface WorldTurnRecord {
  index: number; input: string;
  /** Completion time of the model's non-empty prose. */
  acceptedMs: number | null;
  /** First visible model text (the same prose, still being written). */
  draftMs: number | null;
  /** Legacy fields kept so old saves still render honestly. */
  programMs: number | null;
  mixedMs: number | null;
  segments?: Array<{ id: string; source: string }>;
  /** Committed prose per point in this turn (player point first). Appending by
   * point keeps a later automatic round from replacing the player's text. */
  points?: Array<{ pointId: string; text: string; source?: 'model' | 'program' | 'mixed' | 'draft' }>;
  /** Per-point narration provenance in this turn (player point first). */
  narrations?: Array<{ pointId: string; source: 'model' | 'program' | 'mixed' | 'draft'; atMs: number }>;
  /** Per-point prompt/text pairs; evidence only. */
  pointPrompts?: Array<{ pointId: string; prompt: string; text: string }>;
  /** Semantic-call prompts for this turn; evidence only. */
  semanticPrompts?: Array<{ at: number; prompt: string }>;
  /** Micro-model calls made during this turn, with encoder runs and head
   * outputs separated so a turn's micro cost is countable per player input. */
  microStats?: Array<Record<string, unknown>>;
  /** Raw answer, validated value and issue codes per semantic call. */
  semanticCalls?: Array<{
    task: string; key: string; ms: number; fallback: boolean; raw: string | null;
    value: unknown; issues: string[]; error: string | null; promptChars: number | null;
    source: string | null;
    /** Model attempts behind this task (1 = no retry). */
    attempts?: number | null;
    /** Updates stages touched by this call, their ms and the affected scope. */
    stages?: string[] | null;
    stageMs?: Record<string, number> | null;
    scope?: unknown;
    /** One model attempt inside a task, not an accepted task result. */
    attempt?: boolean;
  }>;
  /** Scheduling clocks, relative to submit. pointCommittedAtMs is recorded when
   * the driver starts narrating that committed point (no transport timestamp
   * exists); narrationStartedAtMs is the first narration progress callback. */
  clocks?: {
    inputAtMs: number; inputAt: string;
    pointCommittedAtMs: number | null;
    narrationStartedAtMs: number | null;
    firstReadableAtMs: number | null;
    firstReadableSource: 'model' | 'program' | 'mixed' | 'draft' | null;
    /** First narration that may count as accepted prose; a draft/program never
     * fills it, so draft display time is reported separately. */
    firstAcceptedAtMs: number | null;
  };
  cancelled: boolean; source: 'model' | 'program' | 'mixed' | 'draft' | null;
  /** Settlement ledger for this turn (results/updates/continuation calls,
   * six-stage coverage/stageMs, policy stops). Attached when the submission
   * closes, so one turn record carries both narration and settlement evidence. */
  submission?: unknown;
  /** Action-family calls for this turn (action/targets/reaction), kept out of
   * the settlement ledger so its coverage/stage counts stay one defined thing. */
  actions?: Array<{ task: string; key: string; ms: number; fallback: boolean; error: string | null;
    /** program = the program answered without a model call (frozen player
     * action, scope skip); model = the model answered; fallback = generation
     * failed. */
    source?: string | null;
    /** Guard codes, so a model-chosen skip (`model_skip`) stays distinct from a
     * program scope skip (`actor_out_of_scene`). */
    issues?: string[];
    recordKind?: 'attempt' | 'result';
    raw?: string | null;
    value?: unknown;
    calls?: Array<{ task: string; key: string; attempt: number; raw: string; elapsedMs: number; decoded: boolean; error?: string; promptChars: number; prompt?: string }>;
    issueDetails?: Array<{ code: string; message: string; detail: string | null }> }>;
  /** Narration attempt evidence for the last point of this turn: the draft the
   * model saw, every raw attempt, why it was rejected and the echo ratio. 02
   * needs the raw text to fix wrong_person/low_support, and the turn record must
   * carry it without reading worker internals. Capped; no prompt. */
  /** Per-point narration clocks, keyed by pointId. Evidence only: with the
   * per-point queue, a later point may settle while an earlier point's text is
   * still being written, so the overlap has to be visible per point. */
  pointNarration?: Record<string, { startedAtMs: number; firstTextAtMs: number | null; completedAtMs: number | null }>;
  narration?: {
    pointId: string; rawAttempts: string[];
    raw: string; text: string; prompt: string;
  } | null;
  modelId: string | null;
  /** Requested narration variant and prompt shape, copied from window.__worldArm
   * at submit so one evidence file cannot mix two arms unknowingly. */
  narrationModel: string | null;
  promptShape: string | null;
  /** The adapter the page obtained before loading (probeGpu), so a CPU fallback
   * behind a 99999-layer request is visible in the run record. */
  gpu?: Record<string, unknown> | null;
  engines: Array<{
    label: string; loadCount: number; workersCreated: number; workersExited: number; generations: number;
    contextSize?: number; backend?: string; gpuLayers?: number;
    /** Adapter the page actually obtained before loading (probeGpu). */
    lastLoadMs?: number | null; lastLoadFetchMs?: number | null;
    lastLoadCompileMs?: number | null; lastLoadFromCache?: boolean | null;
    /** Full runtime record of the last generation (engine.runtime().lastGeneration):
     * outcome, first token/readable, stream chunks/gap, prompt+completion tokens,
     * wllama prefill/decode timings, hard stop. No raw text. */
    lastGeneration?: {
      outcome: 'completed' | 'incomplete' | 'aborted' | 'timeout' | 'error'; finishReason: string | null; wallMs: number;
      firstChunkMs: number | null; firstTokenMs: number | null; firstReadableMs: number | null;
      maxStreamGapMs: number; streamChunks: number;
      promptTokens: number | null; cachedPromptTokens: number | null;
      timings?: { prompt_ms: number; predicted_ms: number; cache_n: number; prompt_n: number; predicted_n: number } | null;
      hardStopped: boolean; stoppedMs: number | null; abortCause: 'caller' | 'timeout' | 'dispose' | null;
    } | null;
  }>;
  /** Last generation evidence per engine: prompt tokens vs context size tells a
   * context overflow apart from a model failure. */
  generations?: GenerationNote[];
}

interface TurnEntry {
  key: number; input: string; text: string; note: string | null; ms: number | null;
  /** Committed prose per point in this turn (player point first). */
  points?: Array<{ pointId: string; text: string; source?: 'model' | 'program' | 'mixed' | 'draft'; segments?: Array<{ id: string; kind: string; source: string; text: string }> }>;
  /** Wall time from submit to the first streamed model text. The same prose is
   * completed in place, not replaced. */
  draftMs: number | null;
  /** Wall time from submit to the model text the candidate's own gate accepted.
   * `accepted` is that gate's verdict, not independent quality review: 02's arm
   * run shows accepted scenes with invented current events, so this number is
   * readable-text latency, not a quality claim. Program prose and drafts never
   * fill it. */
  acceptedMs: number | null;
  /** Wall time to a program-composed passage (settled facts only). It is read-
   * able text, but it is a labelled downgrade, so it is reported separately. */
  programMs: number | null;
  mixedMs?: number | null;
  cancelled?: boolean;
  failed?: boolean;
  /** Shown after a reload for a submitted turn that never committed. */
  unfinished?: boolean;
  /** True for a turn rebuilt from the saved snapshot after a reload. */
  restored?: boolean;
}

interface ViewState {
  time: string;
  place: string;
  name: string;
  sanity: number;
  tasks: { goal: string; done: boolean }[];
  visible: string[];
}

function viewOf(state: WorldState): ViewState {
  const me = state.characters[state.protagonistId];
  return {
    time: state.time.dateTime.replace('T', ' ').slice(0, 16),
    place: locationName(state, roomOf(state, state.protagonistId)),
    name: state.initial.characters[state.protagonistId]?.name ?? state.protagonistId,
    sanity: me?.sanity ?? 0,
    tasks: Object.values(me?.tasks ?? {}).sort((a, b) => Number(a.status === 'achieved') - Number(b.status === 'achieved')).slice(0, 5)
      .map((task) => ({ goal: task.goal, done: task.status === 'achieved' })),
    visible: visibleCharacters(state, state.protagonistId).filter((id) => id !== state.protagonistId).map((id) => state.initial.characters[id]?.name ?? id),
  };
}

/** Runtime generation evidence per engine, so 09 can distinguish a context
 * overflow from a model failure without reading worker internals. Bounded. */
/** Full GenerationEvidence passthrough plus which engine produced it: 09 can
 * separate prefill (prompt_ms/prompt_n) from decode (predicted_ms/predicted_n),
 * prove streaming (firstToken/firstReadable/streamChunks) and cancel latency
 * (stoppedMs/hardStopped) without reading worker internals. */
type GenerationNote = {
  engine: string;
  outcome: string | null;
  promptTokens: number | null;
  cachedPromptTokens: number | null;
  contextSize: number;
  maxTokens: number | null;
  cachePrompt: boolean | null;
  wallMs: number;
  finishReason: string | null;
  firstTokenMs: number | null;
  firstReadableMs: number | null;
  firstChunkMs: number | null;
  maxStreamGapMs: number | null;
  streamChunks: number | null;
  stoppedMs: number | null;
  hardStopped: boolean | null;
  abortCause: string | null;
  abortRequestedMs: number | null;
  promptMs: number | null;
  predictedMs: number | null;
  promptN: number | null;
  predictedN: number | null;
  cacheN: number | null;
  at: number;
};
function recordGeneration(note: GenerationNote): void {
  const w = globalThis as unknown as { __worldGenerations?: GenerationNote[] };
  (w.__worldGenerations ??= []).push(note);
  if (w.__worldGenerations.length > 200) w.__worldGenerations.splice(0, w.__worldGenerations.length - 200);
}
function lastGeneration(engine: string): GenerationNote | null {
  const list = (globalThis as unknown as { __worldGenerations?: GenerationNote[] }).__worldGenerations ?? [];
  for (let i = list.length - 1; i >= 0; i -= 1) if (list[i].engine === engine) return list[i];
  return null;
}

async function loadEngine(
  url: string,
  contextSize = 8192,
  expectedBytes?: number,
  label = 'engine',
  /** Hand the constructed engine out before the load starts, so the stop
   * button can reach a cold load that has no `current` engine yet. */
  onEngine?: (engine: WllamaInferenceEngine) => void,
  kv?: 'f16' | 'q8_0' | 'q4_0',
  onPrompt?: (prompt: string) => void,
  nBatch?: number,
): Promise<WllamaInferenceEngine> {
  const modelUrl = new URL(url, window.location.href).href;
  // A cold load is 32-46 s, so it is bounded and cancellable; a stuck compile
  // must not leave the first player turn waiting forever.
  const onEvidence = (evidence: ModelLoadEvidence | GenerationEvidence) => {
    if (evidence.kind !== 'generation') return;
    const record = evidence as unknown as Record<string, unknown>;
    const num = (value: unknown): number | null => (typeof value === 'number' && Number.isFinite(value) ? value : null);
    const bool = (value: unknown): boolean | null => (typeof value === 'boolean' ? value : null);
    const text = (value: unknown): string | null => (typeof value === 'string' ? value : null);
    const timings = (record.timings ?? null) as Record<string, unknown> | null;
    recordGeneration({
      engine: label,
      outcome: text(record.outcome),
      promptTokens: num(record.promptTokens),
      cachedPromptTokens: num(record.cachedPromptTokens),
      contextSize: num(record.contextSize) ?? contextSize,
      maxTokens: num(record.maxTokens),
      cachePrompt: bool(record.cachePrompt),
      wallMs: num(record.wallMs) ?? 0,
      finishReason: text(record.finishReason),
      firstTokenMs: num(record.firstTokenMs),
      firstReadableMs: num(record.firstReadableMs),
      firstChunkMs: num(record.firstChunkMs),
      maxStreamGapMs: num(record.maxStreamGapMs),
      streamChunks: num(record.streamChunks),
      stoppedMs: num(record.stoppedMs),
      hardStopped: bool(record.hardStopped),
      abortCause: text(record.abortCause),
      abortRequestedMs: num(record.abortRequestedMs),
      promptMs: timings ? num(timings.prompt_ms) : null,
      predictedMs: timings ? num(timings.predicted_ms) : null,
      promptN: timings ? num(timings.prompt_n) : null,
      predictedN: timings ? num(timings.predicted_n) : null,
      cacheN: timings ? num(timings.cache_n) : null,
      at: Date.now(),
    });
  };
  const cache = kv ? { cacheTypeK: kv, cacheTypeV: kv } : {};
  // 手机默认 CPU（Mali WebGPU 输出不可靠）；?cpu=0/1 可覆盖
  const cpuParam = typeof window !== 'undefined' ? new URLSearchParams(window.location.search).get('cpu') : null;
  const forceCpu = cpuParam === '1' || (cpuParam !== '0' && isPhoneBrowser());
  // Do not retain the fetched GGUF Blob: two resident engines otherwise hold
  // ~1.4 GiB of Blob quota. A hard-stop reload refetches instead (rare).
  const engine = new WllamaInferenceEngine({ modelUrl, contextSize, ...cache, nGpuLayers: forceCpu ? 0 : 99999, abortGraceMs: 2500, loadTimeoutMs: 600_000, retainModelBlob: false, onEvidence, ...(expectedBytes ? { expectedBytes } : {}), ...(onPrompt ? { onPrompt } : {}), ...(nBatch ? { nBatch } : {}) });
  onEngine?.(engine);
  try { await engine.ensureLoaded(); return engine; } catch (gpuError) {
    if (forceCpu) throw gpuError;
    // A user cancel or dispose is not a GPU failure: retrying on CPU would
    // start a second load after the player already stopped.
    if (gpuError instanceof DOMException && gpuError.name === 'AbortError') throw gpuError;
    if ((gpuError as { name?: string } | null)?.name === 'AbortError') throw gpuError;
    console.warn('[world-local] WebGPU load failed, retrying CPU', gpuError);
    await engine.dispose().catch(() => undefined);
    const cpu = new WllamaInferenceEngine({ modelUrl, contextSize, ...cache, nGpuLayers: 0, abortGraceMs: 2500, loadTimeoutMs: 600_000, retainModelBlob: false, onEvidence, ...(expectedBytes ? { expectedBytes } : {}), ...(onPrompt ? { onPrompt } : {}), ...(nBatch ? { nBatch } : {}) });
    onEngine?.(cpu);
    await cpu.ensureLoaded();
    return cpu;
  }
}

/** D-022 prototype port around WebLLM. Same engine shape the page already
 * consumes; no wllama worker, no blob fetch. */
function resilientWebLlm(modelId: string, label: string, modelBase?: string, cacheBackend?: 'cache' | 'indexeddb' | 'opfs'): ProductEnginePort {
  const engine = new WebLlmInferenceEngine(modelId, modelBase, cacheBackend);
  let closed = false;
  return {
    get info() { return engine.info; },
    load: async () => { if (!closed) await engine.load(); },
    complete: (prompt, options) => engine.complete(prompt, options),
    dispose: async () => { closed = true; await engine.dispose(); },
    cancelActive: () => engine.cancelActive(),
    runtime: () => ({
      needsReload: false, workersCreated: 0, workersExited: 0, generations: 0,
      loadCount: engine.info.modelId ? 1 : 0, modelId: engine.info.modelId, backend: 'webllm', gpuLayers: undefined,
      lastLoadMs: null, lastLoadFetchMs: null, lastLoadCompileMs: null, lastLoadFromCache: null, lastGeneration: null,
    }),
  };
}

function engineCounters(label: string, engine: ProductEnginePort | null): WorldTurnRecord['engines'][number] | null {
  const runtime = engine?.runtime?.();
  if (!runtime) return null;
  return {
    label, loadCount: runtime.loadCount, workersCreated: runtime.workersCreated, workersExited: runtime.workersExited,
    generations: runtime.generations, contextSize: runtime.contextSize,
    // Which runtime actually ran: `backend` is the engine's own label and
    // `gpuLayers` the layer count handed to wllama. A CPU fallback or an
    // ignored n_gpu_layers otherwise looks identical to a slow GPU in the
    // timings, and the 2026-11-11 turns ran at 7 decode tokens/s.
    backend: runtime.backend, gpuLayers: runtime.gpuLayers,
    lastLoadMs: runtime.lastLoadMs ?? null, lastLoadFetchMs: runtime.lastLoadFetchMs ?? null,
    lastLoadCompileMs: runtime.lastLoadCompileMs ?? null, lastLoadFromCache: runtime.lastLoadFromCache ?? null,
    // Full engine record for the last generation: prefill (timings.prompt_ms/
    // prompt_n) vs decode (predicted_ms/predicted_n), streaming proof and cancel
    // latency. No raw text; the turn record keeps accepted prose separately.
    lastGeneration: runtime.lastGeneration ?? null,
  };
}

/** A model port that survives a hard-stopped generation. wllama terminates the
 * worker when an abort does not settle in time, which unloads the model; the
 * game must reload it instead of failing every later turn of the session. */
interface ProductEnginePort extends InferenceEngine {
  /** Forwarded to the real runtime so the stop button can cancel a cold load. */
  cancelActive(): number;
  /** Free the worker while keeping the port reusable (idle hidden tab). */
  release?(): Promise<void>;
  runtime(): {
    needsReload: boolean; workersCreated: number; workersExited: number; generations: number; loadCount: number;
    contextSize?: number; modelId?: string | null; backend?: string; gpuLayers?: number;
    lastLoadMs?: number | null; lastLoadFetchMs?: number | null;
    lastLoadCompileMs?: number | null; lastLoadFromCache?: boolean | null;
    lastGeneration?: WorldTurnRecord['engines'][number]['lastGeneration'];
  } | null;
}

/** Which device the browser will actually give this page. `n_gpu_layers:
 * 99999` is a request, not proof: llama.cpp falls back to CPU silently when the
 * worker gets no adapter, and the only symptom is a decode rate near 7 tokens
 * per second (2026-11-11 turns) that looks exactly like a slow GPU. Probe the
 * adapter before loading and keep the answer in the turn record. */
async function probeGpu(): Promise<Record<string, unknown>> {
  const nav = navigator as unknown as { gpu?: { requestAdapter?: (options?: unknown) => Promise<unknown> } };
  const out: Record<string, unknown> = {
    hasGpu: Boolean(nav.gpu),
    jspi: Boolean((WebAssembly as unknown as { Suspending?: unknown }).Suspending),
  };
  if (!nav.gpu?.requestAdapter) return out;
  try {
    const adapter = await nav.gpu.requestAdapter({ powerPreference: 'high-performance' }) as {
      info?: { vendor?: string; architecture?: string; device?: string; description?: string };
      requestDevice?: () => Promise<unknown>;
      features?: Iterable<string>;
    } | null;
    if (!adapter) { out.adapter = null; return out; }
    out.adapter = adapter.info ? {
      vendor: adapter.info.vendor ?? null, architecture: adapter.info.architecture ?? null,
      device: adapter.info.device ?? null, description: adapter.info.description ?? null,
    } : null;
    out.device = Boolean(adapter.requestDevice);
    out.features = adapter.features ? [...adapter.features].slice(0, 8) : null;
  } catch (error) {
    out.adapterError = error instanceof Error ? error.message : String(error);
  }
  return out;
}

function resilientEngine(url: string, contextSize: number, label: string, expectedBytes?: number, kv?: 'f16' | 'q8_0' | 'q4_0', onPrompt?: (prompt: string) => void, nBatch?: number): ProductEnginePort {
  let current: WllamaInferenceEngine | null = null;
  /** The engine a cold load is currently using. It is not `current` until the
   * load succeeds, but the stop button must still be able to cancel it. */
  let loadingEngine: WllamaInferenceEngine | null = null;
  /** Set by dispose(). A load that was already in flight may still land (for
   * example the CPU fallback after a real GPU failure); a closed port must
   * dispose that engine instead of adopting a worker nobody owns. */
  let closed = false;
  let loading: Promise<WllamaInferenceEngine> | null = null;
  const ensure = async (): Promise<WllamaInferenceEngine> => {
    if (current) return current;
    if (!loading) {
      loading = loadEngine(url, contextSize, expectedBytes, label, (engine) => {
        if (closed) { void engine.dispose().catch(() => undefined); return; }
        loadingEngine = engine;
      }, kv, onPrompt, nBatch).then((engine) => {
        if (closed) { void engine.dispose().catch(() => undefined); throw new DOMException('engine closed', 'AbortError'); }
        current = engine;
        loadingEngine = null;
        loading = null;
        return engine;
      }, (error) => {
        loading = null;
        loadingEngine = null;
        throw error;
      });
    }
    return loading;
  };
  const drop = async (engine: WllamaInferenceEngine) => {
    if (current === engine) current = null;
    try { await engine.dispose(); } catch { /* the worker may already be gone */ }
  };
  return {
    get info() { return { backend: current?.info.backend ?? 'wllama', modelId: current?.info.modelId ?? null }; },
    load: async () => {
      const engine = await ensure();
      if (engine.runtime.needsReload) await engine.ensureLoaded();
    },
    release: async () => { if (current) await current.release(); },
    dispose: async () => {
      closed = true;
      const inFlight = loadingEngine;
      loadingEngine = null;
      if (current) await drop(current);
      if (inFlight && inFlight !== current) { try { await inFlight.dispose(); } catch { /* already gone */ } }
    },
    // The stop button reaches the real runtime through this port, so a cold
    // load can be cancelled before the first turn ever starts.
    cancelActive: () => (current ?? loadingEngine)?.cancelActive() ?? 0,
    runtime: () => (current ?? loadingEngine)?.runtime ?? null,
    complete: async (prompt, options) => {
      for (let attempt = 0; attempt < 2; attempt += 1) {
        const engine = await ensure();
        // After a hard stop the worker is gone but the same weights can be
        // reloaded. Reload instead of constructing a second runtime or
        // switching models.
        if (engine.runtime.needsReload) {
          console.warn(`[world-local] ${label} worker exited; reloading the same weights`);
          await engine.ensureLoaded();
        }
        try {
          return await engine.complete(prompt, options);
        } catch (error) {
          const message = error instanceof Error ? error.message : String(error);
          if (attempt === 0 && /not loaded/i.test(message)) {
            console.warn(`[world-local] ${label} engine was unloaded; reloading once`, message);
            await drop(engine);
            continue;
          }
          throw error;
        }
      }
      throw new Error(`${label} engine could not be reloaded`);
    },
  };
}

/** localStorage key for an explicit lease takeover. After the player chooses
 * "continue in this tab", the reload must open with the same holder id that
 * took the lease, otherwise the fresh page would be blocked again. */
const LEASE_TAKEOVER_KEY = 'jity.world.local.lease.takeover';

/** The diagnosis fields of a commit request: which unit gave which position or
 * appearance to which entity. It never feeds a decision. */
function summarizeCommit(request: unknown): unknown {
  const data = request as { pointId?: string; settlementGroups?: { groupId?: string | null; actorIds?: string[]; positions?: Record<string, unknown>; appearances?: Record<string, unknown>; tasksAchieved?: Record<string, unknown> }[] };
  return (data.settlementGroups ?? []).map((group) => ({
    groupId: group.groupId ?? null,
    actorIds: group.actorIds ?? [],
    positions: group.positions ?? {},
    appearances: Object.fromEntries(Object.entries(group.appearances ?? {}).map(([id, changes]) => [id, (changes as unknown[]).length])),
    tasksAchieved: group.tasksAchieved ?? {},
  }));
}

/** Open the saved session, waiting briefly when a just-unloaded page has not
 * released its lease yet. A held lease is never treated as a corrupt save. */
async function openWithLease(
  store: LocalProgressStore,
  world: { worldId: string; template: Parameters<typeof LocalGameSession.create>[0] },
  model: LocalGameModel,
  alive: () => boolean,
  narrationSourceOf: () => Record<string, { source: 'model' | 'mixed' | 'program' | 'draft'; note?: string }> | undefined,
  onCommit: (event: { phase: 'attempt' | 'committed'; request: unknown; response?: unknown; error?: unknown }) => void,
  taskLedgerOf?: () => TaskLedgerSnapshot | undefined,
  onRestoreTaskLedger?: (ledger: TaskLedgerSnapshot | null) => void,
  goalTaskLedgerOf?: () => GoalTaskLedgerSnapshot | undefined,
  onRestoreGoalTaskLedger?: (ledger: GoalTaskLedgerSnapshot | null) => void,
  forceHandback = false,
  attempts = 20,
  roll?: () => number,
  // The writer lease lives 30 s and a page that is being reloaded may not have
  // released it yet (its flush can still be running). Wait past that TTL before
  // telling the player another tab owns the save.
  delayMs = 2000,
): Promise<LocalGameSession> {
  const takeoverId = (() => {
    try { return sessionStorage.getItem(LEASE_TAKEOVER_KEY); } catch { return null; }
  })();
  let lastError: unknown = null;
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    if (!alive()) throw new Error('page_unmounted');
    try {
      const opened = await LocalGameSession.open(
        store, { worldId: world.worldId, initial: world.template }, model,
        { ...(takeoverId ? { sessionId: takeoverId } : {}), narrationSourceOf, narrationInputsOf: () => model.narrationInputs(), onCommit, ...(taskLedgerOf ? { taskLedgerOf } : {}), ...(onRestoreTaskLedger ? { onRestoreTaskLedger } : {}), ...(goalTaskLedgerOf ? { goalTaskLedgerOf } : {}), ...(onRestoreGoalTaskLedger ? { onRestoreGoalTaskLedger } : {}), ...(forceHandback ? { forceHandback } : {}), ...(roll ? { roll } : {}), ...(eventsArmEnabled() ? { events: true } : {}) },
      );
      if (opened.created) await opened.session.start();
      // A restored save does not carry the in-memory narration snapshots; seed
      // them so a regenerated point keeps its action and settlement text.
      model.seedNarrationInputs(opened.session.snapshot.narrationInputs ?? {});
      if (takeoverId) { try { sessionStorage.removeItem(LEASE_TAKEOVER_KEY); } catch { /* ignore */ } }
      return opened.session;
    } catch (error) {
      lastError = error;
      if (!(error instanceof SessionLeaseHeldError)) throw error;
      (window as unknown as { __worldLease?: unknown }).__worldLease = {
        blocked: true, holderId: error.holderId, expiresAtEpochMilli: error.expiresAtEpochMilli,
        attempt: attempt + 1, retriedMs: (attempt + 1) * delayMs, at: Date.now(),
      };
      await new Promise<void>((resolve) => { setTimeout(resolve, delayMs); });
    }
  }
  throw lastError;
}

/** D-149: confirmed settlement events are the default after the 10-turn A/B;
 * ?events=0 keeps the text-marker control arm. */
const eventsArmEnabled = (): boolean =>
  typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('events') !== '0';

/** ?seed=N replaces the dice source so an A/B pair sees the same rolls. */
function seededD20(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return (((t ^ (t >>> 14)) >>> 0) % 20) + 1;
  };
}

export default function WorldLocalPage() {
  // Frozen at mount: the start flow may clean the URL before the model effect.
  // The micro hybrid workflow is the product default (user decision
  // 2026-11-27, D-121); `?micro=0` opts out for the LLM lane.
  const [microParam] = useState(() => typeof window === 'undefined'
    || new URLSearchParams(window.location.search).get('micro') !== '0');
  // S55 arms: `?itemEffect=pair` uses the MiniRBT pair head; `?itemEffect=1`
  // keeps the semantic-engine port. Measured 2026-11-30: the 0.6B echoes the
  // current container, so it stays off the default path until it passes.
  const [itemEffectMode] = useState<'off' | 'llm' | 'pair'>(() => {
    if (typeof window === 'undefined') return 'off';
    const value = new URLSearchParams(window.location.search).get('itemEffect');
    return value === 'pair' ? 'pair' : value === '1' || value === 'llm' ? 'llm' : 'off';
  });
  // A/B arms: off keeps the earlier micro workflow; rule executes the label
  // rules directly (no encoder); heads is the micro model.
  const [microContinuationMode] = useState<'off' | 'rule' | 'heads'>(() => {
    if (typeof window === 'undefined') return 'heads';
    const value = new URLSearchParams(window.location.search).get('microContinuation');
    return value === '0' ? 'off' : value === 'rule' ? 'rule' : 'heads';
  });
  // The task verifier pilot is not enabled by `micro=1`: its held-out
  // satisfaction accuracy is still too low to replace the LLM verifier.
  const [taskVerifierMicro] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('taskVerifier') === 'micro');
  const [taskProposerMicro] = useState(() => typeof window === 'undefined'
    || new URLSearchParams(window.location.search).get('taskProposer') !== 'llm');
  // Goal-level tasks stage (E57): candidate pairs + a 10M goal/fact verifier.
  const [taskStageGoal] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('taskStage') === 'goal');
  // Program subtask proposer (S04): structured fact markers, no LLM.
  const [subtasksProgram] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('subtasks') === 'program');
  // Program-only task judge (S08): no model call for fully covered ledgers.
  const [taskJudgeProgram] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('taskJudge') === 'program');
  // Action-family template-only arms (S05): never call the semantic LLM.
  const [actionTemplateOnly] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('action') === 'template');
  // W1 experiment arm: structured NPC action candidates + program ranking.
  const [actionSpace] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('action') === 'space');
  // S30b exploration arm: epsilon chance of a non-top candidate for value data.
  const [exploreEpsilon] = useState(() => {
    if (typeof window === 'undefined') return undefined;
    const raw = new URLSearchParams(window.location.search).get('explore');
    const value = raw ? Number(raw) : Number.NaN;
    return Number.isFinite(value) && value > 0 ? Math.min(0.5, value) : undefined;
  });
  // World title follows the selected static world; the default render matches
  // SSR and the mistport title is applied after mount to avoid hydration drift.
  const [worldTitle, setWorldTitle] = useState('龙族 · 自由一日');
  useEffect(() => {
    if (typeof window !== 'undefined'
      && new URLSearchParams(window.location.search).get('world') === 'mistport-research') {
      setWorldTitle('雾港 · 灯塔灯位');
    }
  }, []);
  // Experimental protagonist autonomy: player input is an intent, not a command.
  const [protagonistAutonomy] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('protagonist') === 'autonomy');
  const [protagonistModel] = useState<'lr' | 'runtime-lr' | null>(() => {
    if (typeof window === 'undefined') return null;
    const value = new URLSearchParams(window.location.search).get('protagonistModel');
    return value === 'lr' || value === 'runtime-lr' ? value : null;
  });
  const [sanityUpdateModel] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('sanityUpdate') === 'minirbt');
  const [behaviorRankModel] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('behaviorRank') === 'lr');
  // S47 capture arm: record BehaviorGenerator inputs; null keeps templates.
  const [behaviorGenRecord] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('behaviorGen') === 'record');
  useEffect(() => {
    if (!behaviorGenRecord || typeof window === 'undefined') return;
    try {
      const saved = window.sessionStorage.getItem('__worldBehaviorInputs');
      const g = globalThis as unknown as { __worldBehaviorInputs?: unknown[] };
      if (saved && !g.__worldBehaviorInputs) g.__worldBehaviorInputs = JSON.parse(saved);
    } catch { /* ignore */ }
  }, [behaviorGenRecord]);
  const [subtaskJudgeModel] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('subtaskJudge') === 'minirbt');
  const [protagonistPersonalityOverride] = useState(() => (typeof window === 'undefined' ? undefined
    : new URLSearchParams(window.location.search).get('protagonistPersonality') ?? undefined));
  const [protagonistSanityOverride] = useState(() => {
    if (typeof window === 'undefined') return undefined;
    const raw = new URLSearchParams(window.location.search).get('protagonistSanity');
    const value = raw ? Number(raw) : Number.NaN;
    return Number.isFinite(value) ? value : undefined;
  });
  const [protagonistConditions] = useState(() => {
    if (typeof window === 'undefined') return undefined;
    const query = new URLSearchParams(window.location.search);
    const conditions: import('@/lib/world-engine/local/micro/protagonist').ProtagonistConditions = {};
    const gear = query.get('protagonistGear');
    if (gear === '1' || gear === '0') conditions.gear = gear === '1';
    const ready = query.get('protagonistReady');
    if (ready === '1' || ready === '0') conditions.ready = ready === '1';
    if (query.get('protagonistInjured') === '1') conditions.injured = true;
    if (query.get('protagonistDanger') === '1') conditions.dangerKnown = true;
    if (query.get('protagonistProve') === '1') conditions.prove = true;
    return Object.keys(conditions).length ? conditions : undefined;
  });
  const [actionHistory] = useState(() => {
    const rows = new Map<string, Array<{ text: string; verb: string; objectId?: string; targetId?: string; locationId?: string; taskId?: string | null; planStage?: string; outcome?: string }>>();
    return {
      get: (actorId: string) => rows.get(actorId) ?? [],
      push: (actorId: string, entry: { text: string; verb: string; objectId?: string; targetId?: string; locationId?: string; taskId?: string | null; planStage?: string; outcome?: string }) => {
        const list = rows.get(actorId) ?? [];
        list.push(entry);
        rows.set(actorId, list.slice(-3));
      },
      recordOutcome: (actorId: string, outcome: string) => {
        const list = rows.get(actorId) ?? [];
        const last = list[list.length - 1];
        if (last) last.outcome = outcome;
        rows.set(actorId, list);
      },
    };
  });
  const [targetsRuleOnly] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('targets') === 'rule');
  // Evaluation arms (D-123): rules = program ports only, no classifier and no
  // semantic LLM; classifier = model ports, no program fast-path and no LLM.
  const [semanticArm] = useState<'rules' | 'classifier' | 'micro-only' | null>(() => {
    if (typeof window === 'undefined') return null;
    const value = new URLSearchParams(window.location.search).get('semanticArm');
    return value === 'rules' || value === 'classifier' || value === 'micro-only' ? value : null;
  });
  const microOnly = semanticArm === 'micro-only';
  // Shadow-only existence heads: scores are recorded, never applied.
  const [existenceShadow] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('existenceShadow') === '1');
  // Actual decision: existence gate + candidate pointer + verbatim support.
  const [semanticDecide] = useState(() => typeof window !== 'undefined'
    && new URLSearchParams(window.location.search).get('semanticDecide') === '1');
  const [rollSeed] = useState(() => {
    if (typeof window === 'undefined') return null;
    const raw = new URLSearchParams(window.location.search).get('seed');
    return raw && /^\d+$/.test(raw) ? Number(raw) : null;
  });
  const [seededRoll] = useState(() => (rollSeed != null ? seededD20(rollSeed) : undefined));
  const [phase, setPhase] = useState<Phase>('loading');
  const [message, setMessage] = useState('正在载入本地世界与模型…');
  const [entries, setEntries] = useState<TurnEntry[]>([]);
  const storyScrollRef = useRef<HTMLDivElement>(null);
  const followStoryRef = useRef(true);
  useEffect(() => {
    const element = storyScrollRef.current;
    if (element && followStoryRef.current) element.scrollTop = element.scrollHeight;
  }, [entries]);
  /** The current turn's evidence record; the same object lives in the window
   * array, so later callbacks update it in place. */
  const turnRecordRef = useRef<WorldTurnRecord | null>(null);
  /** Every commit_point attempt of the current submission, with the exact
   * per-group positions/appearances. Evidence only: a rejected commit is the
   * one a diagnosis needs. */
  const commitEventsRef = useRef<{ phase: 'attempt' | 'committed'; request: unknown; response?: unknown; error?: unknown }[]>([]);
  /** Points in committed order. The narration queue already submits in commit
   * order; sorting by the saved point sequence keeps the display honest even
   * when a point is retried after a later one has already produced text. */
  const inPointOrder = <T extends { pointId: string }>(parts: T[]): T[] => {
    const record = sessionRef.current?.snapshot.transport as unknown as {
      points?: Record<string, { sequence?: number }>;
    } | undefined;
    const sequence = (pointId: string) => record?.points?.[pointId]?.sequence ?? Number.MAX_SAFE_INTEGER;
    return parts
      .map((part, index) => ({ part, index }))
      .sort((left, right) => sequence(left.part.pointId) - sequence(right.part.pointId) || left.index - right.index)
      .map((row) => row.part);
  };

  /** The exact commit request/answer, plus the clock the turn record needs:
   * pointCommittedAtMs is set from the controller's committed event, because
   * the page's transport snapshot carries no commit timestamp and copying the
   * narration start would fake the scheduling gap that clock exists to show. */
  const recordCommitEvent = (event: { phase: 'attempt' | 'committed'; request: unknown; response?: unknown; error?: unknown }) => {
    commitEventsRef.current.push(event);
    if (event.phase !== 'committed') return;
    const record = turnRecordRef.current;
    if (!record?.clocks || record.clocks.pointCommittedAtMs != null) return;
    record.clocks.pointCommittedAtMs = Math.round(performance.now() - submittedAtRef.current);
  };

  /** Internal evaluation arm selected by URL query (never rendered, never a
   * player setting): `?narrationCandidate=trained&narrationMode=scene&narrationShape=prose-facts`.
   * 09 uses it to run the same settled input through different prompt shapes. */
  const narrationArm = useRef(((): { candidate?: string; mode?: 'beats' | 'scene'; shape?: 'serialized' | 'prose-facts'; model?: NarrationModelKey; offscreenPolicy?: 'skip' | 'judge'; temperature?: number; fewShot?: boolean; schedHandback?: boolean; settlementUnknownRule?: boolean; strictKnownEntities?: boolean; projection?: 'compact'; compactSettlement?: boolean; settlementUnknownExample?: boolean; runtime?: 'webllm'; webllmModel?: string; webllmLocal?: boolean; webllmCache?: 'cache' | 'indexeddb' | 'opfs'; semanticCtx?: number; kv?: 'f16' | 'q8_0' | 'q4_0'; nbatch?: number } => {
    if (typeof window === 'undefined') return {};
    const q = new URLSearchParams(window.location.search);
    const candidate = q.get('narrationCandidate');
    const modelParam = q.get('narrationModel');
    const model = modelParam && modelParam in NARRATION_MODELS ? modelParam as NarrationModelKey : undefined;
    const modeParam = q.get('narrationMode');
    const shapeParam = q.get('narrationShape');
    const offscreenParam = q.get('offscreenPolicy');
    const tempParam = Number(q.get('narrationTemperature'));
    const temperature = Number.isFinite(tempParam) && tempParam > 0 && tempParam <= 1.5 ? tempParam : undefined;
    const ctxParam = Number(q.get('semanticCtx'));
    const semanticCtx = Number.isInteger(ctxParam) && ctxParam >= 2048 && ctxParam <= 32768 ? ctxParam : undefined;
    const kvParam = q.get('kv');
    const kv = kvParam === 'f16' || kvParam === 'q4_0' ? kvParam : undefined;
    const nbParam = Number(q.get('nbatch'));
    const nbatch = Number.isInteger(nbParam) && nbParam >= 64 && nbParam <= 2048 ? nbParam : undefined;
    const fewShot = q.get('narrationFewShot') === '1' ? true : undefined;
    const projection = q.get('narrationProjection') === 'compact' ? 'compact' as const : undefined;
    // D-024 product decision (2026-11-30): early handback is the default;
    // ?schedHandback=off keeps the model handback as the comparison control.
    const schedHandback = q.get('schedHandback') === 'off' ? false : true;
    const settlementUnknownRule = q.get('settlementUnknownRule') === '1' ? true : undefined;
    const compactSettlement = q.get('compactSettlement') === '1' ? true : undefined;
    const settlementUnknownExample = q.get('settlementUnknownExample') === '1' ? true : undefined;
    const strictKnownEntities = q.get('strictKnownEntities') === '0' ? false : undefined;
    const runtime = q.get('runtime') === 'webllm' ? 'webllm' as const : undefined;
    const webllmParam = q.get('webllmModel');
    const webllmModel = webllmParam && (WEBLLM_MODELS as readonly string[]).includes(webllmParam) ? webllmParam : undefined;
    const webllmLocal = q.get('webllmLocal') === '1' ? true : undefined;
    const cacheParam = q.get('webllmCache');
    const webllmCache = cacheParam === 'cache' || cacheParam === 'indexeddb' || cacheParam === 'opfs' ? cacheParam : undefined;
    const mode = modeParam === 'beats' || modeParam === 'scene' ? modeParam : undefined;
    const shape = shapeParam === 'serialized' || shapeParam === 'prose-facts' ? shapeParam : undefined;
    const offscreenPolicy = offscreenParam === 'skip' || offscreenParam === 'judge' ? offscreenParam : undefined;
    return {
      ...(candidate ? { candidate } : {}),
      ...(mode ? { mode } : {}),
      ...(shape ? { shape } : {}),
      ...(model ? { model } : {}),
      ...(offscreenPolicy ? { offscreenPolicy } : {}),
      ...(temperature !== undefined ? { temperature } : {}),
      ...(fewShot ? { fewShot } : {}),
      ...(projection ? { projection } : {}),
      ...(schedHandback !== undefined ? { schedHandback } : {}),
      ...(settlementUnknownRule ? { settlementUnknownRule } : {}),
      ...(compactSettlement ? { compactSettlement } : {}),
      ...(settlementUnknownExample ? { settlementUnknownExample } : {}),
      ...(strictKnownEntities === false ? { strictKnownEntities } : {}),
      ...(runtime ? { runtime } : {}),
      ...(webllmModel ? { webllmModel } : {}),
      ...(webllmLocal ? { webllmLocal } : {}),
      ...(webllmCache ? { webllmCache } : {}),
      ...(semanticCtx ? { semanticCtx } : {}),
      ...(kv ? { kv } : {}),
      ...(nbatch ? { nbatch } : {}),
    };
  })());
  /** Submit wall-clock origin for this turn; the narration callbacks run outside
   * the submit closure, so the origin lives in a ref. */
  const submittedAtRef = useRef(0);
  /** Seconds since the page opened while the cold load is still running, so a
   * 120 s bounded load never looks like a frozen page. */
  const [loadSeconds, setLoadSeconds] = useState(0);
  const loadStartedRef = useRef(0);
  const [view, setView] = useState<ViewState | null>(null);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const [warning, setWarning] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<string[]>([]);
  const [stage, setStage] = useState<string>('');
  // The acceptance driver cannot tell a quiet failure recovery from an idle
  // page by body text alone; expose the same busy flag the submit guard uses.
  useEffect(() => {
    busyRef.current = busy;
    (window as unknown as { __worldBusy?: boolean }).__worldBusy = busy;
  }, [busy]);
  useEffect(() => {
    (window as unknown as { __worldPhase?: Phase }).__worldPhase = phase;
  }, [phase]);
  const sessionRef = useRef<LocalGameSession | null>(null);
  /** Product cap: one submit may wait 300 s at most. Automatic follow-up rounds
   * are stopped at 295 s so the player gets the committed point back inside the
   * cap instead of watching a chain of auto rounds. */
  const turnDeadlineRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const deadlineHitRef = useRef(false);
  /** pointId → how its committed narration was produced. Persisted inside the
   * same snapshot so a reload can label a program scene or a rejected draft
   * instead of showing it as accepted prose. */
  const narrationSourcesRef = useRef<Record<string, { source: 'model' | 'mixed' | 'program' | 'draft'; note?: string }>>({});
  const semanticRef = useRef<ProductEnginePort | null>(null);
  const narrationRef = useRef<ProductEnginePort | null>(null);
  const modelRef = useRef<LocalGameModel | null>(null);
  const storeRef = useRef<LocalProgressStore | null>(null);
  /** Optional remote copy of the same opaque snapshot. Play never waits for it;
   * the IndexedDB record is always written first. */
  const syncRef = useRef<ProductSync<LocalGameSnapshot> | null>(null);
  const [syncLabel, setSyncLabel] = useState<string | null>(null);
  const [durable, setDurable] = useState<boolean | null>(null);
  /** A live lease held by another tab (or by a reload that has not released
   * yet). The save is valid; it must never be archived or deleted for this. */
  const [leaseBlocked, setLeaseBlocked] = useState(false);
  const [isolationWarning, setIsolationWarning] = useState<string | null>(null);
  const [paused, setPaused] = useState(false);
  const [historyEntries, setHistoryEntries] = useState<HistoryEntry[]>([]);
  const [selectedPointId, setSelectedPointId] = useState<string | null>(null);
  const [saveStatus, setSaveStatus] = useState<SaveStatus>({ state: 'idle' });
  const [syncState, setSyncState] = useState<SyncState | null>(null);
  /** A 409 fork: both copies stay stored until the player chooses (G7). */
  const [syncConflict, setSyncConflict] = useState<ProgressConflictError<LocalGameSnapshot> | null>(null);
  // Node 22 exposes a global `navigator` without `onLine`, so reading it in the
  // initializer made SSR render the offline banner and the client the normal
  // panel. Start from the hydration-safe default and read the real value after
  // mount.
  const [online, setOnline] = useState(true);
  const leaseWorldRef = useRef<string | null>(null);

  useEffect(() => {
    setOnline(navigator.onLine);
    const up = () => {
      setOnline(true);
      // Reconnect flush (G7): queued offline saves upload; a 409 opens the
      // fork panel instead of being lost.
      void syncRef.current?.flush().then((result) => {
        if (result.conflictList.length) setSyncConflict(result.conflictList[0]);
      }).catch(() => undefined);
    };
    const down = () => setOnline(false);
    window.addEventListener('online', up);
    window.addEventListener('offline', down);
    return () => { window.removeEventListener('online', up); window.removeEventListener('offline', down); };
  }, []);

  // Isolation is a product requirement, not an optimization: without the
  // COOP/COEP headers the wasm runtime drops to one thread. Keep the warning
  // persistent instead of a one-shot toast.
  useEffect(() => {
    const isolated = globalThis.crossOriginIsolated === true;
    (window as unknown as { __worldIsolation?: unknown }).__worldIsolation = { crossOriginIsolated: isolated, at: Date.now() };
    setIsolationWarning(isolated ? null : '页面未启用跨源隔离（COOP/COEP）：本地模型只能单线程运行，会明显变慢。请确认通过站点地址打开，且文档响应带 Cross-Origin-Opener-Policy 与 Cross-Origin-Embedder-Policy。');
  }, []);

  /** Fallback only: when the platform has no IndexedDB the session runs in
   * memory and the page keeps a best-effort localStorage copy so a refresh is
   * not a guaranteed loss. Durable sessions save through the store instead. */
  const save = useCallback((snapshot: LocalGameSnapshot) => {
    if (snapshot.transport.work) return; // never persist a half-settled point
    const sync = syncRef.current;
    if (sync) {
      // The session already wrote the durable record (it owns the revision CAS).
      // push() uploads that payload without writing the store again, so the
      // sync layer can never bump the revision behind the session's back.
      void sync.push(snapshot).then((result) => {
        const outcome = result.outcome;
        if (outcome?.status === 'conflict') setSyncConflict(outcome.conflict);
        setSyncLabel(outcome?.status === 'synced' ? '已同步'
          : outcome?.status === 'queued' ? '已存本地，等待联网同步'
          : outcome?.status === 'conflict' ? '另一台设备也保存了：需要你选择保留哪份'
          : outcome?.status === 'local-only' ? '只存本地'
          : result.note ?? null);
        setSyncState(outcome?.status === 'synced' ? 'synced'
          : outcome?.status === 'queued' ? 'offline'
          : outcome?.status === 'conflict' ? 'conflict'
          : outcome?.status === 'local-only' ? 'local-only'
          : 'failed');
      }).catch((e) => { console.warn('[world-local] sync save failed', e); setSyncState('failed'); });
      return;
    }
    if (storeRef.current?.durable) return;
    try { localStorage.setItem(SAVE_KEY, JSON.stringify(snapshot)); } catch (e) { console.warn('[world-local] save failed', e); }
  }, []);

  const refresh = useCallback(async () => {
    const session = sessionRef.current;
    if (!session) return;
    const state = await session.state();
    // Independent check: the state the page is about to render must hash to the
    // digest the transport recorded for the head point. A mismatch means the
    // in-memory state and the committed record disagree; refuse to continue
    // rather than play on a silently diverged world.
    const snapshot = session.snapshot;
    const expected = snapshot.transport.pointStates[snapshot.transport.headPointId]?.stateDigest ?? null;
    const actual = await stateDigest(state);
    if (expected && actual !== expected) {
      throw new Error(`state_digest_mismatch: head=${snapshot.transport.headPointId} expected=${expected.slice(0, 12)} actual=${actual.slice(0, 12)}`);
    }
    setView(viewOf(state));
    // Full committed record for independent state review (05) and replay: the
    // visible view alone cannot prove which task deltas reached the save.
    // A getter, not a captured object: a driver that reads it after a turn must
    // see the current record, not the restore-time snapshot.
    (window as unknown as { __worldSnapshot?: unknown }).__worldSnapshot =
      () => structuredClone(sessionRef.current?.snapshot ?? session.snapshot);
    const context = await session.transport.execute('get_context', {}, { worldId: session.worldId });
    setHistory(session.commandsPlayed);
    // Read-only history view: committed points and their narration status.
    const points = Object.values(snapshot.transport.points).map((point) => ({
      pointId: point.id, sequence: point.sequence, kind: point.kind,
      stateDigest: snapshot.transport.pointStates[point.id]?.stateDigest ?? null,
      advanceId: point.advanceId ?? null,
    }));
    const narrationStatusById = Object.fromEntries(
      Object.entries(snapshot.transport.narrations).map(([id, entry]) => [id, entry.status]),
    );
    setHistoryEntries(historyEntriesFromPoints(points, { narrationStatusById }));
    setPaused(Boolean(snapshot.transport.control.paused));
    // A conflict-blocked session can leave flushPersistence waiting on its own
    // drain; the page must still paint. Bounded wait, then the snapshot save is
    // best effort.
    setSaveStatus({ state: 'saving' });
    await Promise.race([
      session.flushPersistence().then(
        () => setSaveStatus({ state: 'saved', savedAtLabel: new Date().toLocaleTimeString() }),
        (error) => setSaveStatus({ state: 'failed', error: error instanceof Error ? error.message : String(error) }),
      ),
      new Promise<void>((resolve) => setTimeout(resolve, 8_000)),
    ]);
    save(session.snapshot);
    setPhase((current) => current === 'streaming' ? 'ready' : current);
    return context;
  }, [save]);

  /** G7: the player resolves a fork. keep-remote replaces the local store and
   * reloads (the open session is stale); keep-local-fork uploads the local
   * branch and leaves the remote branch readable. */
  const chooseSync = useCallback(async (choice: 'keep-remote' | 'keep-local-fork') => {
    const sync = syncRef.current;
    const conflict = syncConflict;
    if (!sync || !conflict) return;
    try {
      await sync.choose(choice, conflict);
      setSyncConflict(null);
      setSyncState(choice === 'keep-remote' ? 'synced' : 'local-only');
      if (choice === 'keep-remote') { window.location.reload(); return; }
      setMessage('已保留本地分支并上传；另一支仍可从远端恢复。');
      await refresh();
    } catch (error) {
      setMessage(`冲突选择失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }, [syncConflict, refresh]);

  useEffect(() => {
    let alive = true;
    // The evidence globals exist from page start, not only after the first
    // turn: an acceptance driver uses them to prove it is on the product page
    // before any turn runs. Existing arrays survive a StrictMode remount.
    {
      const w = window as unknown as { __worldTurns?: unknown[]; __worldGenerations?: unknown[]; __worldCandidate?: unknown[] };
      w.__worldTurns ??= [];
      w.__worldGenerations ??= [];
      w.__worldCandidate ??= [];
    }
    /** Cancels the StrictMode-probe cold-load timer if this mount is unmounted
     * before the real load starts. */
    let releaseLoadGate: (() => void) | null = null;
    loadStartedRef.current = performance.now();
    const ticker = setInterval(() => {
      setLoadSeconds(Math.max(0, Math.round((performance.now() - loadStartedRef.current) / 1000)));
    }, 1000);
    (async () => {
      try {
        // The static world is verified, not merely parsed: asset hash, initial
        // digest, canonical state digest and S0 equality must all match the
        // registration, or the game refuses to start.
        // A second static world is selected by URL; both are loaded with the
        // same strict digest checks. Default stays the dragon world.
        const secondWorld = new URLSearchParams(window.location.search).get('world') === 'mistport-research';
        const worldAsset = secondWorld ? MISTPORT_WORLD_ASSET : STATIC_WORLD_ASSET;
        const worldRegistration = secondWorld ? MISTPORT_WORLD_REGISTRATION : STATIC_WORLD_REGISTRATION;
        const assetUrl = new URL(worldAsset, window.location.href).href;
        const assetResponse = await fetch(assetUrl, { cache: 'no-store' });
        if (!assetResponse.ok) throw new StaticWorldError('file_hash', `world asset HTTP ${assetResponse.status}`);
        const world = await loadStaticWorld(await assetResponse.text(), worldRegistration);
        const arm = narrationArm.current;
        // 手机默认单引擎 0.6B 兼顾两角色（内存与稳定性）
        const narrationKey: NarrationModelKey = microOnly
          ? DEFAULT_NARRATION_MODEL
          : arm.model ?? (isPhoneBrowser() ? 'semantic' : DEFAULT_NARRATION_MODEL);
        const narrationSpec = NARRATION_MODELS[narrationKey];
        // The engines are constructed first but NOT loaded yet: the local save
        // must restore and paint before a ~100 s cold load, otherwise a reload
        // shows an empty history while the models load.
        setMessage('正在读取本地存档…');
        // Which device this page actually gets, recorded next to the timings:
        // the 99999-layer request alone cannot prove the GPU carried the model.
        const gpu = await probeGpu();
        (window as unknown as { __worldGpu?: unknown }).__worldGpu = gpu;
        console.info('[world-local] gpu probe', JSON.stringify(gpu));
        // 8192 covers the measured prompt (max 6,797 tokens, E42) plus the
        // repair feedback; the gate arms ran at 8192 (D-142).
        // D-022 runtime prototype: one WebLLM 4B engine serves both roles.
        const webllmModel = arm.webllmModel ?? WEBLLM_MODEL;
        const webllmBase = arm.webllmLocal ? new URL(`/models/webllm/${webllmModel}/`, window.location.href).href : undefined;
        const webllm = arm.runtime === 'webllm' ? resilientWebLlm(webllmModel, 'webllm', webllmBase, arm.webllmCache) : null;
        const semantic = microOnly
          ? {
            info: { backend: 'blocked', modelId: null },
            async load() { /* no semantic engine in micro-only */ },
            async complete(): Promise<string> { throw new Error('semantic_llm_blocked'); },
            async dispose() { /* nothing to dispose */ },
            cancelActive() { return 0; },
            runtime() { return null; },
          }
          : webllm ?? resilientEngine(SEMANTIC_MODEL, arm.semanticCtx ?? DEFAULT_SEMANTIC_CTX, 'semantic', SEMANTIC_MODEL_BYTES, arm.kv ?? 'q8_0', (prompt) => {
            const rec = turnRecordRef.current;
            if (rec) (rec.semanticPrompts ??= []).push({ at: Date.now(), prompt });
          }, arm.nbatch);
        semanticRef.current = semantic;
        const candidate = arm.candidate ?? (window as unknown as { __jityNarrationCandidate?: string }).__jityNarrationCandidate ?? 'auto';
        // The rules arm never calls a narration engine, so it does not load one.
        // The 0.6B narration arm shares the semantic engine: one set of
        // weights, at the cost of serialising narration against settlement.
        const narration = candidate === 'rules' ? null : webllm ?? (narrationKey === 'semantic'
          ? semantic
          : resilientEngine(narrationSpec.url, narrationSpec.contextSize, 'narration', narrationSpec.bytes));
        narrationRef.current = narration;
        // Arm identity is evidence: 09 records it next to every turn, including
        // the exact narration file and its hash so no run can silently swap weights.
        (window as unknown as { __worldArm?: unknown }).__worldArm = {
          candidate, mode: arm.mode ?? null, shape: arm.shape ?? null,
          offscreenPolicy: arm.offscreenPolicy ?? 'judge',
          narrationModel: candidate === 'rules' ? 'rules' : narrationKey,
          narrationFile: candidate === 'rules' ? null : narrationSpec.url,
          semanticCtx: arm.semanticCtx ?? DEFAULT_SEMANTIC_CTX, kv: arm.kv ?? 'q8_0', nBatch: arm.nbatch ?? null,
          narrationBytes: candidate === 'rules' ? 0 : narrationSpec.bytes,
          narrationSha256: candidate === 'rules' ? null : narrationSpec.sha256,
          narrationTemperature: arm.temperature ?? null,
          narrationFewShot: arm.fewShot ?? null,
          narrationProjection: arm.projection ?? null,
          schedHandback: arm.schedHandback ? 'player' : 'model',
          settlementUnknownRule: arm.settlementUnknownRule ?? null,
          compactSettlement: arm.compactSettlement ?? null,
          settlementUnknownExample: arm.settlementUnknownExample ?? null,
          strictKnownEntities: arm.strictKnownEntities ?? true,
          runtime: arm.runtime === 'webllm' ? 'webllm' : 'wllama',
          webllmModel: arm.runtime === 'webllm' ? webllmModel : null,
          webllmLocal: arm.webllmLocal === true,
          webllmCache: arm.webllmCache ?? 'indexeddb',
          micro: microParam, microContinuation: microParam ? microContinuationMode : null,
          events: eventsArmEnabled(),
        };
        // Experimental micro workflow: rules + int8 scorer for targets, behind
        // ?micro=1. The LLM path stays the default; stats land on window for
        // the acceptance driver.
        const microEnabled = microParam || microOnly;
        (window as unknown as { __microEnabled?: boolean }).__microEnabled = microEnabled;
        /** One micro call goes to both the session-wide array (driver
         * compatibility) and the current turn record (per-player-operation
         * accounting). */
        const recordMicro = (port: string, record: object) => {
          const row = { port, ...record };
          const store = window as unknown as { __microStats?: unknown[] };
          (store.__microStats ??= []).push(row);
          const turn = turnRecordRef.current;
          if (turn) (turn.microStats ??= []).push(row);
        };
        const microTargets = microEnabled
          ? createMicroTargets({
            rulesOnly: semanticArm === 'rules',
            skipRules: semanticArm === 'classifier',
            onStats: (record) => recordMicro('targets', record),
          })
          : undefined;
        const existencePort = microEnabled && (existenceShadow || semanticDecide) ? createMicroExistence() : undefined;
        const extractionPort = microEnabled && semanticDecide ? createMicroExtraction() : undefined;
        const decider = extractionPort
          ? { extraction: extractionPort, existence: existencePort, minScore: 0.6, minMargin: 0.15, minExistence: 0.75 }
          : undefined;
        const microResultsBase = microEnabled
          ? createMicroResults({
            existence: semanticArm === 'rules' ? undefined : existencePort,
            decider: semanticArm === 'rules' ? undefined : decider,
            skipModel: semanticArm === 'rules',
            skipRules: semanticArm === 'classifier',
            onStats: (record) => recordMicro('results', record),
          })
          : undefined;
        // Feed settled outcomes back to the action-space history: a failed or
        // blocked action strengthens the next-action novelty penalty.
        const microResults = microResultsBase
          ? async (request: Parameters<typeof microResultsBase>[0]) => {
            const out = await microResultsBase(request);
            if (out && actionSpace) {
              for (const fact of out.facts) {
                const member = fact.memberIds[0];
                if (member && fact.outcome) {
                  actionHistory.recordOutcome?.(member, fact.outcome);
                  console.info(`[world-local space-outcome] ${member} ${fact.outcome}`);
                }
              }
            }
            return out;
          }
          : undefined;
        const useModelPorts = microEnabled && semanticArm !== 'rules';
        const protagonistDecisionModel = protagonistAutonomy && protagonistModel
          ? (protagonistModel === 'runtime-lr'
            ? await loadDecisionModel('/micro/runtime-decision-lr.json', runtimeDecisionText) ?? undefined
            : await loadDecisionModel('/micro/decision-grid-lr.json') ?? undefined)
          : undefined;
        const sanityModel = sanityUpdateModel && useModelPorts
          ? createSanityUpdate({ onStats: (record) => recordMicro('sanity-update', record) })
          : undefined;
        const behaviorRanker = behaviorRankModel && useModelPorts
          ? await loadNpcRanker('/micro/npc-ranker-lr.json') ?? undefined
          : undefined;
        const subtaskJudge = subtaskJudgeModel && useModelPorts
          ? createSubtaskJudge({})
          : undefined;
        const microUpdates = useModelPorts
          ? createMicroUpdates({ onStats: (record) => recordMicro('updates', record) })
          : undefined;
        const microJudge = useModelPorts
          ? createBehaviorJudge({ onStats: (record) => recordMicro('judge', record) })
          : undefined;
        const microBehavior = useModelPorts
          ? createMicroBehavior({ onStats: (record) => recordMicro('behavior', record) })
          : undefined;
        const microContinuation = microEnabled && microContinuationMode !== 'off'
          ? createMicroContinuation({
            ruleOnly: microContinuationMode === 'rule' || semanticArm === 'rules',
            onStats: (record) => recordMicro('continuation', record),
          })
          : undefined;
        const microReaction = useModelPorts && microJudge
          ? createMicroReaction({
            judge: microJudge,
            onStats: (record) => recordMicro('reaction', record),
          })
          : undefined;
        const microTaskVerifier = useModelPorts && taskVerifierMicro
          ? createMicroTaskVerifier({ onStats: (record) => recordMicro('task-verifier', record) })
          : undefined;
        const microTaskProposer = taskProposerMicro && semanticArm !== 'rules' && !microOnly
          ? createMicroTaskProposer({ onStats: (record) => recordMicro('task-proposer', record) })
          : undefined;
        const microGoalTasks = (useModelPorts && taskStageGoal) || microOnly
          ? createMicroGoalTasks({ requireProgramCoverage: true, ...(taskJudgeProgram || microOnly ? { programJudge: true } : {}), onStats: (record) => recordMicro('goal-tasks', record) })
          : undefined;
        const microSubtasksBase = useModelPorts && (subtasksProgram || microOnly) ? createProgramSubtasks : undefined;
        const microSubtasks = microSubtasksBase && subtaskJudge
          ? createJudgedSubtasks(microSubtasksBase, subtaskJudge, { onStats: (record) => recordMicro('subtask-judge', record) })
          : microSubtasksBase;
        {
          const armInfo = (window as unknown as { __worldArm?: Record<string, unknown> }).__worldArm;
          if (armInfo) {
            armInfo.microReaction = Boolean(microReaction);
            armInfo.microTaskVerifier = Boolean(microTaskVerifier);
            armInfo.taskVerifier = taskVerifierMicro ? 'micro' : 'llm';
            armInfo.taskProposer = taskProposerMicro ? 'micro' : 'llm';
            armInfo.taskStage = taskStageGoal || microOnly ? 'goal' : 'llm';
            armInfo.taskJudge = taskJudgeProgram || microOnly ? 'program' : 'model';
            armInfo.subtasks = subtasksProgram || microOnly ? 'program' : 'llm';
            armInfo.action = actionSpace ? 'space' : (actionTemplateOnly || microOnly ? 'template' : 'llm');
            armInfo.exploreEpsilon = exploreEpsilon ?? null;
            armInfo.protagonist = protagonistAutonomy ? 'autonomy' : 'direct';
            armInfo.protagonistModel = protagonistDecisionModel
              ? (protagonistModel === 'runtime-lr' ? 'runtime-lr' : 'decision-grid-lr')
              : (protagonistModel ? `${protagonistModel}-unavailable` : null);
            armInfo.sanityUpdate = sanityModel ? 'minirbt-update' : (sanityUpdateModel ? 'minirbt-update-unavailable' : null);
            armInfo.behaviorRank = behaviorRanker ? 'npc-ranker-lr' : (behaviorRankModel ? 'npc-ranker-lr-unavailable' : null);
            armInfo.behaviorGen = behaviorGenRecord ? 'record' : null;
            armInfo.subtaskJudge = microSubtasks !== microSubtasksBase ? 'subtask-validity-minirbt' : (subtaskJudgeModel ? 'subtask-validity-unavailable' : null);
            armInfo.protagonistPersonality = protagonistPersonalityOverride ?? null;
            armInfo.protagonistSanity = protagonistSanityOverride ?? null;
            armInfo.protagonistConditions = protagonistConditions ?? null;
            armInfo.targets = targetsRuleOnly || microOnly ? 'rule' : 'llm';
            armInfo.microOnly = microOnly;
            armInfo.semanticEngine = microOnly ? 'absent' : 'present';
            armInfo.semanticArm = semanticArm;
            armInfo.schedHandback = arm.schedHandback ? 'player' : 'model';
          }
        }
        // ?record=1 captures every semantic (prompt, raw) pair for task-model
        // training; the narration engine is not wrapped.
        const recordParam = new URLSearchParams(window.location.search).get('record') === '1';
        const recordEngine = <T extends object>(engine: T): T => (recordParam
          ? new Proxy(engine, {
            get(target, prop, receiver) {
              if (prop === 'complete') {
                return async (prompt: string, opts: unknown) => {
                  const started = performance.now();
                  const raw = await (target as unknown as { complete: (p: string, o: unknown) => Promise<string> }).complete(prompt, opts);
                  const store = window as unknown as { __semanticLog?: unknown[] };
                  (store.__semanticLog ??= []).push({ prompt, raw, ms: performance.now() - started });
                  return raw;
                };
              }
              const value = Reflect.get(target, prop, receiver);
              return typeof value === 'function' ? value.bind(target) : value;
            },
          })
          : engine);
        // Evaluation arms never let the semantic LLM answer; the handlers
        // catch the abort and continue conservatively (D-123).
        const blockSemantic = <T extends object>(engine: T): T => (semanticArm
          ? new Proxy(engine, {
            get(target, prop, receiver) {
              if (prop === 'complete' || prop === 'chat') {
                return async () => { throw new Error('semantic_arm_abstain'); };
              }
              const value = Reflect.get(target, prop, receiver);
              return typeof value === 'function' ? value.bind(target) : value;
            },
          })
          : engine);
        const model = new LocalGameModel(recordEngine(blockSemantic(semantic)), {
          ...(microTargets ? { microTargets } : {}),
          ...(actionSpace ? { actionSpace: true, actionHistory } : {}),
          ...(exploreEpsilon !== undefined ? { exploreEpsilon } : {}),
          ...(protagonistAutonomy ? {
            protagonistAutonomy: true,
            ...(protagonistDecisionModel ? { protagonistDecisionModel } : {}),
            ...(protagonistPersonalityOverride ? { protagonistPersonalityOverride } : {}),
            ...(protagonistSanityOverride !== undefined ? { protagonistSanityOverride } : {}),
            ...(protagonistConditions ? { protagonistConditions } : {}),
          } : {}),
          ...(sanityModel ? { sanityModel } : {}),
          ...(actionTemplateOnly || microOnly ? { templateOnly: true } : {}),
          ...(targetsRuleOnly || microOnly ? { targetsNoLlm: true } : {}),
          ...(microOnly ? { microOnly: true } : {}),
          ...(microResults ? { microResults } : {}),
          ...(microUpdates ? { microUpdates } : {}),
          ...(microBehavior && !behaviorRanker ? { behavior: microBehavior } : {}),
          ...(behaviorRanker ? { behaviorRanker } : {}),
          ...(behaviorGenRecord ? {
            behaviorGenerator: (input: unknown) => {
              const store = ((globalThis as unknown as { __worldBehaviorInputs?: unknown[] }).__worldBehaviorInputs ??= []);
              store.push(input);
              try { window.sessionStorage.setItem('__worldBehaviorInputs', JSON.stringify(store)); } catch { /* ignore */ }
              return null;
            },
          } : {}),
          ...(microJudge ? { judge: microJudge } : {}),
          ...(microContinuation ? { microContinuation } : {}),
          ...(microReaction ? { microReaction } : {}),
          ...(microTaskVerifier ? { microTaskVerifier } : {}),
          ...(microTaskProposer ? { microTaskProposer } : {}),
          ...(microGoalTasks ? { microGoalTasks } : {}),
          ...(microSubtasks ? { microSubtasks } : {}),
          ...(microEnabled ? { structuredActions: true, programScene: true, localPosition: true } : {}),
          ...(microEnabled && itemEffectMode === 'llm' ? { itemEffectDefault: true } : {}),
          ...(microEnabled && itemEffectMode === 'pair'
            ? { itemEffectModel: createItemPairModel({ onStats: (record) => recordMicro('item-pair', record) }) }
            : {}),
          narrationEngine: narration ?? undefined,
          // The static world names the player's character; the first point of
          // a player round holds only that character so its settlement can
          // commit and be narrated before the rest of the roster is judged.
          protagonistId: world.state.protagonistId,
          ...(arm.offscreenPolicy ? { offscreenPolicy: arm.offscreenPolicy } : {}),
          narrationMode: 'instruct',
          narrationCandidate: (candidate ?? 'builtin') as 'auto' | 'trained' | 'instruct' | 'constrained' | 'builtin' | 'rules',
          ...(arm.mode ? { trainedMode: arm.mode } : {}),
          ...(arm.shape ? { trainedPromptShape: arm.shape } : {}),
          // The fact-structure candidate writes one verified beat per model
          // call; `beats` means model prose per beat (not the program realizer).
          // Per-beat budget: 200 tokens made every 1.7B beat end at the limit
          // (8978 run); the beat prompt asks 2-6 sentences, so give it the same
          // room as the scene arm.
          narrationMaxTokens: candidate === 'constrained' ? 480 : 200,
          narrationTemperature: arm.temperature ?? 0.45,
          ...(arm.fewShot ? { narrationFewShot: true } : {}),
          ...(arm.projection ? { narrationProjection: arm.projection } : {}),
          ...(arm.settlementUnknownRule ? { settlementUnknownRule: true } : {}),
          ...(arm.compactSettlement ? { compactSettlement: true } : {}),
          ...(arm.settlementUnknownExample ? { settlementUnknownExample: true } : {}),
          ...(arm.strictKnownEntities === false ? { strictKnownEntities: false } : {}),
          onTask: (task, key, detail) => {
            // stageMs/stages arrive on the updates task detail: printing them
            // here keeps the per-stage cost visible even when the turn times out
            // before the submission ledger is closed.
            const stageNote = detail.stageMs && typeof detail.stageMs === 'object'
              ? ` stages=${Object.entries(detail.stageMs).map(([name, ms]) => `${name}:${Math.round(Number(ms))}`).join(',')}`
              : '';
            const scope = detail.scope;
            const scopeNote = scope
              ? ` scope=${scope.mode ?? '?'} affected=${scope.affectedCharacters ?? '?'}/${(scope.affectedCharacters ?? 0) + (scope.unaffectedCharacters ?? 0)} taskIds=${scope.affectedTaskIds?.length ?? 0} rows=${scope.taskRows ?? '?'}`
              : '';
            console.info(`[world-local task] ${task} ${key} ${Math.round(detail.ms)}ms fallback=${detail.fallback} ${detail.error ?? ''}${stageNote}${scopeNote}`);
            {
              // Raw answer, validated value and issue codes per semantic call:
              // training labels need the engine's verdict, not just the raw text.
              const live = turnRecordRef.current;
              if (live) (live.semanticCalls ??= []).push({
                task, key, ms: Math.round(detail.ms), fallback: detail.fallback,
                raw: detail.raw ?? null, value: detail.value ?? null,
                issues: (detail.issues ?? []).map((issue) => issue.code),
                error: detail.error ?? null, promptChars: detail.promptChars ?? null,
                source: detail.source ?? null,
                attempts: detail.calls?.length ?? null,
                stages: detail.stages ?? null,
                stageMs: detail.stageMs ?? null,
                scope: detail.scope ?? null,
                attempt: detail.attempt === true,
              });
            }
            if (task === 'action' || task === 'targets' || task === 'reaction') {
              const live = turnRecordRef.current;
              if (live) (live.actions ??= []).push({
                task, key, ms: Math.round(detail.ms), fallback: detail.fallback, error: detail.error ?? null,
                // A program skip (no model call) and a skip the model chose
                // itself are different facts about the run; keep both.
                source: detail.source ?? null,
                issues: (detail.issues ?? []).map((issue) => issue.code),
                recordKind: detail.source ? 'result' : 'attempt',
                raw: detail.raw ?? null,
                value: detail.value,
                calls: detail.calls,
                issueDetails: (detail.issues ?? [])
                  .filter((issue) => issue.severity === 'error')
                  .map((issue) => ({ code: issue.code, message: issue.message, detail: issue.detail ?? null })),
              });
            }
            setStage(STAGE_LABEL[task] ?? task);
            if (task === 'narration') setStage('');
            // A driver that times out mid-turn must still see the engines that
            // actually ran. The finally block only runs when submit settles.
            {
              const liveRecord = turnRecordRef.current;
              if (liveRecord) {
                liveRecord.engines = [engineCounters('semantic', semanticRef.current), engineCounters('narration', narrationRef.current)]
                  .filter((entry): entry is NonNullable<typeof entry> => entry != null);
                (window as unknown as { __worldLive?: unknown }).__worldLive = {
                  turn: liveRecord.index, at: Date.now(), engines: liveRecord.engines,
                  modelId: liveRecord.modelId, generations: liveRecord.generations ?? null,
                  gpu: (window as unknown as { __worldGpu?: unknown }).__worldGpu ?? null,
                };
              }
            }
            if (task !== 'narration') return;
            // Only a run-level failure (empty answer, transport error) gets a
            // note. Non-empty model prose is never annotated as corrected.
            const failed = Boolean(detail.error) && (detail.error === 'empty_model_output' || detail.fallback);
            const fallbackNote = detail.error === 'empty_model_output' ? '模型这次没有写出正文。' : '正文已按已结算事实修正';
            setEntries((list) => updateLast(list, (entry) => ({
              ...entry,
              note: failed ? fallbackNote : null,
              ms: Math.round(detail.ms),
            })));
          },
          onNarrationDebug: (debug) => {
            (window as unknown as { __worldDebug?: unknown }).__worldDebug = debug;
            const liveRecord = turnRecordRef.current;
            if (liveRecord) {
              // Full raw capture: the model's own answer and the exact prompt
              // it answered, not a truncated excerpt.
              liveRecord.narration = {
                pointId: debug.pointId,
                rawAttempts: debug.rawAttempts,
                raw: debug.raw,
                text: debug.text,
                prompt: debug.prompt,
              };
              (liveRecord.pointPrompts ??= []).push({ pointId: debug.pointId, prompt: debug.prompt, text: debug.text });
            }
          },
          // Candidate provenance (grade, per-sentence sources, attempts) is kept
          // apart from the in-model debug record and from the program draft.
          onNarrationEvidence: (record) => {
            const w = window as unknown as { __worldCandidate?: unknown[] };
            (w.__worldCandidate ??= []).push(record);
          },
          onNarrationProgress: (progress) => {
            const startRecord = turnRecordRef.current;
            const at = Math.round(performance.now() - submittedAtRef.current);
            if (startRecord?.clocks && startRecord.clocks.narrationStartedAtMs == null) {
              startRecord.clocks.narrationStartedAtMs = at;
            }
            if (startRecord) {
              startRecord.pointNarration ??= {};
              const slot = (startRecord.pointNarration[progress.pointId] ??= { startedAtMs: at, firstTextAtMs: null, completedAtMs: null });
              if (slot.firstTextAtMs == null && progress.raw.trim()) slot.firstTextAtMs = at;
            }
            const globals = globalThis as unknown as { __worldFirstTextAt?: number };
            if (!globals.__worldFirstTextAt) globals.__worldFirstTextAt = Date.now();            setPhase('streaming');
            // Exactly what the model returned. No character substitution: the
            // page must be identical to the model text (whitespace kept).
            const text = progress.raw;
            // First visible model text; the same prose is completed in place.
            const draftMs = Math.round(performance.now() - submittedAtRef.current);
            const record = turnRecordRef.current;
            if (record && record.draftMs == null) record.draftMs = draftMs;
            // First model text actually visible to the player. This is the
            // 60 s clock; completion is recorded separately below.
            if (record?.clocks && record.clocks.firstReadableAtMs == null && text.trim()) {
              record.clocks.firstReadableAtMs = draftMs;
              record.clocks.firstReadableSource = 'model';
            }
            setEntries((list) => updateLast(list, (entry) => {
              const points = [...(entry.points ?? [])];
              const index = points.findIndex((part) => part.pointId === progress.pointId);
              // Streaming text is the model's own prose. It is not "accepted"
              // until the call finishes, but it is not a draft to be replaced.
              if (index < 0) points.push({ pointId: progress.pointId, text, source: 'model' });
              else if (points[index].source !== 'program') points[index] = { ...points[index], text };
              points.splice(0, points.length, ...inPointOrder(points));
              return { ...entry, points, text: joinPointTexts(points), draftMs: entry.draftMs ?? draftMs };
            }));
          },
          onNarrationComplete: (progress) => {
            // Exactly what the model returned. No character substitution: the
            // page must be identical to the model text (whitespace kept).
            const text = progress.raw;
            const atMs = Math.round(performance.now() - submittedAtRef.current);
            // Non-empty model prose is shown exactly as returned. Source = model
            // describes where it came from; it is not a quality verdict.
            const source = progress.source ?? 'model';
            if (!text.trim()) {
              // The only non-content case: the model returned nothing. The page
              // shows a status note; it does not write program prose.
              setEntries((list) => updateLast(list, (entry) => entry.acceptedMs == null
                ? { ...entry, text: '', failed: true, note: '模型这次没有写出正文；已结算的事实仍保留，可以再试一次。' }
                : entry));
              setPhase('ready');
              return;
            }
            narrationSourcesRef.current[progress.pointId] = { source };
            const pointSlot = turnRecordRef.current?.pointNarration?.[progress.pointId];
            if (pointSlot) {
              pointSlot.completedAtMs = atMs;
              if (pointSlot.firstTextAtMs == null) pointSlot.firstTextAtMs = atMs;
            }
            const clocks = turnRecordRef.current?.clocks;
            if (clocks && clocks.firstReadableAtMs == null) {
              clocks.firstReadableAtMs = atMs;
              clocks.firstReadableSource = source;
            }
            if (clocks && clocks.firstAcceptedAtMs == null) clocks.firstAcceptedAtMs = atMs;
            const record = turnRecordRef.current;
            if (record) {
              record.narrations = record.narrations ?? [];
              record.narrations.push({ pointId: progress.pointId, source, atMs });
              if (record.source == null) {
                record.source = source;
                record.segments = progress.segments?.map((segment) => ({ id: segment.id, source: segment.source }));
              }
              record.acceptedMs = record.acceptedMs ?? atMs;
            }
            setEntries((list) => updateLast(list, (entry) => {
              const points = [...(entry.points ?? [])];
              const index = points.findIndex((part) => part.pointId === progress.pointId);
              const segments = progress.segments?.map((segment) => ({ id: segment.id, kind: segment.kind, source: segment.source, text: segment.text }));
              if (index < 0) points.push({ pointId: progress.pointId, text, source, ...(segments ? { segments } : {}) });
              else points[index] = { ...points[index], pointId: progress.pointId, text, source, ...(segments ? { segments } : {}) };
              // 只含时间行的 point 是记分板，不写进正文，也留在记录之外
              const ordered = inPointOrder(points).filter((part) => !isBookkeepingText(part.text ?? ''));
              // Evidence: the turn record carries the same per-point prose the
              // article renders, so a driver can compare them verbatim.
              if (record) record.points = ordered.map((part) => ({ ...part }));
              return { ...entry, points: ordered, text: joinPointTexts(ordered),
                note: entry.note === MISSING_NARRATION_NOTE ? null : entry.note,
                acceptedMs: atMs, ms: atMs };
            }));
            setPhase('ready');
          },
        });
        modelRef.current = model;
        // Durable progress lives in IndexedDB with a writer lease; the old
        // single-slot localStorage snapshot is migrated non-destructively.
        // D-131：另一标签页占着库时 open 会无限挂起，15 s 后给出可恢复提示。
        const store = await Promise.race([
          openLocalProgressStore(),
          new Promise<never>((_, reject) => { setTimeout(() => reject(new Error('storage_timeout')), 15_000); }),
        ]);
        storeRef.current = store;
        const syncBase = process.env.NEXT_PUBLIC_LOCAL_PROGRESS_URL ?? 'http://127.0.0.1:8000/local-progress';
        if (store.durable) {
          // writeLocal lets restore() persist a remote head before any session
          // owns the store; the page itself only pushes (skipLocal), so the
          // session stays the sole writer once open.
          const sync = createProductSync<LocalGameSnapshot>({ store, worldId: world.worldId, baseUrl: syncBase, writeLocal: true });
          syncRef.current = sync;
          void sync.flush().then((outcome) => {
            if (outcome.conflictList.length) setSyncConflict(outcome.conflictList[0]);
            if (outcome.remaining > 0) setSyncLabel(`还有 ${outcome.remaining} 段进度等待同步`);
          }).catch(() => undefined);
        }
        setDurable(store.durable);
        if (!store.durable) {
          setWarning('浏览器没有提供 IndexedDB：本局进度只保存在内存里，刷新会丢失。');
        }
        const migration = await migrateLegacySnapshot(store, { removeSource: true });
        if (migration.status === 'migrated') console.info('[world-local] migrated legacy snapshot', migration.revision);
        if (migration.status !== 'absent' && migration.status !== 'migrated') {
          console.warn('[world-local] legacy migration', migration.status, migration.backupKey ?? '');
        }
        // G7: local save first; only when none exists is the remote head pulled,
        // and only as an opaque snapshot. A conflict keeps both copies for the
        // player to choose; an unavailable service leaves local play untouched.
        if (store.durable && syncRef.current) {
          const localRecord = await store.load(world.worldId).catch(() => null);
          if (!localRecord) {
            try {
              const pulled = await syncRef.current.restore();
              if (pulled.source === 'remote' && pulled.snapshot) {
                console.info('[world-local] restored remote progress');
                setSyncState('synced');
              } else if (pulled.conflict) {
                setSyncState('conflict');
              }
            } catch (restoreError) {
              console.warn('[world-local] remote progress restore failed', restoreError);
            }
          }
        }
        let session: LocalGameSession;
        let restored = false;
        // Prose for the last committed point that the previous page never
        // finished; written after the narration model loads, before ready.
        let finishSavedNarration = false;
        try {
          session = await openWithLease(store, world, model, () => alive, () => narrationSourcesRef.current, recordCommitEvent,
            microTaskProposer ? () => microTaskProposer.exportLedger() ?? undefined : undefined,
            microTaskProposer ? (ledger) => microTaskProposer.importLedger(ledger) : undefined,
            microGoalTasks ? () => microGoalTasks.exportLedger() ?? undefined : undefined,
            microGoalTasks ? (ledger) => microGoalTasks.importLedger(ledger) : undefined,
            arm.schedHandback ?? true, 20, seededRoll);
          (window as unknown as { __worldLease?: unknown }).__worldLease = { blocked: false, at: Date.now() };
          // A save can carry an advance left open by a failed turn. The next
          // submit would be refused as turn_in_progress (2603 run: ready, then
          // submit_refused). Cancel it once at load and keep everything that
          // was already committed. A user pause is not a failed turn: keep the
          // frozen work so resume can finish it.
          if (session.snapshot.transport.advance && !session.snapshot.transport.control.paused) {
            try {
              await Promise.race([
                session.cancel('restored_unfinished'),
                new Promise((resolve) => setTimeout(resolve, 15_000)),
              ]);
            } catch (cancelError) { console.warn('[world-local] cancel of a restored unfinished turn failed', cancelError); }
          }
          restored = session.commandsPlayed.length > 0 || session.snapshot.transport.headPointId !== session.snapshot.transport.rootPointId;
          // A save can also carry a committed point whose narration never
          // became ready (model crash/failed gate). The kernel then blocks a
          // new advance (narration_pending), so the next submit is refused.
          // Drive the narration pipeline once at load to finish that point.
          const savedHead = session.snapshot.transport.headPointId;
          const savedNarration = session.snapshot.transport.narrations[savedHead];
          if (savedNarration && savedNarration.status !== 'ready' && session.snapshot.transport.advance == null) {
            setStage('正在补写上一回合的正文…');
            finishSavedNarration = true;
          }
        } catch (openError) {
          if (openError instanceof SessionLeaseHeldError) {
            // __worldLease already carries holder/expiry/attempts (set by the
            // helper on each retry). The save is not corrupt; a page from a
            // previous run may still be alive and renewing the lease.
            // The save is fine and another writer owns the lease (a second tab,
            // or the page that was just reloaded and has not released yet).
            // Offer a retry/takeover; never touch the record.
            leaseWorldRef.current = world.worldId;
            setLeaseBlocked(true);
            setPhase('error');
            setError('加载失败：另一个标签页（或刚刚关闭的页面）仍持有存档写入权。存档没有被改动，可以重试，或在这个标签页接管。');
            return;
          }
          console.error('[world-local] saved progress could not be opened', openError);
          const record = await store.load(world.worldId).catch(() => null);
          let archived = false;
          if (record) {
            try {
              await store.backupLegacy({
                key: `corrupt:${world.worldId}:${Date.now()}`,
                sourceKey: `progress:${world.worldId}`,
                raw: JSON.stringify(record.snapshot),
                capturedAtEpochMilli: Date.now(),
              });
              archived = true;
            } catch (archiveError) {
              console.error('[world-local] failed to archive the corrupt save', archiveError);
            }
          }
          if (!archived) throw openError;
          await store.delete(world.worldId, { force: true });
          setWarning('旧存档无法恢复，已保留原始副本并开始新的一局。');
          session = await LocalGameSession.create(world.template, model, { worldId: world.worldId, storage: store, onCommit: recordCommitEvent, ...(seededRoll ? { roll: seededRoll } : {}), ...(eventsArmEnabled() ? { events: true } : {}) });
          await session.start();
        }
        sessionRef.current = session;
        let restoredCount = 0;
        let committedCount = 0;
        let unfinishedCount = 0;
        if (restored) {
          const history = restoredEntries(session.snapshot);
          setEntries(history);
          restoredCount = history.length;
          // A committed point whose text is an unadopted draft is visible but is
          // not counted as accepted/committed prose.
          committedCount = history.filter((entry) => entry.text.length > 0 && entry.source !== 'draft').length;
          unfinishedCount = history.filter((entry) => entry.unfinished).length;
          if (history.length > 0) console.info('[world-local] restored entries', history.length, 'with text', committedCount, 'unfinished', unfinishedCount);
        }
        // Field semantics for 09: state restoration and history restoration are
        // separate facts. `overallRestored` is only true when both hold and no
        // player input is left half-consumed.
        const hydrated = await session.state();
        const context = await session.transport.execute('get_context', {}, { worldId: session.worldId });
        (window as unknown as { __worldRestore?: unknown }).__worldRestore = {
          stateRestored: restored,
          // entriesTotal is every submitted turn in the save; entriesRestored is
          // what the page shows for them (committed prose or an explicit
          // unfinished entry). They are compared as player-visible history.
          entriesRestored: restoredCount,
          entriesTotal: session.snapshot.commands.length,
          committedEntries: committedCount,
          unfinishedEntries: unfinishedCount,
          narrationSources: session.snapshot.narrationSources ?? null,
          inputConsumptionRestored: context.world.advance.intentStatus !== 'pending',
          commandsPlayed: session.commandsPlayed,
          headPointId: session.snapshot.transport.headPointId,
          sanity: hydrated.characters[hydrated.protagonistId]?.sanity ?? null,
        };
        // State and history are on screen now. The cold load is the only thing
        // still pending, so the page can be read while it runs and the stop
        // button can cancel it. React StrictMode mounts this effect twice in
        // dev; starting the load after a short gate means the probe mount's
        // cleanup cancels its timer before any model fetch/compile, so only the
        // real mount loads (ready time reflects one round, not two).
        await new Promise<void>((resolve) => {
          const timer = setTimeout(() => { releaseLoadGate = null; resolve(); }, 200);
          releaseLoadGate = () => { clearTimeout(timer); resolve(); };
        });
        releaseLoadGate = null;
        if (!alive) return;
        // Both weights are needed before a turn; loading them one after the
        // other cost 17.8 s + 46.2 s in the 5810 run. Start the narration load
        // together with the semantic one so the page is ready after the slower
        // of the two, not their sum. No turn can start before both are done.
        setMessage(narration
          ? `正在加载本地模型（Qwen3-0.6B + ${narrationKey}）…`
          : '正在加载本地模型（Qwen3-0.6B）…');
        const narrationLoading = narration ? narration.load() : Promise.resolve();
        await semantic.load();
        if (!alive) { await semantic.dispose(); await narrationLoading.catch(() => undefined); return; }
        await narrationLoading;
        if (!alive) { await narration?.dispose(); return; }
        // A submit during the saved point's prose write is refused as
        // narration_blocked; finish that write before the page reports ready.
        if (finishSavedNarration) {
          try {
            await Promise.race([session.start(), new Promise<void>((resolve) => setTimeout(resolve, 60_000))]);
          } catch (narrationError) { console.warn('[world-local] finishing the saved narration failed', narrationError); }
          if (!alive) return;
        }
        // 微型模型的会话要在断网前建好，否则离线回合会退回 LLM
        if (microParam) {
          const models = [
            '/micro/task-heads-int8.onnx', '/micro/task-match-int8.onnx',
            '/micro/judge-heads-int8.onnx', '/micro/behavior-head-int8.onnx', '/micro/movement-head-int8.onnx',
            '/micro/continuation-heads-int8.onnx', '/micro/task-condition-int8.onnx', '/micro/pair-scorer-int8.onnx',
            ...(existenceShadow || semanticDecide ? ['/micro/existence-env-int8.onnx', '/micro/existence-info-int8.onnx'] : []),
            ...(semanticDecide ? ['/micro/extraction-head-int8.onnx'] : []),
          ];
          await Promise.allSettled(models.map((url) => warmMicroSession(url)));
          await getMicroTokenizer().catch(() => undefined);
        }
        await refresh();
        if (!alive) return;
        setPhase('ready');
        setMessage(restored ? '已恢复本地存档，继续上次的进度。' : '本地世界已就绪。');
      } catch (e) {
        // React StrictMode mounts the effect twice in dev: the first cleanup
        // aborts its own cold load, and this catch must not paint that abort
        // over the second, still-progressing load.
        if (!alive) return;
        console.error(e);
        setPhase('error');
        if (e instanceof Error && e.message === 'storage_timeout') {
          setError('读取本地存档超时：可能有其他标签页正占用这份存档。请关掉其他 /world-local 标签页后刷新重试。');
          return;
        }
        setError(e instanceof Error ? `${e.name}: ${e.message}` : String(e));
      }
    })();
    return () => {
      alive = false;
      releaseLoadGate?.();
      clearInterval(ticker);
      // A SPA route change unmounts this page; both workers must exit here
      // instead of living until the tab closes. Best effort, then log counters.
      const engines = [semanticRef.current, narrationRef.current];
      semanticRef.current = null;
      narrationRef.current = null;
      // Read the counters before dispose clears the port's engine; the log then
      // shows whether every created worker exited (no leak on route change).
      const before = engines.map((engine, index) => ({ index, runtime: engine?.runtime?.() ?? null }));
      void Promise.allSettled(engines.map((engine) => engine?.dispose())).then(() => {
        for (const entry of before) console.info('[world-local] worker counters before dispose', entry.index, JSON.stringify(entry.runtime));
      });
    };
  }, [refresh]);

  // Flush the queued save when the tab is hidden or closed, so a refresh after
  // the last write does not lose a settled point.
  useEffect(() => {
    const flush = () => { void sessionRef.current?.flushPersistence().catch(() => undefined); };
    // A real unload closes the session: it flushes the last settled point and
    // releases the writer lease immediately, so a reload does not have to wait
    // for the 30 s lease to expire. A bfcache freeze keeps the session alive.
    const onPageHide = (event: PageTransitionEvent) => {
      const session = sessionRef.current;
      if (!session) return;
      if (event.persisted) { void session.flushPersistence().catch(() => undefined); return; }
      void session.close().catch(() => undefined);
    };
    const onVisibility = () => {
      if (document.visibilityState === 'hidden') {
        flush();
        // Free the GGUF workers only when no turn is in flight; the next turn
        // (or visibility) reloads them. Mid-turn tab switches keep the worker.
        if (!busyRef.current) {
          void semanticRef.current?.release?.();
          void narrationRef.current?.release?.();
        }
        return;
      }
      void semanticRef.current?.load().catch(() => undefined);
      void narrationRef.current?.load().catch(() => undefined);
    };
    window.addEventListener('pagehide', onPageHide);
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      window.removeEventListener('pagehide', onPageHide);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, []);

  /** Explicit takeover after a "another tab owns this save" stop. The chosen
   * holder id is stored so the reload opens as that holder. */
  const takeOverLease = useCallback(async () => {
    const store = storeRef.current;
    const worldId = leaseWorldRef.current;
    if (!store || !worldId) return;
    const holderId = `session_takeover_${Date.now().toString(36)}`;
    try {
      sessionStorage.setItem(LEASE_TAKEOVER_KEY, holderId);
      await store.takeoverLease(worldId, holderId);
      window.location.reload();
    } catch (e) {
      setError(e instanceof Error ? `${e.name}: ${e.message}` : String(e));
    }
  }, []);

  const submit = useCallback(async () => {
    const session = sessionRef.current;
    const text = input.trim();
    if (!session || !text || busy) {
      console.info('[world-local submit-guard]', JSON.stringify({ hasSession: Boolean(session), hasText: Boolean(text), busy }));
      return;
    }
    setBusy(true); setError(null); setWarning(null); setPhase('thinking');
    const globals = globalThis as unknown as { __worldTurnStartedAt?: number; __worldFirstTextAt?: number };
    globals.__worldTurnStartedAt = Date.now();
    globals.__worldFirstTextAt = undefined;
    const key = Date.now();
    const submittedAt = performance.now();
    submittedAtRef.current = submittedAt;
    const engines = [engineCounters('semantic', semanticRef.current), engineCounters('narration', narrationRef.current)]
      .filter((entry): entry is NonNullable<typeof entry> => entry != null);
    commitEventsRef.current = [];
    const record: WorldTurnRecord = {
      index: ((window as unknown as { __worldTurns?: WorldTurnRecord[] }).__worldTurns?.length ?? 0) + 1,
      input: text, acceptedMs: null, draftMs: null, programMs: null, mixedMs: null, cancelled: false, source: null,
      modelId: narrationRef.current?.info.modelId ?? semanticRef.current?.info.modelId ?? null,
      narrationModel: narrationArm.current.candidate === 'rules'
        ? 'rules'
        : narrationArm.current.model ?? DEFAULT_NARRATION_MODEL,
      promptShape: narrationArm.current.shape ?? (narrationArm.current.mode === 'scene' ? 'prose-facts' : null),
      engines,
      clocks: {
        inputAtMs: 0, inputAt: new Date().toISOString(),
        pointCommittedAtMs: null, narrationStartedAtMs: null, firstReadableAtMs: null, firstReadableSource: null, firstAcceptedAtMs: null,
      },
    };
    turnRecordRef.current = record;
    const w = window as unknown as { __worldTurns?: WorldTurnRecord[] };
    (w.__worldTurns ??= []).push(record);
    setEntries((list) => [...list, { key, input: text, text: '', note: null, ms: null, draftMs: null, acceptedMs: null, programMs: null, mixedMs: null }]);
    setMessage('正在判断行动、结算并写正文…');
    setInput('');
    modelRef.current?.beginTurn();
    // The settlement side keeps its own per-submission ledger (which stages
    // ran, model calls, milliseconds). It is evidence, not page text.
    modelRef.current?.beginSubmission(text);
    deadlineHitRef.current = false;
    if (turnDeadlineRef.current) clearTimeout(turnDeadlineRef.current);
    turnDeadlineRef.current = setTimeout(() => {
      deadlineHitRef.current = true;
      console.info('[world-local] 295 s turn deadline: stopping automatic follow-up work');
      setMessage('本轮已到 295 秒时限：已停止后续自动推进；已结算的状态和已写出的正文都保留。');
      setStage('');
      // A cancel alone waits for the in-flight model call (up to its own
      // timeout). Abort the engines first so the round closes inside 300 s.
      modelRef.current?.abortTurn();
      for (const engine of [semanticRef.current, narrationRef.current]) {
        const typed = engine as unknown as { cancelActive?: () => number } | null;
        try { typed?.cancelActive?.(); } catch { /* best effort */ }
      }
      void session.cancel('turn_deadline').catch((error) => console.warn('[world-local] deadline cancel failed', error));
    }, 295_000);
    save(session.snapshot);
    const commandsAtStart = session.commandsPlayed;
    const playerPointsAtStart = Object.values(session.snapshot.transport.points ?? {}).filter((point) => point.trigger === 'player').length;
    try {
      const status = await session.submit(text);
      console.info('[world-local] turn status', status);
      // A fix_request stop can leave the advance open; the next submit is then
      // refused as turn_in_progress forever (G3 run: turn 2 waited 330 s). A
      // paused stop is not a failure: its frozen work must survive.
      if (status.kind === 'stop' && status.reason !== 'paused' && session.snapshot.transport.advance) {
        try {
          await Promise.race([session.cancel('turn_failed'), new Promise((resolve) => setTimeout(resolve, 15_000))]);
        } catch (cancelError) { console.warn('[world-local] cancel after stopped turn failed', cancelError); }
        if (session.snapshot.transport.advance) {
          try {
            await Promise.race([session.start(), new Promise((resolve) => setTimeout(resolve, 60_000))]);
          } catch (finishError) { console.warn('[world-local] finishing narration after stopped turn failed', finishError); }
          try {
            await Promise.race([session.cancel('turn_failed'), new Promise((resolve) => setTimeout(resolve, 15_000))]);
          } catch (cancelError) { console.warn('[world-local] second cancel after stopped turn failed', cancelError); }
        }
      }
      await refresh();
      if (status.kind === 'stop' && status.reason === 'turn_in_progress') {
        // The previous turn is still settling; this input was not consumed.
        // Drop its placeholder and hand the text back instead of leaving an
        // empty "…" turn in the history.
        console.info('[world-local recovery]', JSON.stringify({
          turnInProgress: true, advance: Boolean(session.snapshot.transport.advance), busy: session.busy,
        }));
        setEntries((list) => list.filter((entry) => entry.key !== key));
        setInput(text);
        setMessage('上一回合还在结算，等它结束再提交这一句。');
        setPhase('ready');
        return;
      }
      if (status.kind === 'stop') setMessage(status.reason === 'paused'
        ? '当前已暂停；点“继续”完成本回合后再提交这一句。'
        : `本轮停止：${status.reason}`);
      // A stop that committed nothing must not leave an empty turn behind. The
      // kernel can refuse a submit while the previous point's narration is still
      // being finished (narration_pending / cache_missing); finish that work,
      // then give the sentence back to the player.
      const committedNow = Object.values(session.snapshot.transport.points ?? {}).filter((point) => point.trigger === 'player').length;
      if (status.kind === 'stop' && committedNow === playerPointsAtStart) {
        // A stop that committed no player point must not leave an empty turn.
        // If the model did write prose for a committed automatic point, that
        // prose stays on screen: a later stop never erases what was shown.
        setEntries((list) => list.filter((entry) => entry.key !== key
          || Boolean(entry.text.trim())
          || Boolean(entry.points?.some((part) => part.text.trim()))));
        setInput((current) => current || text);
        if (/narration|gate/i.test(status.reason)) {
          setMessage('上一回合的正文还没写完；正在补写，完成后可以再提交这一句。');
          void session.start().catch((narrationError) => console.warn('[world-local] finishing narration after a blocked submit failed', narrationError));
        }
      }
      // A command that produced neither a committed point nor prose is a
      // placeholder, whatever the stop reason. Drop it and give the sentence
      // back instead of leaving an empty turn that looks like a failure.
      setEntries((list) => {
        const mine = list.find((entry) => entry.key === key);
        const hasProse = Boolean(mine?.text.trim()) || Boolean(mine?.points?.some((part) => part.text.trim()));
        if (!mine || hasProse || mine.failed || mine.cancelled || mine.restored) return list;
        if (committedNow > playerPointsAtStart) return list;
        setInput((current) => current || text);
        return list.filter((entry) => entry.key !== key);
      });
      if (status.kind === 'stop' && status.reason === 'progress_conflict') {
        // The stored record was written by another writer/session. Play cannot
        // continue on a record whose revision the session does not own; the
        // honest recovery is an explicit reset (archives/deletes via reset()),
        // not silently playing on a diverged save.
        setError('本地存档被另一处写入过，本回合没有结算。请点右上角“重新开始”清掉这份存档（或回到原来的标签页继续）。');
      }
      setMessage(deadlineHitRef.current
        ? '本轮已到 295 秒时限：已停止后续自动推进；已结算的状态和已有文本都保留（未通过校验的文本会标明）。可以继续下一步行动。'
        : status.kind === 'stop' && status.reason === 'world_complete' ? '本轮已交还，继续输入下一步行动。' : status.kind === 'stop' ? `本轮停止：${status.reason}` : '本轮完成。');
    } catch (e) {
      console.error(e);
      const raw = e instanceof Error ? `${e.name}: ${e.message}` : String(e);
      // The failure may come from a later automatic round after the player's
      // point committed. Refresh from the save first, so the committed view,
      // history count and entries are what the snapshot actually holds instead
      // of the pre-commit state the submit closure saw.
      try { await refresh(); } catch (refreshError) { console.warn('[world-local] refresh after failure failed', refreshError); }
      // Evidence for a recovery that did not land: the next run can tell a
      // refused cancel from a refused narration from a stale running promise.
      const recovery: {
        advanceBefore: boolean; cancels: unknown[]; starts: unknown[];
        advanceAfterCancel?: boolean; advanceAfterStart?: boolean; advanceAfter?: boolean;
      } = {
        advanceBefore: Boolean(session.snapshot.transport.advance),
        cancels: [], starts: [],
      };
      // A failed continuation can leave the advance open. Without this the
      // next submit is refused as turn_in_progress and the player waits with no
      // entry (3-turn d101 turn 2). Cancel it, then read the record again.
      if (session.snapshot.transport.advance) {
        try {
          recovery.cancels.push(await Promise.race([
            session.cancel('turn_failed'),
            new Promise((resolve) => setTimeout(resolve, 15_000)),
          ]));
        } catch (cancelError) { console.warn('[world-local] cancel after failure failed', cancelError); }
        recovery.advanceAfterCancel = Boolean(session.snapshot.transport.advance);
        // The cancel is refused while the head point's narration is still
        // pending (checkHeadReady). A failed round can have committed a point
        // whose narration never ran, which leaves every later submit refused
        // as turn_in_progress (the 10-turn run's turns 5-10). Finish the head
        // narration, then cancel again; its prose is kept.
        if (session.snapshot.transport.advance) {
          try {
            recovery.starts.push(await Promise.race([
              session.start(),
              new Promise((resolve) => setTimeout(resolve, 60_000)),
            ]));
          } catch (finishError) { console.warn('[world-local] finishing narration after failure failed', finishError); }
          recovery.advanceAfterStart = Boolean(session.snapshot.transport.advance);
          try {
            recovery.cancels.push(await Promise.race([
              session.cancel('turn_failed'),
              new Promise((resolve) => setTimeout(resolve, 15_000)),
            ]));
          } catch (cancelError) { console.warn('[world-local] second cancel after failure failed', cancelError); }
        }
        try { await refresh(); } catch (refreshError) { console.warn('[world-local] refresh after cancel failed', refreshError); }
      }
      recovery.advanceAfter = Boolean(session.snapshot.transport.advance);
      console.info('[world-local recovery]', JSON.stringify(recovery));
      setEntries((list) => {
        const rebuilt = restoredEntries(session.snapshot);
        return rebuilt.length > list.length ? rebuilt : list;
      });
      // A submit can fail after its point was already committed: the player's
      // round settles and narrates, then an automatic follow-up round fails.
      // That committed prose must stay visible; wiping it and calling the whole
      // turn failed would hide a real state change.
      const committedPoints = Object.values(session.snapshot.transport.points ?? {}).filter((point) => point.trigger === 'player').length;
      const committed = committedPoints > playerPointsAtStart;
      if (committed) {
        setMessage('本轮已完成；后续自动回合没有结算，可以继续输入下一步行动。');
        setEntries((list) => updateLast(list, (entry) => ({
          ...entry,
          note: entry.note ?? '这一回合已结算并写入正文；随后系统自动推进的回合没有完成，状态仍以已结算部分为准。',
        })));
        setPhase('ready');
        setError(null);
        return;
      }
      // Settlement failures are typed (`settlement_failed:<task>:<reason>`) and
      // mean no point was committed; show a recoverable sentence instead of a
      // raw Error while keeping the technical detail in the console.
      const message = /settlement_failed/u.test(raw)
        ? '这一回合的结算没有完成，之前的历史和已结算状态都保留着。可以再试一次或换一句行动。'
        : raw;
      setError(message);
      setPhase('error');
      // The turn is over. Say so in the same words a completed turn uses, so
      // the player (and an automated reader) never waits on a turn that already
      // stopped with a settlement failure.
      setMessage('本轮停止：结算没有完成，可以重试。');
      // A failed turn is not a paragraph. Label the entry, never show "…" as
      // story text; if nothing was committed, give the sentence back so the
      // player can decide whether to retry.
      setEntries((list) => updateLast(list, (entry) => entry.acceptedMs == null
        ? { ...entry, text: '', failed: true, note: `本回合没有完成：${message}` }
        : entry));
      // Nothing was committed, so the player's sentence was not consumed: give
      // it back even when a command slot was recorded, otherwise the input is
      // empty and the 行动 button stays disabled (09 73f3 t3).
      setInput(text);
    } finally {
      const live = turnRecordRef.current;
      if (live) {
        live.engines = [engineCounters('semantic', semanticRef.current), engineCounters('narration', narrationRef.current)]
          .filter((entry): entry is NonNullable<typeof entry> => entry != null);
        live.gpu = (window as unknown as { __worldGpu?: Record<string, unknown> }).__worldGpu ?? null;
        live.modelId = narrationRef.current?.info.modelId ?? semanticRef.current?.info.modelId ?? live.modelId;
        live.generations = [lastGeneration('semantic'), lastGeneration('narration')]
          .filter((note): note is GenerationNote => note != null);
      }
      if (turnDeadlineRef.current) { clearTimeout(turnDeadlineRef.current); turnDeadlineRef.current = null; }
      const submission = modelRef.current?.endSubmission() ?? null;
      if (submission && turnRecordRef.current) turnRecordRef.current.submission = submission;
      if (submission) {
        console.info('[world-local submission]', JSON.stringify({
          input: submission.inputText,
          ms: Math.round((submission.endedAtMs ?? 0) - submission.startedAtMs),
          resultsCalls: submission.resultsCalls,
          updatesCalls: submission.updatesCalls,
          continuationCalls: submission.continuationCalls,
          decision: submission.continuationDecision,
          stops: submission.stops,
          stageMs: submission.calls.map((call) => ({ task: call.task, key: call.key, stageMs: call.stageMs ?? null })),
        }));
        (submission as unknown as { commits?: unknown }).commits = commitEventsRef.current.map((event) => ({
          phase: event.phase,
          ...(event.phase === 'attempt' ? { groups: summarizeCommit(event.request) } : {}),
          ...(event.phase === 'committed' ? { error: event.error ? String((event.error as { message?: unknown }).message ?? event.error) : null } : {}),
        }));
        (window as unknown as { __worldSubmission?: unknown }).__worldSubmission = submission;
      }
      // Every exit from a submission clears the turn state, including an early
      // return for turn_in_progress; otherwise the page keeps painting a stage
      // that no longer exists while the harness waits for done.
      setStage('');
      setBusy(false);
      // The streaming phase is only cleared by a successful refresh; a turn
      // that ended on the deadline or a failed cancel kept painting
      // “正在写正文…” forever, so the player and the acceptance driver never
      // saw the turn end. Every submission exit leaves the computing phases.
      setPhase((current) => (current === 'streaming' || current === 'thinking' ? 'ready' : current));
      console.info('[world-local submit-finally]', JSON.stringify({ turn: turnRecordRef.current?.index ?? null }));
      // A turn stopped by the deadline or by a failure never reaches refresh(),
      // so the "已行动" counter kept the previous value even though the command
      // was consumed and its point committed (run 09-overlap-move-9QTZ: prose
      // on screen, counter 0). The command list is the durable record.
      if (sessionRef.current) setHistory(sessionRef.current.commandsPlayed);
    }
  }, [busy, input, refresh, save]);

  const cancelTurn = useCallback(async () => {
    const session = sessionRef.current;
    // During the cold load there is no session yet, but the stop button must
    // still cancel the model load. The device work is stopped either way.
    setMessage(session ? '正在取消本轮…' : '正在取消加载…');
    // A committed point whose prose is still being written cannot be cancelled
    // yet: the transport refuses to conclude a round while the head narration
    // is pending (checkHeadReady). Aborting that generation would leave the
    // point pending forever and the turn open, so in that state only the
    // settlement engine is stopped; the prose is allowed to finish, then the
    // round is cancelled. The text is the model's own, kept as written.
    const record = session?.snapshot.transport;
    const headEntry = record ? record.narrations[record.headPointId] : undefined;
    const waitingForProse = Boolean(record?.advance) && headEntry?.status === 'pending';
    // Stop the device work first (including a cold load), then let the
    // controller conclude the round. The cancel gate discards any answer that
    // still arrives; the engine stays usable for the next turn.
    if (!waitingForProse) modelRef.current?.abortTurn();
    for (const engine of [semanticRef.current, ...(waitingForProse ? [] : [narrationRef.current])]) {
      const typed = engine as unknown as { cancelActive?: () => number } | null;
      try { typed?.cancelActive?.(); } catch { /* best effort: signal already aborts */ }
    }
    // A cancelled draft is not a committed turn: keep the text visible for
    // diagnosis but label it and drop any accepted timing.
    setEntries((list) => updateLast(list, (entry) => {
      const live = turnRecordRef.current;
      if (live && live.acceptedMs == null) live.cancelled = true;
      return entry.acceptedMs == null && entry.text
      ? { ...entry, cancelled: true, ms: null, note: entry.note ?? '本轮已取消，正文未完成。' }
      : entry;
    }));
    if (!session) {
      // No round exists yet: nothing to conclude. The load is aborted; a reload
      // is the only honest next step because this page has no retry wiring yet.
      setPhase('error');
      setError('加载已取消。刷新页面可以重新开始。');
      setLoadSeconds(0);
      return;
    }
    try {
      const status = await session.cancel('player_cancelled');
      console.info('[world-local] cancel status', status);
      await refresh();
      // A cancelled turn with no prose is a placeholder, not a paragraph.
      setEntries((list) => list.filter((entry) => entry.text.trim()
        || (entry.points ?? []).some((part) => part.text.trim())
        || entry.failed || entry.restored));
      setMessage('本轮已取消。可以重新输入行动。');
    } catch (e) {
      // The one refusal that is not an error: the head point's prose was still
      // being written when cancel was asked. Wait for that text (it belongs to
      // the point the player already saw settle), then cancel again.
      const stillOpen = Boolean(session.snapshot.transport.advance);
      const headStatus = (() => {
        const now = session.snapshot.transport;
        return now.narrations[now.headPointId]?.status;
      })();
      if (stillOpen && headStatus === 'pending') {
        const deadline = performance.now() + 90_000;
        while (performance.now() < deadline) {
          await new Promise((resolve) => setTimeout(resolve, 1_000));
          const now = session.snapshot.transport;
          if (!now.advance) break;
          // ready or failed: both end the wait. A failed text is labelled by the
          // turn status; it is never replaced with program prose.
          if (now.narrations[now.headPointId]?.status !== 'pending') break;
        }
        try {
          await session.cancel('player_cancelled');
          await refresh();
          setMessage('本轮已取消。已经写出的正文保留。');
        } catch (second) {
          console.error(second);
          setError(second instanceof Error ? `${second.name}: ${second.message}` : String(second));
        }
      } else {
        console.error(e);
        setError(e instanceof Error ? `${e.name}: ${e.message}` : String(e));
      }
    } finally {
      setPhase('ready');
      setBusy(false);
    }
  }, [refresh]);

  /** Pause keeps the frozen work and dice; resume continues the same round. */
  const togglePause = useCallback(async () => {
    const session = sessionRef.current;
    if (!session) return;
    try {
      const status = paused ? await session.resume() : await session.pause();
      setPaused(Boolean(session.snapshot.transport.control.paused));
      setMessage(status.kind === 'stop' ? `本轮停止：${status.reason}` : paused ? '已继续。' : '已暂停；冻结的行动与骰点会保留。');
      // A resume can commit the rest of the frozen turn; the side view must
      // show the settled state, not the pre-pause snapshot.
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? `${e.name}: ${e.message}` : String(e));
    }
  }, [paused, refresh]);

  /** Delete and regenerate one committed point's narration from the committed
   * record only; a later refresh rebuilds the reading column from the snapshot. */
  const regenerateNarration = useCallback(async (pointId?: string) => {
    const session = sessionRef.current;
    if (!session) return;
    try {
      await session.regenerateNarration(pointId);
      const w = window as unknown as { __worldRegenerations?: number };
      w.__worldRegenerations = (w.__worldRegenerations ?? 0) + 1;
      await refresh();
      setEntries(restoredEntries(session.snapshot));
    } catch (e) {
      setError(e instanceof Error ? `${e.name}: ${e.message}` : String(e));
    }
  }, [refresh]);

  const reset = useCallback(async () => {
    if (!confirm('清除本地存档并重新开始？')) return;
    const session = sessionRef.current;
    const store = storeRef.current;
    try {
      await session?.flushPersistence();
      if (store) await store.delete(session?.worldId ?? '', { force: true, sessionId: session?.sessionIdUsed });
    } catch (e) {
      console.warn('[world-local] could not delete the stored progress', e);
    }
    try { localStorage.removeItem(SAVE_KEY); } catch { /* ignored */ }
    window.location.reload();
  }, []);

  const lastEntry = entries[entries.length - 1] ?? null;
  const narrationState: NarrationState = lastEntry
    ? {
        phase: lastEntry.failed || lastEntry.cancelled || lastEntry.unfinished
          ? 'failed'
          : lastEntry.text.trim() && (lastEntry.acceptedMs != null || lastEntry.restored)
            ? 'accepted'
            : lastEntry.text.trim() ? 'streaming' : phase === 'thinking' || phase === 'streaming' ? 'streaming' : 'idle',
        text: lastEntry.text,
        pointId: sessionRef.current?.snapshot.transport.headPointId ?? null,
        elapsedMs: lastEntry.acceptedMs ?? lastEntry.draftMs ?? null,
        failureReason: lastEntry.failed || lastEntry.cancelled || lastEntry.unfinished ? lastEntry.note : null,
        previousText: entries[entries.length - 2]?.text ?? null,
      }
    : { phase: 'idle', text: '', pointId: null };

  return (
    <main className={styles.page} data-scene={view?.place === '西侧服务巷' ? 'campus-service-alley' : undefined}>
      <PhoneEvidencePanel />
      <header className={styles.header}>
        <div className={styles.brandGroup}>
          <div className={styles.brand} aria-label="Jity">Jity <span>LOCAL NARRATIVE CONSOLE</span></div>
          <h1 className={styles.title}>{worldTitle}</h1>
          <div className={styles.subtitle}>全部在浏览器本地运行 · 服务器只负责存档</div>
        </div>
        <div className={styles.headerActions}>
          <button onClick={() => void regenerateNarration()} disabled={busy || phase === 'loading'}
            className={`${styles.ghostButton} ${styles.headerButton}`}>{'重新生成当前正文'}</button>
          <button onClick={() => void togglePause()} disabled={!view || phase === 'loading'}
            className={`${styles.ghostButton} ${styles.headerButton}`}>{paused ? '继续' : '暂停'}</button>
          <button onClick={reset} className={`${styles.ghostButton} ${styles.headerButton}`}>{'重新开始'}</button>
        </div>
      </header>

      <section className={styles.layout}>
        <div className={styles.story}>
          <div className={styles.storyScroll} ref={storyScrollRef} onScroll={(event) => {
            const el = event.currentTarget;
            followStoryRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
          }}>
            {(busy || lastEntry?.failed) && (
              <NarrationView state={narrationState} onRegenerate={() => void regenerateNarration()}
                regenerateDisabledReason={busy || phase === 'loading' ? '结算或加载中，稍后再试' : null} />
            )}
            <div className={styles.card}>
              <div className={styles.statusRow}>
                <span>{view?.time ?? '—'} · {view?.place ?? '—'}</span>
                <span>
                  {phase === 'thinking'
                    ? `${stage ? `结算中：${stage}` : '结算中…'}${busy ? ` · 已等待 ${Math.round((performance.now() - submittedAtRef.current) / 1000)}s · 语义 ${turnRecordRef.current?.semanticPrompts?.length ?? 0} 次 · 微模型 ${turnRecordRef.current?.microStats?.length ?? 0} 行` : ''}`
                    : phase === 'streaming'
                      ? `正在写正文…${busy ? ` · 已等待 ${Math.round((performance.now() - submittedAtRef.current) / 1000)}s` : ''}`
                      : phase === 'loading' ? `${message} · 已等待 ${loadSeconds}s` : message}
                  {busy && <button onClick={() => void cancelTurn()} className={`${styles.ghostButton} ${styles.inlineButton}`}>{'取消本轮'}</button>}
                  {phase === 'loading' && <button onClick={() => void cancelTurn()} className={`${styles.ghostButton} ${styles.inlineButton}`}>{'取消加载'}</button>}
                </span>
              </div>
              <div className={styles.entries}>
                {entries.length === 0 && <div className={styles.empty}>{phase === 'loading' ? `正在加载本地模型，第一次会久一些（已等待 ${loadSeconds}s，上限 600s）。` : '等待输入…'}</div>}
                {entries.map((entry) => (
                  <article key={entry.key} className={styles.entry}>
                    <div className={styles.entryMeta}>
                      你：{entry.input}
                      {entry.acceptedMs != null ? ` · 正文完成 ${(entry.acceptedMs / 1000).toFixed(1)}s（原样显示，未经核对）` : ''}
                      {entry.draftMs != null ? ` · 正文出现 ${(entry.draftMs / 1000).toFixed(1)}s` : ''}
                      {entry.acceptedMs == null && entry.programMs != null ? ` · 旧存档：程序成文 ${(entry.programMs / 1000).toFixed(1)}s` : ''}
                      {entry.acceptedMs == null && entry.mixedMs != null ? ` · 旧存档：模型+程序句 ${(entry.mixedMs / 1000).toFixed(1)}s` : ''}
                      {entry.acceptedMs == null && entry.programMs == null && entry.draftMs != null ? ` · 草稿 ${(entry.draftMs / 1000).toFixed(1)}s（未核对）` : ''}
                    </div>
                    {entry.points && entry.points.length > 0 ? (
                      <div className={styles.points}>
                        {entry.points.filter((part) => !isBookkeepingText(part.text)).map((part) => (
                          <div key={part.pointId}>
                            <div className={styles.partText}>{part.text}</div>
                            <div className={`${styles.partSource} ${part.source === 'model' ? styles.partSourceModel : styles.partSourceLegacy}`}>
                              {part.source === 'model' ? '模型正文（原样显示，未做内容核对）'
                                : part.source === 'program' ? '旧存档：程序按已结算事实成文'
                                  : part.source === 'mixed' ? '旧存档：模型句与程序句混合'
                                    : part.source === 'draft' ? '旧存档：未通过旧检查的草稿'
                                      : '来源未记录'}
                            </div>
                            {part.segments && part.segments.length > 1 ? (
                              <div className={styles.segments}>
                                {part.segments.map((segment) => (
                                  <span key={segment.id} className={styles.segment}>
                                    {segment.kind}:{segment.source === 'model' ? '模型' : segment.source === 'draft' ? '旧草稿' : segment.source === 'program' ? '旧程序' : segment.source}
                                  </span>
                                ))}
                              </div>
                            ) : null}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className={styles.partText}>{entry.text || (entry.failed || entry.cancelled || entry.restored ? '' : '…')}</div>
                    )}
                    {entry.failed && <div className={styles.failed}>{entry.note ?? '本回合没有完成。'}</div>}
                    {entry.cancelled && <div className={styles.failed}>本轮已取消，上方文字不计入正文。</div>}
                    {entry.note && <div className={styles.note}>{entry.note}</div>}
                  </article>
                ))}
              </div>
            </div>

            {leaseBlocked && <div className={styles.notice}>
              存档没有被改动。另一个标签页（或刚关闭的页面）还持有写入权。
              <button onClick={() => window.location.reload()} className={`${styles.ghostButton} ${styles.inlineButtonWide}`}>{'重试'}</button>
              <button onClick={() => void takeOverLease()} className={`${styles.ghostButton} ${styles.inlineButtonTight}`}>{'在这个标签页接管'}</button>
            </div>}
            {durable === false && <div className={styles.notice}>这个浏览器没有可用的本地数据库，本局进度只保存在内存里，刷新会丢。</div>}
            {warning && <div className={`${styles.notice} ${styles.noticeWrap}`}>{warning}</div>}
            {isolationWarning && <div className={`${styles.notice} ${styles.noticeError} ${styles.noticeWrap}`}>{isolationWarning}</div>}
            {error && <div className={`${styles.notice} ${styles.noticeError} ${styles.noticeWrap}`}>{error}</div>}

          </div>

          <div className={styles.composer}>
            <label className={styles.composerLabel} htmlFor="world-player-action">你的行动</label>
            <div className={styles.composerControls}>
              <textarea id="world-player-action" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { followStoryRef.current = true; void submit(); } }} rows={3}
                placeholder="输入你要做的事，例如：我沿着车道向西回廊快走，贴着墙，注意听枪声。"
                className={styles.input} />
              <button onClick={() => { followStoryRef.current = true; void submit(); }} disabled={busy || phase === 'loading' || !input.trim()}
                className={`${styles.submit} ${busy || phase === 'loading' ? styles.submitBusy : styles.submitReady}`}>
                {busy ? '结算中…' : '行动'}
              </button>
            </div>
            <div className={styles.composerRow}>
              <span className={styles.hint}>Ctrl/⌘ + Enter 提交 · 模型只读取已结算状态</span>
            </div>
          </div>
        </div>

        <aside className={styles.side}>
          <div className={styles.contextTitle}>Context Memory <span>世界状态</span></div>
          <div className={styles.sideCard}>
            <div className={styles.sideTitle}>{view?.name ?? '路明非'}</div>
            <div>精神值：{view?.sanity ?? '—'}</div>
            <div className={styles.sideRow}>地点：{view?.place ?? '—'}</div>
            <div className={styles.sideLabelSpaced}>在附近</div>
            <div className={styles.sideRow}>{view?.visible.length ? view.visible.join('、') : '没有别人'}</div>
            <div className={styles.sideLabelSpaced}>当前任务</div>
            <ul className={styles.taskList}>
              {(view?.tasks ?? []).map((task, index) => <li key={index} data-done={task.done ? 'true' : 'false'} className={task.done ? styles.taskDone : undefined}>{task.goal}</li>)}
            </ul>
          </div>
          <div className={`${styles.sideCard} ${styles.sideCardSpaced}`}>
            <HistoryPanel
              entries={historyEntries}
              headPointId={sessionRef.current?.snapshot.transport.headPointId ?? null}
              selectedPointId={selectedPointId}
              onSelect={(pointId) => setSelectedPointId(pointId)}
              onRegenerate={(pointId) => void regenerateNarration(pointId)}
              regenerateDisabledReason={busy || phase === 'loading' ? '结算或加载中，稍后再试' : null}
            />
            {selectedPointId && (() => {
              const record = sessionRef.current?.snapshot.transport;
              const narration = record?.narrations[selectedPointId];
              const point = record?.points[selectedPointId];
              return (
                <div className={styles.sideMutedSpaced}>
                  选中点 {point?.sequence ?? '—'} · 正文状态 {narration?.status ?? 'missing'}
                  {narration?.status === 'ready' && narration.text ? `：${narration.text.slice(0, 120)}…` : ''}
                  {' '}（只读，不改当前进度）
                </div>
              );
            })()}
          </div>
          <div className={`${styles.sideCard} ${styles.sideCardSpaced}`}>
            <div className={styles.sideTitle}>本地存档</div>
            <div className={styles.sideMuted}>每次完整结算后写入浏览器 IndexedDB；刷新页面会恢复。中途刷新会回到上一次完整结算。</div>
            <div className={styles.sideMutedSpaced}>已行动：{history.length} 次</div>
          </div>
          <div className={`${styles.sideCard} ${styles.sideCardSpaced}`}>
            <ProgressStatus
              online={online}
              save={{
                state: saveStatus.state,
                savedAtLabel: saveStatus.savedAtLabel ?? null,
                detail: durable === false ? '浏览器没有 IndexedDB：进度只保存在内存里，刷新会丢失。' : null,
                error: saveStatus.error ?? null,
                onRetry: saveStatus.state === 'failed' ? () => void refresh() : undefined,
              }}
              sync={syncRef.current ? {
                state: syncState ?? 'local-only',
                onSync: () => void syncRef.current?.flush().then((result) => {
                  if (result.conflictList.length) setSyncConflict(result.conflictList[0]);
                  setSyncState(result.conflicts > 0 ? 'conflict' : result.offline || result.remaining > 0 ? 'offline' : 'synced');
                }),
              } : null}
            />
            {syncConflict && (
              <div className={styles.sideMutedSpaced}>
                <div>另一台设备也保存了：远端与本地已分叉，请选择保留哪一支。</div>
                <div>远端 {syncConflict.remote.headSnapshotId ?? '—'} · 分支 {syncConflict.branches.join('、') || '—'}</div>
                <button className={styles.ghostButton} onClick={() => void chooseSync('keep-remote')}>保留远端</button>{' '}
                <button className={styles.ghostButton} onClick={() => void chooseSync('keep-local-fork')}>保留本地并分叉</button>
              </div>
            )}
          </div>
        </aside>
      </section>
    </main>
  );
}

function updateLast(list: TurnEntry[], update: (entry: TurnEntry) => TurnEntry): TurnEntry[] {
  if (!list.length) return list;
  const copy = list.slice();
  copy[copy.length - 1] = update(copy[copy.length - 1]);
  return copy;
}

/** 规则正文的每个 point 都写完整场景；同一回合内同一句只保留一次。 */
const BOOKKEEPING_TEXT = /^(?:时间到了[^。]*。|.+这边暂时没有新的动静。)$/u;

function isBookkeepingText(text: string): boolean {
  return BOOKKEEPING_TEXT.test(text.trim());
}

function joinPointTexts(points: Array<{ text: string }>): string {
  // 只含时间行的 point 是记分板，不进正文
  return points.map((part) => part.text)
    .filter((text) => text.trim() && !isBookkeepingText(text))
    .join(String.fromCharCode(10, 10));
}


const STAGE_LABEL: Record<string, string> = {
  targets: '判断牵连',
  action: '角色行动',
  reaction: '即时反应',
  results: '结算',
  updates: '状态更新',
  continuation: '继续判断',
  narration: '写正文',
  pointPlan: '安排回合',
};
