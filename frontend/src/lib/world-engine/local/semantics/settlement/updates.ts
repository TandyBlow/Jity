/** Six-stage updates (R09): position -> appearance -> tasks -> subtasks ->
 * personality -> sanity. Later stages read the state after earlier stages were
 * applied. Task and personality scans cover the full registered cast; a
 * personality change is accepted only alongside its sanity recalculation, and
 * no personality change means no sanity write.
 *
 * Split-stage calls (input.stage) return one UpdatesCall; a merged call returns
 * all six UpdatesCall entries in canonical order. This is the exact shape
 * schedule.ts/controller.ts already consume.
 */
import type { Change, EntityDelta, Id, Json, SettlementEvent, WorldState } from '../../../types';
import type { InferenceEngine } from '../../../runtime/engine';
import type { UpdatesCall, UpdatesStage } from '../../../schedule';
import { callJson, JsonCallError, joinedMs, joinedRaw } from './engine-call';
import { filterSubtasksByAccepted, verifyTaskAchievements, type VerifierVerdict } from './task-verifier';
import type { ModelCallEvidence, ItemEffectInput, SanityModelAnswer, SettlementEvidence, SettlementOptions, SettlementOutcome } from './types';
import {
  SETTLEMENT_STAGES, activeChangeIds, activeRecords, allEntityIds, allKnownTaskIds, allTasks,
  appearanceLine, asInteger, asRecord, asString, currentAchieved, errorText,
  isPlaceholderId, isRecord, LocalIdAllocator, maxChangeSequence, movableIds, normalizeChangeText, personalityLine, personalityOwnersAbove,
  positionFromRow, projectStage, referenceError, repeatsText, resolveCharacterId, resolveEntityId, resultFacts, roster, sameChangeText, taskIndex, taskKeyIndex, taskLine, toJson, unwrapIdBrackets,
} from './support';
import { isGlobalFact, projectPoint, type PointProjection } from './projection';
import { PersonalityLedger } from '../../micro/personality-ledger';
import { APPEARANCE_WORDS, FAILURE_WORDS, MOVEMENT_WORDS, matchLocation, readDestinations, type DestinationConflict } from './fact-destinations';
import { readEnvironments } from './fact-environments';
import { cleanEventText } from './events';
import type { SettlementStage } from './support';

interface UpdatesInput {
  groupId: Id | null;
  mode: 'group' | 'time_scan';
  stage: UpdatesStage | null;
  results: Record<Id, string>;
  events: SettlementEvent[];
  workingState: WorldState;
}


/** D-149: structured destination hints from confirmed events. Only events
 * whose action actually occurred carry a destination; the delta stays with
 * the position stage. Text markers remain the compatibility fallback. */
export function eventDestinations(
  state: WorldState, events: SettlementEvent[],
): Map<Id, { containerId: Id; slotId: Id | null }> {
  const map = new Map<Id, { containerId: Id; slotId: Id | null }>();
  const known = (id: Id): boolean => Boolean(
    state.initial.characters[id] ?? state.initial.items[id] ?? state.initial.locations[id]);
  for (const event of events) {
    const destination = event.action.destination;
    if (!destination || event.occurred !== 'yes' || event.goalOutcome !== 'achieved') continue;
    if (!state.characters[destination.entityId] && !state.items[destination.entityId]) continue;
    if (!known(destination.containerId)) continue;
    map.set(destination.entityId, { containerId: destination.containerId, slotId: destination.slotId });
  }
  return map;
}

/** Structured scene stage: facts that carry `去向=` and no appearance cue are
 * applied directly. A movement word without a hint (and without an explicit
 * failure) is uncertain, so the LLM answers instead. */
function programScenePositions(state: WorldState, results: Record<Id, string>, scanned: Id[], events: SettlementEvent[] = []): Array<{ entityId: Id; containerId: Id; slotId: Id | null }> | null {
  const facts = resultFacts(results);
  if (facts.some((fact) => APPEARANCE_WORDS.some((word) => fact.text.includes(word)))) return null;
  const destinationConflicts: DestinationConflict[] = [];
  const structuredHints = eventDestinations(state, events);
  // Event-covered facts skip the text-marker parse (no repeated understanding).
  const covered = new Set(events.filter((event) => event.action.destination).map((event) => event.memberId));
  const hints = readDestinations(
    facts.filter((fact) => !covered.has(fact.memberId)).map((fact) => fact.text), destinationConflicts);
  if (destinationConflicts.length) console.warn(`[world-local conflict] ${JSON.stringify(destinationConflicts)}`);
  for (const [entityId, destination] of structuredHints) {
    const text = hints.get(entityId);
    if (text && (text.containerId !== destination.containerId || (text.slotId ?? null) !== destination.slotId)) {
      console.warn(`[world-local events] destination mismatch ${entityId}: text=${text.containerId} event=${destination.containerId}`);
    }
    hints.set(entityId, destination);
  }
  if (!hints.size) return null;
  const scannedSet = new Set(scanned);
  const rows: Array<{ entityId: Id; containerId: Id; slotId: Id | null }> = [];
  for (const [entityId, destination] of hints) {
    // A hint outside the projection is a movement the position stage would
    // have missed; abstain instead of applying a partial scene.
    if (!scannedSet.has(entityId)) return null;
    const current = state.characters[entityId]?.position ?? state.items[entityId]?.position;
    if (current && current.containerId === destination.containerId && (current.slotId ?? null) === destination.slotId) continue;
    rows.push({ entityId, containerId: destination.containerId, slotId: destination.slotId });
  }
  for (const fact of facts) {
    if (!MOVEMENT_WORDS.some((word) => fact.text.includes(word))) continue;
    // A structured destination on the fact covers it; the entity may be an
    // item (transfer), not the fact's member.
    if (hints.has(fact.memberId) || readDestinations([fact.text]).size > 0) continue;
    if (FAILURE_WORDS.some((word) => fact.text.includes(word))) continue;
    const destination = destinationOfFact(state, fact.text);
    const current = state.characters[fact.memberId]?.position;
    if (destination && current?.containerId === destination.locationId) continue;
    return null;
  }
  return rows.length ? rows : null;
}


/** One small position question per affected entity that owns a settled fact.
 * Entities without a fact are a confirmed no-change; any rejected or missing
 * move returns null so the merged scene call answers instead. */
async function stagePositionLocal(ctx: StageContext, scanned: Id[], appearanceIds: Id[]): Promise<StageOutcome | null> {
  const facts = resultFacts(ctx.results);
  const calls: ModelCallEvidence[] = [];
  const changes: Record<Id, Partial<EntityDelta>> = {};
  try {
    const moved: Id[] = [];
    const noMove: Id[] = [];
    for (const entityId of scanned) {
      const fact = facts.find((row) => row.memberId === entityId);
      if (!fact) continue;
      const eventHint = eventDestinations(ctx.state, ctx.events).get(entityId);
      const hint = eventHint ?? readDestinations([fact.text]).get(entityId);
      if (hint) {
        changes[entityId] = { positionSet: { containerId: hint.containerId, slotId: hint.slotId, relativeTo: null } };
        moved.push(entityId);
        continue;
      }
      // Definite no-move: no actor-movement verb and either an explicit
      // stay/observe/item verb or no registered place. Item transfers are not
      // actor movement; their `去向=` is handled above. Uncertain facts still
      // get the small question.
      const moves = /走|跑|移|前往|进入|退|撤|爬|穿|钻|跨|挪|闪|绕|离开|赶|到达|到了|回到|回去|回来|进去|出去|下去|上去|过去|冲向|来到|靠近|贴近|走上|走下/u.test(fact.text);
      const stays = /留|待|站|坐|守|停|原地|不动|看|观察|检查|说|问|回答|等|拿|递|放|塞|交/u.test(fact.text);
      if (!moves && (stays || !matchLocation(ctx.state, fact.text))) {
        noMove.push(entityId);
        continue;
      }
      const answer = await callJson(ctx.engine, localPositionPrompt(ctx.state, entityId, fact.text), {
        maxTokens: 120,
        temperature: 0,
        timeoutMs: ctx.options.timeoutMs,
        maxPromptChars: 4000,
        jsonSchema: POSITION_SCHEMA,
        maxAttempts: 1,
        validate: (value) => readPositionChanges(value, ctx.state, new Set([entityId])),
      });
      calls.push(...answer.calls);
      Object.assign(changes, readPositionChanges(answer.value, ctx.state, new Set([entityId])).changes);
    }
    if (missingMoves(ctx.state, ctx.results, changes).length) return null;
    projectStage(ctx.state, 'position', changes);
    const cue = resultFacts(ctx.results).some((fact) => APPEARANCE_WORDS.some((word) => fact.text.includes(word)));
    if (appearanceIds.length && ctx.shared && !cue) {
      ctx.shared.pendingAppearance = { changes: {}, lenientDrops: [], ids: appearanceIds };
    }
    return {
      changes,
      detail: {
        scannedEntityIds: scanned,
        localEntityIds: scanned.filter((id) => facts.some((fact) => fact.memberId === id)),
        changedEntityIds: Object.keys(changes).sort(),
        programMoveIds: moved.sort(), noMoveIds: noMove.sort(), source: 'local',
      },
      fallback: false,
      calls,
    };
  } catch {
    return null;
  }
}

function localPositionPrompt(state: WorldState, entityId: Id, factText: string): string {
  const name = state.initial.characters[entityId]?.name ?? state.initial.items[entityId]?.name ?? entityId;
  const current = state.characters[entityId]?.position ?? state.items[entityId]?.position;
  const locations = Object.entries(state.initial.locations).map(([id, location]) => `${id}=${location.name}`).join('；');
  const named = Object.entries(state.initial.locations)
    .filter(([, location]) => (location.name ?? '').length >= 2 && factText.includes(location.name))
    .map(([id, location]) => `- ${id} 槽位：${(location.slots ?? []).map((slot) => `${slot.id}=${slot.label}`).join('，') || '无'}`);
  return [
    '你是中文跑团游戏的位置结算器。只输出 JSON。',
    `实体：${name}（id=${entityId}）当前：${current?.containerId ?? '?'}/${current?.slotId ?? '-'}`,
    `本组事实：${factText}`,
    '只判断这个实体本轮是否改变位置。没有变化输出 {"changes":[]}；有变化时 changes 的每项写 entityId（就用上面给出的 id）和 containerId（从下面地点列表里取一个 id，不要照抄格式说明），进入槽位再加 slotId（必须是该地点的槽位 id）。不要新增实体。',
    `地点：${locations}`,
    ...(named.length ? ['相关槽位：', ...named] : []),
  ].join(String.fromCharCode(10));
}

interface StageContext {
  engine: InferenceEngine;
  groupId: Id | null;
  state: WorldState;
  results: Record<Id, string>;
  events: SettlementEvent[];
  mode: 'group' | 'time_scan';
  newAchieved: Set<Id>;
  recoveredAchieved: Set<Id>;
  personalityOwners: Set<Id>;
  allocator: LocalIdAllocator;
  /** Cross-point tendency counts for the micro-only personality path. */
  ledger: PersonalityLedger;
  options: SettlementOptions;
  /** State before this updates batch, used to diff direct changes when the
   * projection is built. */
  baselineState: WorldState;
  /** Stage changes already applied inside this batch (position before
   * appearance before tasks). */
  priorChanges: Partial<Record<SettlementStage, Record<Id, Partial<EntityDelta>>>>;
  /** One merged answer can carry tasks and their new subtasks; the cache keeps
   * the subtasks stage from re-prefilling the same task list. */
  shared?: {
    pendingSubtasks?: Record<Id, Partial<EntityDelta>>;
    /** Appearance changes read from the merged position call. */
    pendingAppearance?: {
      changes: Record<Id, Partial<EntityDelta>>;
      lenientDrops: { entityId: string; op: string; droppedText: string }[];
      ids: Id[];
    };
  };
}

interface StageOutcome {
  changes: Record<Id, Partial<EntityDelta>>;
  detail: Record<string, unknown>;
  error?: string;
  fallback: boolean;
  calls: ModelCallEvidence[];
  /** Device inference time for a micro answer (zero LLM calls otherwise). */
  microMs?: number;
}

interface BatchMemory {
  baselineAchieved: Set<Id>;
  tasksAchieved: Set<Id>;
  personalityOwners: Set<Id>;
  tasksStageSeen: boolean;
  tasksFailed: boolean;
  baselineMaxSequence: number;
  /** Merged position answer's appearance half, kept for the next split call. */
  pendingAppearance?: {
    changes: Record<Id, Partial<EntityDelta>>;
    lenientDrops: { entityId: string; op: string; droppedText: string }[];
    ids: Id[];
  };
}

interface OperationRow {
  op: 'keep' | 'add' | 'remove' | 'replace';
  recordIds: Id[];
  text: string | null;
}

const STAGE_SET = new Set<string>(SETTLEMENT_STAGES);
const OPS = new Set(['keep', 'add', 'remove', 'replace']);
const RELATIONS = ['under', 'above', 'beside', 'in_front_of', 'behind'] as const;

const POSITION_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['changes'],
  properties: {
    changes: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['entityId', 'containerId', 'slotId', 'relativeTo'],
        properties: {
          entityId: { type: 'string' },
          containerId: { type: 'string' },
          slotId: { type: ['string', 'null'] },
          relativeTo: { anyOf: [{ type: 'null' }, {
            type: 'object', additionalProperties: false, required: ['entityId', 'relation'],
            properties: { entityId: { type: 'string' }, relation: { enum: [...RELATIONS] } },
          }] },
        },
      },
    },
  },
};

const ITEM_POSITION_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['positions'],
  properties: {
    positions: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['entityId', 'containerId'],
        properties: {
          entityId: { type: 'string' },
          containerId: { type: 'string' },
          slotId: { type: ['string', 'null'] },
        },
      },
    },
  },
};

const OPERATIONS_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['operations'],
  properties: {
    operations: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['entityId', 'op', 'recordIds', 'text'],
        properties: {
          entityId: { type: 'string' },
          op: { enum: [...OPS] },
          recordIds: { type: 'array', items: { type: 'string' } },
          text: { type: ['string', 'null'] },
        },
      },
    },
  },
};

const SCENE_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['positions', 'appearances'],
  properties: {
    positions: (POSITION_SCHEMA.properties as Record<string, unknown>).changes,
    appearances: (OPERATIONS_SCHEMA.properties as Record<string, unknown>).operations,
  },
} as const;


const TASKS_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  properties: {
    // Every character with tasks is named exactly once: in `unchanged` when no
    // task of theirs changed, or in `achieved` when at least one did. This is
    // the same per-character decision as before, with less repeated JSON.
    unchanged: { type: 'array', items: { type: 'string' } },
    achieved: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['characterId', 'tasks'],
        properties: {
          characterId: { type: 'string' },
          tasks: {
            type: 'array',
            items: {
              type: 'object',
              additionalProperties: false,
              required: ['taskId', 'basis'],
              properties: { taskId: { type: 'string' }, basis: { type: 'string' } },
            },
          },
        },
      },
    },
    subtasks: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['parentTaskId', 'goal'],
        properties: { parentTaskId: { type: 'string' }, goal: { type: 'string' } },
      },
    },
  },
  required: ['unchanged', 'achieved', 'subtasks'],
};

const PERSONALITY_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  // `scanned` is optional: the program applies keep to every character the
  // prompt listed and the answer did not name (the roster skeleton was copied by
  // the 0.6B and no personality change was ever produced).
  required: ['changes'],
  properties: {
    // `scanned` proves every character was considered; only actual changes
    // need an operation row. The program supplies keep rows and record ids.
    scanned: { type: 'array', items: { type: 'string' } },
    changes: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['entityId', 'op', 'recordIds', 'text'],
        properties: {
          entityId: { type: 'string' },
          op: { enum: [...OPS] },
          recordIds: { type: 'array', items: { type: 'string' } },
          text: { type: ['string', 'null'] },
        },
      },
    },
  },
};

const SUBTASKS_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['subtasks'],
  properties: {
    subtasks: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['parentTaskId', 'goal'],
        properties: { parentTaskId: { type: 'string' }, goal: { type: 'string' } },
      },
    },
  },
};

const SANITY_SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['sanity'],
  properties: {
    sanity: {
      type: 'array',
      items: {
        type: 'object',
        additionalProperties: false,
        required: ['characterId', 'value'],
        properties: { characterId: { type: 'string' }, value: { type: 'integer', minimum: 0, maximum: 100 } },
      },
    },
  },
};

export class UpdatesRunner {
  private readonly batches = new Map<Id, BatchMemory>();
  private readonly allocator = new LocalIdAllocator();
  private readonly ledger = new PersonalityLedger();

  constructor(private readonly engine: InferenceEngine, private readonly options: SettlementOptions = {}) {}

  reset(): void {
    this.batches.clear();
    this.ledger.reset();
  }

  async run(key: Id, input: Json): Promise<SettlementOutcome<UpdatesCall[] | UpdatesCall>> {
    const started = performance.now();
    const parsed = parseUpdatesInput(input);
    if ('error' in parsed) return this.failure(key, parsed.error, started);
    const baseKey = key.split('#')[0];
    const batchExisted = this.batches.has(baseKey);
    const batch = this.batch(baseKey, parsed.workingState);
    const currentAchievedIds = currentAchieved(parsed.workingState);
    const stage = parsed.stage;
    // A group whose results are all empty settled nothing observable (73f3's
    // denied reaction group). The six stages would scan the whole cast and write
    // no changes; skip the pass instead of paying ~20 s for it. A time scan or a
    // group with any fact still runs every stage.
    const settledText = Object.values(parsed.results ?? {}).join('').trim();
    const settledNothing = parsed.mode !== 'time_scan'
      && Object.keys(parsed.results ?? {}).length > 0
      && !settledText;
    if (stage && settledNothing) {
      // The controller splits the stages; a split call for an empty group must
      // skip as well, or the saving above never happens in production.
      const calls = [{ stage, changes: {} as UpdatesCall['changes'] }];
      const evidence: SettlementEvidence = {
        task: 'updates',
        key,
        raw: '',
        ms: performance.now() - started,
        fallback: false,
        calls: [],
        detail: toJson({ groupId: parsed.groupId, skipped: 'no_settled_fact', stages: [stage], stageMs: {}, stageErrors: [] }),
      };
      this.options.onTask?.('updates', key, {
        ms: evidence.ms, fallback: false, raw: '', promptChars: 0, stageMs: {}, stages: [stage],
        source: 'program',
      });
      return { value: calls[0], raw: '', ms: evidence.ms, fallback: false, evidence };
    }
    if (!stage && settledNothing) {
      const calls = SETTLEMENT_STAGES.map((name) => ({ stage: name, changes: {} as UpdatesCall['changes'] }));
      const evidence: SettlementEvidence = {
        task: 'updates',
        key,
        raw: '',
        ms: performance.now() - started,
        fallback: false,
        calls: [],
        detail: toJson({
          groupId: parsed.groupId,
          skipped: 'no_settled_fact',
          stages: calls.map((call) => call.stage),
          stageMs: {},
          stageErrors: [],
        }),
      };
      this.options.onTask?.('updates', key, {
        ms: evidence.ms, fallback: false, raw: '', promptChars: 0,
        stageMs: {}, stages: calls.map((call) => call.stage), source: 'program',
      });
      return { value: calls, raw: '', ms: evidence.ms, fallback: false, evidence };
    }
    const beforeTasks = stage === 'tasks' || stage === 'position' || stage === 'appearance' || stage === 'subtasks';
    const newlyAchieved = beforeTasks ? new Set<Id>() : difference(currentAchievedIds, batch.baselineAchieved);
    const effectiveNew = batch.tasksAchieved.size > 0 ? new Set(batch.tasksAchieved) : newlyAchieved;
    const recovered = stage === 'personality' && !batch.tasksStageSeen && !batch.tasksFailed
      && effectiveNew.size === 0 && currentAchievedIds.size > 0
      ? currentAchievedIds
      : new Set<Id>();
    const sanityBasis = stage !== 'sanity'
      ? null
      : batch.personalityOwners.size > 0
        ? 'batch_personality_owners'
        : batchExisted
          ? 'sequence_after_baseline'
          : 'latest_personality_sequence';
    const splitPersonalityOwners = stage === 'sanity'
      ? (batch.personalityOwners.size > 0
        ? batch.personalityOwners
        : batchExisted
          ? personalityOwnersAbove(parsed.workingState, batch.baselineMaxSequence)
          : latestPersonalityOwners(parsed.workingState))
      : new Set<Id>();
    const ctx: StageContext = {
      engine: this.engine,
      groupId: parsed.groupId,
      state: parsed.workingState,
      results: parsed.results,
      events: parsed.events,
      mode: parsed.mode,
      newAchieved: effectiveNew,
      recoveredAchieved: recovered,
      personalityOwners: splitPersonalityOwners,
      allocator: this.allocator,
      ledger: this.ledger,
      options: this.options,
      baselineState: parsed.workingState,
      priorChanges: {},
      shared: {},
    };
    if (stage) {
      // The controller splits the stages, so the merged position answer's
      // appearance half must survive one call boundary in the batch memory;
      // otherwise the appearance stage re-asks a question already answered.
      if (stage === 'appearance' && batch.pendingAppearance) {
        ctx.shared = { pendingAppearance: batch.pendingAppearance };
        batch.pendingAppearance = undefined;
      }
      const outcome = await this.runStage(stage, ctx);
      if (stage === 'position') batch.pendingAppearance = ctx.shared?.pendingAppearance;
      const changes = this.guardStage(stage, ctx.state, outcome, splitPersonalityOwners);
      if (outcome.error) {
        // A failed stage cannot be replaced by an empty delta: that would
        // commit a partial six-stage point and hide the model error.
        this.batches.delete(baseKey);
        return this.outcomeFailure(key, outcome.error, started, outcome.calls, {
          mode: ctx.mode,
          stage,
          taskScope: (outcome.detail as { taskScope?: unknown }).taskScope ?? null,
          stageDetail: outcome.detail,
          sanityBasis,
        });
      }
      if (stage === 'tasks') {
        batch.tasksStageSeen = true;
        batch.tasksFailed = false;
        batch.tasksAchieved = achievedFromChanges(changes);
      }
      if (stage === 'personality') batch.personalityOwners = new Set(Object.keys(changes));
      const value: UpdatesCall = { stage, changes: changes as UpdatesCall['changes'] };
      return this.finish(key, value, [outcome], started, {
        mode: ctx.mode,
        sanityBasis,
        taskCoverageIds: roster(ctx.state),
        taskScope: (outcome.detail as { taskScope?: unknown }).taskScope ?? null,
        stageDetail: outcome.detail,
        personalityCoverageIds: stage === 'tasks'
          ? (achievedFromChanges(changes).size > 0 ? roster(ctx.state) : [])
          : stage === 'personality' && Object.keys(changes).length > 0
            ? roster(ctx.state)
            : [],
      });
    }
    const calls: UpdatesCall[] = [];
    const outcomes: StageOutcome[] = [];
    let view = ctx.state;
    let newAchieved = new Set<Id>();
    let mergedPersonalityOwners = new Set<Id>();
    let priorChanges: StageContext['priorChanges'] = {};
    for (const currentStage of SETTLEMENT_STAGES) {
      const stageCtx: StageContext = {
        ...ctx,
        state: view,
        priorChanges,
        newAchieved,
        recoveredAchieved: new Set<Id>(),
        personalityOwners: mergedPersonalityOwners,
      };
      const outcome = await this.runStage(currentStage, stageCtx);
      const changes = this.guardStage(currentStage, view, outcome, mergedPersonalityOwners);
      outcomes.push(outcome);
      calls.push({ stage: currentStage, changes: changes as UpdatesCall['changes'] });
      try {
        view = projectStage(view, currentStage, changes);
      } catch (error) {
        // A candidate the local kernel rejects must not be handed onward.
        // Keep the stage empty and preserve the failure in evidence.
        outcome.error = outcome.error ?? `stage_projection_rejected:${errorText(error)}`;
        outcome.fallback = true;
        calls[calls.length - 1] = { stage: currentStage, changes: {} };
      }
      priorChanges = { ...priorChanges, [currentStage]: changes };
      if (currentStage === 'tasks') newAchieved = achievedFromChanges(changes);
      if (currentStage === 'personality') mergedPersonalityOwners = new Set(Object.keys(changes));
    }
    const failed = outcomes
      .map((outcome, index) => ({ outcome, stage: SETTLEMENT_STAGES[index] }))
      .filter((row) => Boolean(row.outcome.error));
    if (failed.length) {
      this.batches.delete(baseKey);
      return this.outcomeFailure(
        key,
        failed.map((row) => `${row.stage}:${row.outcome.error}`).join('; '),
        started,
        outcomes.flatMap((outcome) => outcome.calls),
        {
          mode: ctx.mode,
          stageErrors: failed.map((row) => ({ stage: row.stage, error: row.outcome.error ?? null })),
          taskScope: (outcomes[SETTLEMENT_STAGES.indexOf('tasks')]?.detail as { taskScope?: unknown } | undefined)?.taskScope ?? null,
        },
      );
    }
    const taskCoverageIds = roster(ctx.state);
    const personalityCoverageIds = newAchieved.size > 0 ? taskCoverageIds : [];
    const detail = {
      mode: ctx.mode,
      sanityBasis: 'merged_personality_stage',
      taskCoverageIds,
      taskScope: (outcomes[SETTLEMENT_STAGES.indexOf('tasks')]?.detail as { taskScope?: unknown } | undefined)?.taskScope ?? null,
      personalityCoverageIds,
      newlyAchievedTaskIds: [...newAchieved].sort(),
      personalityChangedIds: [...mergedPersonalityOwners].sort(),
      stages: outcomes.map((outcome, index) => ({
        stage: SETTLEMENT_STAGES[index],
        // Per-stage model time is what a slow-turn investigation needs; the
        // whole updates task has its own total in the ledger.
        ms: joinedMs(outcome.calls),
        error: outcome.error ?? null,
        fallback: outcome.fallback,
        ...outcome.detail,
      })),
    };
    return this.finish(key, calls, outcomes, started, detail);
  }

  private async runStage(stage: SettlementStage, ctx: StageContext): Promise<StageOutcome> {
    if (stage === 'position') return stagePosition(ctx);
    if (stage === 'appearance') return stageAppearance(ctx);
    if (stage === 'tasks') return stageTasks(ctx);
    if (stage === 'subtasks') return stageSubtasks(ctx);
    if (stage === 'personality') return stagePersonality(ctx);
    return stageSanity(ctx);
  }

  private guardStage(stage: SettlementStage, state: WorldState, outcome: StageOutcome, personalityOwners: ReadonlySet<Id> = new Set()): Record<Id, Partial<EntityDelta>> {
    if (!Object.keys(outcome.changes).length) return {};
    try {
      projectStage(state, stage, outcome.changes);
      // A model may echo the current position/sanity. Those deltas are not
      // progress; leaving them in makes the continuation policy believe a
      // repeated unchanged group moved the world. An unchanged sanity still
      // has to stay when the same batch changed that character's personality:
      // the kernel requires the pair, and dropping it refuses the whole group.
      const dropped: Id[] = [];
      const cleaned: Record<Id, Partial<EntityDelta>> = {};
      for (const [entityId, delta] of Object.entries(outcome.changes)) {
        if (stage === 'position' && delta.positionSet && sameCurrentPosition(state, entityId, delta.positionSet)) {
          dropped.push(entityId);
          continue;
        }
        if (stage === 'sanity' && delta.sanitySet != null && state.characters[entityId]?.sanity === delta.sanitySet
          && !personalityOwners.has(entityId)) {
          dropped.push(entityId);
          continue;
        }
        cleaned[entityId] = delta;
      }
      if (dropped.length) outcome.detail = { ...outcome.detail, droppedNoopEntityIds: dropped.sort() };
      return cleaned;
    } catch (error) {
      if (stage === 'personality') {
        outcome.detail = { ...outcome.detail, optionalStageError: `stage_candidate_rejected:${errorText(error)}` };
        outcome.fallback = true;
        return {};
      }
      outcome.error = outcome.error ?? `stage_candidate_rejected:${errorText(error)}`;
      outcome.fallback = true;
      return {};
    }
  }

  private finish(
    key: Id,
    value: UpdatesCall[] | UpdatesCall,
    outcomes: StageOutcome[],
    started: number,
    extraDetail: Record<string, unknown> = {},
  ): SettlementOutcome<UpdatesCall[] | UpdatesCall> {
    const calls = outcomes.flatMap((outcome) => outcome.calls);
    const errors = outcomes.map((outcome) => outcome.error).filter((item): item is string => Boolean(item));
    const fallback = outcomes.some((outcome) => outcome.fallback);
    const microMs = outcomes.reduce((sum, outcome) => sum + (outcome.microMs ?? 0), 0);
    const ms = joinedMs(calls) + microMs;
    const evidence: SettlementEvidence = {
      task: 'updates',
      key,
      raw: joinedRaw(calls),
      ms,
      fallback,
      error: errors.length ? errors.join('; ') : undefined,
      calls,
      detail: toJson({
        ...extraDetail,
        stageErrors: outcomes.map((outcome, index) => ({
          stage: Array.isArray(value) ? SETTLEMENT_STAGES[index] : value.stage,
          error: outcome.error ?? null,
          fallback: outcome.fallback,
        })),
      }),
    };
    const outcome: SettlementOutcome<UpdatesCall[] | UpdatesCall> = {
      value,
      raw: evidence.raw,
      ms,
      fallback,
      error: evidence.error,
      evidence,
    };
    const stageMs: Record<string, number> = {};
    outcomes.forEach((outcome, index) => {
      const stage = Array.isArray(value) ? SETTLEMENT_STAGES[index] : value.stage;
      const stageTime = joinedMs(outcome.calls) + (outcome.microMs ?? 0);
      if (stageTime) stageMs[stage] = Math.round(stageTime);
    });
    this.options.onTask?.('updates', key, {
      ms,
      fallback,
      error: evidence.error,
      raw: evidence.raw,
      promptChars: calls.reduce((sum, call) => sum + call.prompt.length, 0),
      source: calls.length ? 'model' as const : (microMs ? 'micro' as const : 'program' as const),
      stageMs,
      stages: outcomes.map((outcome, index) => (Array.isArray(value) ? SETTLEMENT_STAGES[index] : value.stage)),
      // The affected projection is evidence the page can print while the turn
      // is open (which owners/rows were actually judged).
      scope: (evidence.detail as { taskScope?: unknown } | null)?.taskScope ?? null,
    });
    return outcome;
  }

  /** A resolved model answer could not be repaired. The caller must not commit
   * any stage of this point; the evidence keeps every call, raw output and
   * stage error so the failure is diagnosable and retryable. */
  private outcomeFailure(
    key: Id,
    error: string,
    started: number,
    calls: ModelCallEvidence[],
    detail: Record<string, unknown>,
  ): SettlementOutcome<UpdatesCall[] | UpdatesCall> {
    const ms = joinedMs(calls);
    const evidence: SettlementEvidence = {
      task: 'updates',
      key,
      raw: joinedRaw(calls),
      ms: ms || performance.now() - started,
      fallback: true,
      error,
      calls,
      detail: toJson({ ...detail, reason: 'point_aborted_after_repair' }),
    };
    this.options.onTask?.('updates', key, {
      ms: evidence.ms,
      fallback: true,
      error,
      raw: evidence.raw,
      promptChars: calls.reduce((sum, call) => sum + call.prompt.length, 0),
      source: 'fallback',
    });
    return { value: null, raw: evidence.raw, ms: evidence.ms, fallback: true, error, evidence };
  }

  private failure(key: Id, error: string, started: number): SettlementOutcome<UpdatesCall[] | UpdatesCall> {
    return {
      value: null,
      raw: '',
      ms: performance.now() - started,
      fallback: false,
      error,
      evidence: {
        task: 'updates',
        key,
        raw: '',
        ms: performance.now() - started,
        fallback: false,
        error,
        calls: [],
        detail: toJson({ reason: error }),
      },
    };
  }

  private batch(key: Id, state: WorldState): BatchMemory {
    let memory = this.batches.get(key);
    if (!memory) {
      memory = {
        baselineAchieved: currentAchieved(state), tasksAchieved: new Set(), personalityOwners: new Set(),
        tasksStageSeen: false, tasksFailed: false, baselineMaxSequence: maxChangeSequence(state),
      };
      this.batches.set(key, memory);
      if (this.batches.size > 64) {
        const oldest = this.batches.keys().next().value;
        if (oldest != null) this.batches.delete(oldest);
      }
    }
    return memory;
  }
}

export function createUpdatesRunner(engine: InferenceEngine, options: SettlementOptions = {}): UpdatesRunner {
  return new UpdatesRunner(engine, options);
}

function parseUpdatesInput(input: Json): UpdatesInput | { error: string } {
  const data = asRecord(input);
  const state = data.workingState;
  if (!isRecord(state) || !isRecord(state.initial) || !isRecord(state.initial.characters)
    || !isRecord(state.initial.items) || !isRecord(state.initial.locations)
    || !isRecord(state.characters) || !isRecord(state.items) || !isRecord(state.locations)) {
    return { error: 'updates_missing_working_state' };
  }
  const world = state as unknown as WorldState;
  const stageRaw = data.stage;
  let stage: UpdatesStage | null = null;
  if (stageRaw != null) {
    if (typeof stageRaw !== 'string' || !STAGE_SET.has(stageRaw)) return { error: `updates_unknown_stage:${String(stageRaw)}` };
    stage = stageRaw as UpdatesStage;
  }
  const groupId = asString(data.groupId) || null;
  const modeRaw = asString(data.mode);
  const mode: 'group' | 'time_scan' = modeRaw === 'time_scan' ? 'time_scan' : modeRaw === 'group' ? 'group' : groupId ? 'group' : 'time_scan';
  if (mode === 'group' && !groupId) return { error: 'updates_missing_group_id' };
  const results: Record<Id, string> = {};
  if (data.results != null) {
    if (!isRecord(data.results)) return { error: 'updates_results_not_object' };
    for (const [id, text] of Object.entries(data.results)) if (typeof text === 'string') results[id] = text;
  } else if (mode === 'group') {
    return { error: 'updates_missing_results' };
  }
  let events: SettlementEvent[] = [];
  if (data.events != null) {
    if (!Array.isArray(data.events)) return { error: 'updates_events_not_array' };
    const wellFormed = data.events.filter((entry): entry is SettlementEvent => {
      if (!isRecord(entry)) return false;
      const action = entry.action;
      return typeof entry.id === 'string' && typeof entry.memberId === 'string'
        && typeof entry.actorId === 'string' && typeof entry.occurred === 'string'
        && typeof entry.goalOutcome === 'string' && isRecord(action)
        && typeof action.kind === 'string' && typeof action.text === 'string';
    });
    if (wellFormed.length !== data.events.length) console.warn(`[world-local events] dropped ${data.events.length - wellFormed.length} malformed updates events`);
    events = wellFormed;
    // S5: event-covered members hand the stages the event text, not the raw
    // marked text; fields come from the event from here on.
    if (events.length) {
      const byMember = new Map(events.map((event) => [event.memberId, cleanEventText(event.action.text)]));
      for (const memberId of Object.keys(results)) {
        const cleaned = byMember.get(memberId);
        if (cleaned != null) results[memberId] = cleaned;
      }
    }
  }
  return { groupId, mode, stage, results, events, workingState: world };
}

function sameCurrentPosition(state: WorldState, entityId: Id, next: { containerId: Id; slotId?: Id | null; relativeTo?: { entityId: Id; relation: string } | null }): boolean {
  const current = state.characters[entityId]?.position ?? state.items[entityId]?.position;
  if (!current) return false;
  const relative = (left?: { entityId: Id; relation: string } | null, right?: { entityId: Id; relation: string } | null) => {
    if (!left && !right) return true;
    return Boolean(left && right && left.entityId === right.entityId && left.relation === right.relation);
  };
  return current.containerId === next.containerId
    && (current.slotId ?? null) === (next.slotId ?? null)
    && relative(current.relativeTo, next.relativeTo);
}

/** Default S55 port: one small question for the scanned items when the page
 * enables it. The program validates ids only; deciding whether an item was
 * picked up or put down is the model's job. The strict micro-only arm keeps
 * its no-LLM contract and stays on the program hints. */
export function createItemPositionModel(engine: InferenceEngine, options: SettlementOptions): (input: ItemEffectInput) => Promise<{ positions: Array<{ entityId: Id; containerId: Id; slotId?: Id | null }> } | null> {
  return async (input) => {
    const facts = input.facts.map((text) => text.slice(0, 120)).join('；').slice(0, 900);
    const items = input.items.map((item) =>
      `${item.id}=${item.name}（当前 ${item.position?.containerId ?? '?'}/${item.position?.slotId ?? '-'}）`).join('；');
    const containers = input.containers.map((row) => {
      const kind = row.kind === 'location' ? '地点' : row.kind === 'character' ? '人物' : '物品';
      const slots = row.slots.length ? `，槽位 ${row.slots.map((slot) => `${slot.id}=${slot.label}`).join('、')}` : '';
      return `${row.id}=${row.name}（${kind}${slots}）`;
    }).join('；');
    const prompt = [
      '你是中文跑团游戏的位置结算器。只输出 JSON。',
      `本回合结算事实：${facts}`,
      `物品当前：${items}`,
      `可放容器：${containers}`,
      '只判断事实里真的有取放动作的物品；看着、指着、描述外观的不算。',
      '被拿起、收起、塞进、装进、系到某人身上 → containerId 写那个人物 id（胸袋、手里、身上、包里都算是那个人的）；放到某地点、家具或容器里 → 写对应 id，有槽位再加 slotId；原地没动的不输出。',
      '输出 {"positions":[{"entityId":"物品 id","containerId":"容器 id"}]}，有槽位加 "slotId"；没有物品移动输出 {"positions":[]}。三个 id 都只能从上面的清单里选。',
    ].join(String.fromCharCode(10));
    try {
      const answer = await callJson(engine, prompt, {
        maxTokens: 220,
        temperature: options.temperature ?? 0,
        timeoutMs: options.timeoutMs,
        maxPromptChars: options.maxPromptChars,
        jsonSchema: ITEM_POSITION_SCHEMA,
        validate: (value) => {
          const row = asRecord(value);
          if (!row || !Array.isArray(row.positions)) throw new Error('positions must be an array');
        },
      });
      const row = asRecord(answer.value);
      const positions = Array.isArray(row?.positions)
        ? row.positions as Array<{ entityId: Id; containerId: Id; slotId?: Id | null }> : [];
      console.info(`[world-local item-effect] answer=${JSON.stringify(positions).slice(0, 200)}`);
      return { positions };
    } catch {
      return null;
    }
  };
}

/** S55: item positions come from a model port. The base position stage keeps
 * characters and explicit hints; the model only adds item positions that are
 * not already set. Unregistered containers are rejected by the same reader as
 * every other position answer; abstention leaves the base outcome untouched. */
async function stagePosition(ctx: StageContext): Promise<StageOutcome> {
  const outcome = await stagePositionBase(ctx);
  const model = ctx.options.itemEffectModel;
  const scanned = Array.isArray(outcome.detail.scannedEntityIds)
    ? (outcome.detail.scannedEntityIds as Id[]) : [];
  const items = scanned.filter((id) => ctx.state.items[id]);
  if (!model || !ctx.results) return outcome;
  console.info(`[world-local item-effect] scanned=${scanned.length} items=${items.join(',') || '-'}`);
  if (!items.length) return outcome;
  // Only items the settled facts actually name can change here; the rest of
  // the room's items are noise the small model answered with no-op rows.
  const facts = resultFacts(ctx.results).map((fact) => fact.text);
  const mentioned = items.filter((id) => {
    const name = ctx.state.initial.items[id]?.name ?? '';
    return facts.some((text) => text.includes(id) || (name.length >= 2 && text.includes(name)));
  });
  if (!mentioned.length) return outcome;
  let answer: Awaited<ReturnType<NonNullable<typeof model>>> = null;
  try {
    answer = await model({
      facts,
      items: mentioned.map((id) => {
        const position = ctx.state.items[id]?.position;
        return {
          id, name: ctx.state.initial.items[id]?.name ?? id,
          position: position ? { containerId: position.containerId, slotId: position.slotId ?? null } : null,
        };
      }),
      containers: [
        ...Object.entries(ctx.state.initial.locations).map(([id, location]) => ({
          id, name: location.name ?? id, kind: 'location' as const,
          slots: (location.slots ?? []).map((slot) => ({ id: slot.id, label: slot.label })),
        })),
        ...Object.entries(ctx.state.initial.items)
          .filter(([, item]) => (item.slots?.length ?? 0) > 0)
          .map(([id, item]) => ({
            id, name: item.name ?? id, kind: 'item' as const,
            slots: (item.slots ?? []).map((slot) => ({ id: slot.id, label: slot.label })),
          })),
        ...Object.entries(ctx.state.initial.characters).map(([id, character]) => ({
          id, name: character.name ?? id, kind: 'character' as const,
          slots: (character.slots ?? []).map((slot) => ({ id: slot.id, label: slot.label })),
        })),
      ],
    });
  } catch {
    answer = null;
  }
  if (!answer) return outcome;
  const read = readPositionChanges({ changes: answer.positions }, ctx.state, new Set(scanned));
  const merged = { ...outcome.changes };
  const accepted: Record<Id, Partial<EntityDelta>> = {};
  for (const [id, change] of Object.entries(read.changes)) {
    if (merged[id]?.positionSet) continue;
    merged[id] = change;
    accepted[id] = change;
  }
  if (Object.keys(accepted).length) projectStage(ctx.state, 'position', accepted);
  return {
    ...outcome,
    changes: merged,
    detail: {
      ...outcome.detail,
      itemEffects: {
        moved: Object.keys(accepted).sort(),
        rejected: read.rejected.map((row) => row.entityId).sort(),
      },
    },
  };
}

async function stagePositionBase(ctx: StageContext): Promise<StageOutcome> {
  const projection = projectPoint(ctx.state, ctx.baselineState, ctx.results, ctx.priorChanges, ctx.mode);
  const scanned = projection.affectedMovable;
  // The appearance list is read before the call so both questions travel in one
  // prompt; the appearance stage reuses these ids when its own projection is a
  // subset (it usually is: positions move actors, who were already affected).
  const appearanceIds = projection.affectedAppearance;
  const scope = {
    mode: 'affected_projection',
    affectedEntityIds: scanned,
    unaffectedEntityIds: projection.unaffectedMovable.map((row) => row.id),
    unaffectedBasis: 'not_actor_scene_fact_or_changed',
    basis: projection.basis,
  };
  if (ctx.mode === 'time_scan') {
    return { changes: {}, detail: { scannedEntityIds: scanned, positionScope: scope, skipped: 'time_scan_no_action' }, fallback: false, calls: [] };
  }
  if (!scanned.length) {
    return { changes: {}, detail: { scannedEntityIds: [], positionScope: scope, skipped: 'no_affected_position' }, fallback: false, calls: [] };
  }
  if (ctx.options.programScene && ctx.results) {
    const rows = programScenePositions(ctx.state, ctx.results, scanned, ctx.events);
    if (rows) {
      const read = readPositionChanges({ changes: rows }, ctx.state, new Set(scanned));
      const missing = missingMoves(ctx.state, ctx.results, read.changes);
      if (!read.rejected.length && !missing.length) {
        projectStage(ctx.state, 'position', read.changes);
        if (appearanceIds.length && ctx.shared) {
          ctx.shared.pendingAppearance = { changes: {}, lenientDrops: [], ids: appearanceIds };
        }
        return {
          changes: read.changes,
          detail: {
            scannedEntityIds: scanned,
            changedEntityIds: Object.keys(read.changes).sort(),
            source: 'program',
            ...(appearanceIds.length ? { appearancesProgram: appearanceIds } : {}),
          },
          fallback: false,
          calls: [],
        };
      }
    }
  }
  if (ctx.options.localPosition && ctx.results) {
    const local = await stagePositionLocal(ctx, scanned, appearanceIds);
    if (local) return local;
  }
  let microNote: string | null = null;
  if (ctx.options.microUpdates) {
    const microStarted = performance.now();
    try {
      const micro = await ctx.options.microUpdates({
        groupId: ctx.groupId,
        results: ctx.results,
        events: ctx.events,
        state: ctx.state,
        scanned,
        appearance: appearanceIds,
      });
      if (micro) {
        const read = readPositionChanges({ changes: micro.positions }, ctx.state, new Set(scanned));
        const raises = read.rejected.length > 0
          || missingMoves(ctx.state, ctx.results, read.changes).length > 0;
        if (!raises) {
          projectStage(ctx.state, 'position', read.changes);
          let pendingAppearance: { changes: Record<Id, Partial<EntityDelta>>; lenientDrops: { entityId: string; op: string; droppedText: string }[]; ids: Id[] } | null = null;
          if (Array.isArray(micro.appearances) && appearanceIds.length) {
            const lenientDrops: { entityId: string; op: string; droppedText: string }[] = [];
            const appearance = readDescriptionOperations(
              { operations: micro.appearances }, ctx.state, 'appearance',
              ctx.allocator, false, new Set(appearanceIds), [], [], lenientDrops,
            );
            pendingAppearance = { changes: appearance, lenientDrops, ids: appearanceIds };
            if (ctx.shared) ctx.shared.pendingAppearance = pendingAppearance;
          }
          const microMs = performance.now() - microStarted;
          return {
            changes: read.changes,
            detail: {
              scannedEntityIds: scanned,
              changedEntityIds: Object.keys(read.changes).sort(),
              source: 'micro',
              microMs: Math.round(microMs),
              ...(pendingAppearance ? { appearancesFromMicro: true } : {}),
            },
            fallback: false,
            calls: [],
            microMs,
          };
        }
        microNote = 'micro_position_rejected';
      } else {
        microNote = 'micro_abstained';
      }
    } catch (error) {
      // A rejected micro answer is evidence; the LLM path answers next.
      microNote = `micro_error:${errorText(error)}`;
    }
  }
  if (ctx.options.microOnly) {
    return {
      changes: {},
      detail: { scannedEntityIds: scanned, positionScope: scope, skipped: 'micro_only_no_change' },
      fallback: false,
      calls: [],
    };
  }
  const prompt = appearanceIds.length
    ? buildScenePrompt(ctx.state, ctx.results, scanned, appearanceIds)
    : buildPositionPrompt(ctx.state, ctx.results, scanned);
  const slotDrops: { entityId: unknown; slotId: string }[] = [];
  try {
    // The missing-move check only forces a repair on the first attempt: if the
    // second answer still leaves the actor where they were, the point keeps the
    // answer and records it, instead of aborting the whole point over a stage
    // the model cannot do.
    const merged = appearanceIds.length > 0;
    const answer = await callJson(ctx.engine, prompt, {
      maxTokens: stageTokens(ctx, merged ? 620 : 240),
      temperature: ctx.options.temperature ?? 0,
      timeoutMs: ctx.options.timeoutMs,
      maxPromptChars: ctx.options.maxPromptChars,
      jsonSchema: merged ? SCENE_SCHEMA : POSITION_SCHEMA,
      maxAttempts: 3,
      validate: (value, attempt) => {
        if (merged) validateSceneAnswer(value, ctx.state);
        // A fact-backed walk whose container is right but whose slot is noise
        // ("containerId":"control","slotId":"lane") loses only the slot: the
        // destination was named by the fact and confirmed by the model. An
        // entry with no fact behind it keeps the strict rejection.
        const rows = merged ? positionsOfSceneAnswer(asRecord(value)) : asRecord(value).changes;
        for (const row of Array.isArray(rows) ? rows : []) {
          if (!isRecord(row)) continue;
          const entityId = resolveEntityId(ctx.state, asString(row.entityId));
          if (!entityId) continue;
          const fact = resultFacts(ctx.results).find((entry) => entry.memberId === entityId);
          if (!fact) continue;
          const destination = destinationOfFact(ctx.state, fact.text);
          if (!destination) continue;
          const containerId = resolveEntityId(ctx.state, asString(row.containerId));
          if (containerId !== destination.locationId) continue;
          const slotId = asString(row.slotId);
          if (!slotId) continue;
          if (slotsOf(ctx.state, containerId).some((slot) => slot.id === slotId)) continue;
          slotDrops.push({ entityId: row.entityId, slotId });
          row.slotId = null;
        }
        const read = readPositionChanges(merged ? { changes: positionsOfSceneAnswer(asRecord(value)) } : value, ctx.state);
        if (attempt >= 3) return;
        const missing = missingMoves(ctx.state, ctx.results, read.changes);
        if (!missing.length) return;
        const first = missing[0];
        throw new Error(`position_missing_move: ${first.factId} 说「${first.text.slice(0, 40)}」，` +
          `但 ${first.entityId} 没有改变位置；请把 ${first.entityId} 的 containerId 写成 ${first.locationId}（${first.name}），` +
          'slotId 只能是该容器的槽位 id（不能填地点或人物 id），不确定就省略 slotId。');
      },
    });
    const positionsValue = merged ? { changes: positionsOfSceneAnswer(asRecord(answer.value)) } : answer.value;
    const read = readPositionChanges(positionsValue, ctx.state, new Set(scanned));
    const changes = read.changes;
    const stillMissing = missingMoves(ctx.state, ctx.results, changes);
    projectStage(ctx.state, 'position', changes);
    if (merged && asRecord(answer.value).appearances != null) {
      // Read the appearance half with the same rules (and the same lenient
      // collector) the separate stage used; it is projected by that stage, not
      // here, so the stage order and evidence stay as before.
      const lenientDrops: { entityId: string; op: string; droppedText: string }[] = [];
      const appearance = readDescriptionOperations(
        { operations: asRecord(answer.value).appearances }, ctx.state, 'appearance',
        ctx.allocator, false, new Set(appearanceIds), [], [], lenientDrops,
      );
      // The batch loop hands every stage its own context copy; the `shared`
      // object is the one instance they all point at, so the appearance answer
      // has to be stored in it, not on this stage's copy.
      if (ctx.shared) ctx.shared.pendingAppearance = { changes: appearance, lenientDrops, ids: appearanceIds };
    }
    const detail: Record<string, unknown> = {
      scannedEntityIds: scanned,
      ...(microNote ? { microAbstain: microNote } : {}),
      ...(merged ? { mergedWithAppearance: appearanceIds } : {}),
      ...(slotDrops.length ? { slotDropped: slotDrops } : {}),
      ...(stillMissing.length ? { missingMoves: stillMissing.map((row) => ({ factId: row.factId, entityId: row.entityId, locationId: row.locationId })) } : {}),

      changedEntityIds: Object.keys(changes).sort(),
      positionScope: scope,
    };
    if (read.rejected.length) detail.rejectedPositionEntries = read.rejected;
    if (read.relativeDropped.length) detail.droppedRelativeRefs = read.relativeDropped;
    return { changes, detail, fallback: false, calls: answer.calls };
  } catch (error) {
    return stageFailure({ scannedEntityIds: scanned, positionScope: scope }, error);
  }
}

function mergeAppearanceChanges(...maps: Array<Record<Id, Partial<EntityDelta>>>): Record<Id, Partial<EntityDelta>> {
  const out: Record<Id, Partial<EntityDelta>> = {};
  for (const map of maps) {
    for (const [entityId, partial] of Object.entries(map)) {
      const existing = out[entityId]?.appearanceChanges ?? [];
      out[entityId] = { appearanceChanges: [...existing, ...(partial.appearanceChanges ?? [])] };
    }
  }
  return out;
}

/** Applied before the LLM appearance stage: a settled `环境=` fact becomes one
 * add record; failure facts and unknown entities never patch state. */
function programEnvironmentPatches(ctx: StageContext, scanned: Id[]): {
  changes: Record<Id, Partial<EntityDelta>>;
  patches: Array<{ entityId: Id; text: string }>;
} {
  const changes: Record<Id, Partial<EntityDelta>> = {};
  const patches: Array<{ entityId: Id; text: string }> = [];
  const used = activeChangeIds(ctx.state);
  const scannedSet = new Set(scanned);
  for (const fact of resultFacts(ctx.results)) {
    if (FAILURE_WORDS.some((word) => fact.text.includes(word))) continue;
    for (const hint of readEnvironments([fact.text], ctx.state)) {
      const entityId = hint.entityId;
      if (!ctx.state.locations[entityId] && !ctx.state.items[entityId]) continue;
      if (!scannedSet.has(entityId)) continue;
      const text = normalizeChangeText(hint.text);
      if (!text || text.length > 60) continue;
      const active = activeRecords(ctx.state, 'appearance', entityId).filter((record) => record.active);
      if (active.some((record) => sameChangeText(record.text, text))) continue;
      if (patches.some((patch) => patch.entityId === entityId && patch.text === text)) continue;
      const change: Change = { id: ctx.allocator.changeId('appearance', entityId, used), text, supersedes: [] };
      used.add(change.id);
      changes[entityId] = { appearanceChanges: [...(changes[entityId]?.appearanceChanges ?? []), change] };
      patches.push({ entityId, text });
    }
  }
  return { changes, patches };
}

/** S46: model-decided environment/appearance text for the scanned entities. */
async function programEnvironmentModel(ctx: StageContext, scanned: Id[]): Promise<StageOutcome | null> {
  const model = ctx.options.environmentModel;
  if (!model) return null;
  const appearanceText = (id: Id): string => {
    const records = activeRecords(ctx.state, 'appearance', id).filter((record) => record.active)
      .map((record) => record.text ?? '').filter(Boolean);
    const initial = ctx.state.initial.characters[id]?.initialAppearance
      ?? ctx.state.initial.items[id]?.initialAppearance
      ?? ctx.state.initial.locations[id]?.initialAppearance ?? '';
    return [initial, ...records].filter(Boolean).join('；');
  };
  const entities = scanned.map((id) => ({
    id,
    kind: (ctx.state.characters[id] ? 'character' : ctx.state.items[id] ? 'item' : 'location') as 'character' | 'item' | 'location',
    name: ctx.state.initial.characters[id]?.name ?? ctx.state.initial.items[id]?.name
      ?? ctx.state.initial.locations[id]?.name ?? id,
    appearance: appearanceText(id),
  }));
  let answer;
  try {
    answer = await model({ facts: resultFacts(ctx.results).map((fact) => fact.text), entities });
  } catch {
    return null;
  }
  if (!answer || !Array.isArray(answer.changes)) return null;
  const changes: Record<Id, Partial<EntityDelta>> = {};
  const rejected: Array<{ entityId: string; reason: string }> = [];
  const used = activeChangeIds(ctx.state);
  for (const raw of answer.changes.slice(0, 6)) {
    if (!raw || typeof raw.entityId !== 'string' || !scanned.includes(raw.entityId)) {
      rejected.push({ entityId: raw?.entityId ?? '?', reason: 'entity' });
      continue;
    }
    const entityId = raw.entityId;
    const text = normalizeChangeText(raw.text ?? '');
    if (!text || text.length > 60) { rejected.push({ entityId, reason: 'text' }); continue; }
    const active = activeRecords(ctx.state, 'appearance', entityId).filter((record) => record.active);
    if (active.some((record) => sameChangeText(record.text, text))) continue;
    if ((changes[entityId]?.appearanceChanges ?? []).some((change) => sameChangeText(change.text, text))) continue;
    const change: Change = { id: ctx.allocator.changeId('appearance', entityId, used), text, supersedes: [] };
    used.add(change.id);
    changes[entityId] = { appearanceChanges: [...(changes[entityId]?.appearanceChanges ?? []), change] };
  }
  return {
    changes,
    detail: { scannedEntityIds: scanned, changedEntityIds: Object.keys(changes).sort(), source: 'model_environment', rejected },
    fallback: false,
    calls: [],
  };
}

async function stageAppearance(ctx: StageContext): Promise<StageOutcome> {
  const projection = projectPoint(ctx.state, ctx.baselineState, ctx.results, ctx.priorChanges, ctx.mode);
  const scanned = projection.affectedAppearance;
  const scope = {
    mode: 'affected_projection',
    affectedEntityIds: scanned,
    unaffectedEntityIds: projection.unaffectedAppearance.map((row) => row.id),
    unaffectedBasis: 'not_actor_scene_fact_or_changed',
    basis: projection.basis,
  };
  if (ctx.mode === 'time_scan') {
    return { changes: {}, detail: { scannedEntityIds: scanned, appearanceScope: scope, skipped: 'time_scan_no_action' }, fallback: false, calls: [] };
  }
  if (!scanned.length) {
    return { changes: {}, detail: { scannedEntityIds: [], appearanceScope: scope, skipped: 'no_affected_appearance' }, fallback: false, calls: [] };
  }
  const env = programEnvironmentPatches(ctx, scanned);
  if (ctx.options.microOnly && ctx.options.environmentModel) {
    const modeled = await programEnvironmentModel(ctx, scanned);
    if (modeled) return modeled;
    console.info('[world-local appearance] model fallback to program');
  }
  let leftover = scanned.filter((id) => !env.changes[id]);
  const pending = ctx.shared?.pendingAppearance;
  let reused: Record<Id, Partial<EntityDelta>> = {};
  let reusedDrops: { entityId: string; op: string; droppedText: string }[] = [];
  if (pending) {
    // Already answered by the merged position call: project that half instead of
    // paying a second prefill for the same facts and the same entity lines.
    const covered = leftover.filter((id) => pending.ids.includes(id));
    leftover = leftover.filter((id) => !pending.ids.includes(id));
    reused = Object.fromEntries(Object.entries(pending.changes).filter(([id]) => covered.includes(id)));
    reusedDrops = pending.lenientDrops.filter((row) => covered.includes(row.entityId));
  }
  if (pending && !leftover.length) {
    const changes = mergeAppearanceChanges(env.changes, reused);
    projectStage(ctx.state, 'appearance', changes);
    return {
      changes,
      detail: {
        scannedEntityIds: scanned,
        changedEntityIds: Object.keys(changes).sort(),
        appearanceScope: scope,
        environmentPatches: env.patches,
        lenientDrops: reusedDrops,
        mergedWithPosition: true,
      },
      fallback: false,
      calls: [],
    };
  }
  // A move can drag a new entity into view (a character walked into the room the
  // merged prompt did not list), so the leftover ids get their own small
  // question; the answer covers only those ids.
  if (ctx.options.microOnly) {
    // Program env patches are an experiment arm, but they must not be computed
    // and then discarded by the micro-only skip.
    const changes = mergeAppearanceChanges(env.changes, reused);
    if (Object.keys(changes).length) {
      projectStage(ctx.state, 'appearance', changes);
      return {
        changes,
        detail: {
          scannedEntityIds: scanned, changedEntityIds: Object.keys(changes).sort(),
          appearanceScope: scope, environmentPatches: env.patches,
          ...(pending ? { mergedWithPosition: true, leftoverIds: leftover } : {}),
        },
        fallback: false,
        calls: [],
      };
    }
    return {
      changes: {},
      detail: { scannedEntityIds: scanned, skipped: 'micro_only_no_change' },
      fallback: false,
      calls: [],
    };
  }
  const prompt = buildDescriptionPrompt(ctx.state, ctx.results, 'appearance', leftover);
  const lenientDrops: { entityId: string; op: string; droppedText: string }[] = [];
  try {
    const answer = await callJson(ctx.engine, prompt, {
      maxTokens: stageTokens(ctx, 420),
      temperature: ctx.options.temperature ?? 0,
      timeoutMs: ctx.options.timeoutMs,
      maxPromptChars: ctx.options.maxPromptChars,
      jsonSchema: OPERATIONS_SCHEMA,
      validate: (value) => readDescriptionOperations(value, ctx.state, 'appearance', ctx.allocator, false, new Set(leftover), [], [], []),
    });
    const fresh = readDescriptionOperations(answer.value, ctx.state, 'appearance', ctx.allocator, false, new Set(leftover), [], [], lenientDrops);
    const changes = mergeAppearanceChanges(env.changes, reused, fresh);
    projectStage(ctx.state, 'appearance', changes);
    return {
      changes,
      detail: { scannedEntityIds: scanned, changedEntityIds: Object.keys(changes).sort(), appearanceScope: scope,
        environmentPatches: env.patches,
        lenientDrops: [...reusedDrops, ...lenientDrops], ...(pending ? { mergedWithPosition: true, leftoverIds: leftover } : {}) },
      fallback: false,
      calls: answer.calls,
    };
  } catch (error) {
    return stageFailure({ scannedEntityIds: scanned, appearanceScope: scope, environmentPatches: env.patches }, error);
  }
}

/** A goal whose completion is the clock itself, not an action. Kept lexical on
 * purpose: it only decides whether the time-scan tasks stage is worth a call. */
const TIME_GOAL_WORDS = ['等到', '午夜', '天亮', '天黑', '明天', '次日', '黄昏', '清晨', '小时后', '分钟后', '入夜'] as const;

async function stageTasks(ctx: StageContext): Promise<StageOutcome> {
  const rows = allTasks(ctx.state);
  const characters = roster(ctx.state);
  const projection = projectPoint(ctx.state, ctx.baselineState, ctx.results, ctx.priorChanges, ctx.mode);
  const ownerSet = new Set(projection.affectedTaskOwners);
  const affectedRows = rows.filter((row) => ownerSet.has(row.ownerId));
  // The reader may only require what the prompt printed: the owners of the
  // affected rows, not every task id that the family closure pulled in.
  const taskIds = new Set(affectedRows.map(({ task }) => task.id));
  const taskScope = taskScopeFor(ctx.state, projection);
  const decidedIds = affectedRows.map(({ task }) => task.id).sort();
  if (!rows.length) {
    return { changes: {}, detail: { taskCoverageIds: characters, taskScope, decidedTaskIds: [], skipped: 'no_tasks' }, fallback: false, calls: [] };
  }
  if (rows.every(({ task }) => task.status === 'achieved')) {
    return {
      changes: {},
      detail: { taskCoverageIds: characters, taskScope, decidedTaskIds: [], skipped: 'all_tasks_already_achieved' },
      fallback: false,
      calls: [],
    };
  }
  if (!affectedRows.length) {
    return {
      changes: {},
      detail: {
        taskCoverageIds: characters,
        taskScope: { ...taskScope, assertedUnchanged: 0, achievedByCharacter: [], emptyCharacters: taskScope.affectedCharacters, rejectedTaskIds: [], supports: [] },
        decidedTaskIds: [],
        skipped: 'no_affected_tasks',
      },
      fallback: false,
      calls: [],
    };
  }
  // A time-scan point has no settled facts, so the fact shortlist is empty and
  // the prompt printed no task ids at all: the stage could only answer "nothing
  // changed" and still cost 11.4 s on every automatic point (probe
  // 04-six-stage-timescan-3: 1862-char prompt, 1177 tokens, 17 completion
  // tokens). It now runs only when a pending goal is itself about time passing
  // ("等到午夜"), which is the sole case a clock can achieve a task without a
  // fact; otherwise the point records why the stage was skipped.
  if (ctx.mode === 'time_scan' && !affectedRows.some(({ task }) => task.status !== 'achieved' && TIME_GOAL_WORDS.some((word) => task.goal.includes(word)))) {
    return {
      changes: {},
      detail: {
        taskCoverageIds: characters,
        taskScope: { ...taskScope, assertedUnchanged: 0, achievedByCharacter: [], emptyCharacters: taskScope.affectedCharacters, rejectedTaskIds: [], supports: [] },
        decidedTaskIds: [],
        skipped: 'no_time_triggered_task',
      },
      fallback: false,
      calls: [],
    };
  }
  let proposerEvidence: unknown = null;
  if (ctx.options.microGoalTasks) {
    try {
      const proposal = await ctx.options.microGoalTasks({
        state: ctx.state,
        facts: resultFacts(ctx.results),
        ownerIds: projection.affectedTaskOwners,
      });
      if (proposal) {
        const allowed = proposal.achieved.filter((row) =>
          affectedRows.some(({ task, ownerId }) => task.id === row.taskId && ownerId === row.characterId));
        const changes: Record<Id, Partial<EntityDelta>> = {};
        for (const row of allowed) {
          changes[row.characterId] = {
            tasksAchieved: [...(changes[row.characterId]?.tasksAchieved ?? []), row.taskId],
          };
        }
        const newlyAchieved = [...achievedFromChanges(changes)].sort();
        const achievedByCharacter = Object.entries(changes)
          .map(([characterId, delta]) => ({ characterId, taskIds: (delta.tasksAchieved ?? []).slice().sort() }))
          .filter((row) => row.taskIds.length > 0);
        return {
          changes,
          detail: {
            taskCoverageIds: characters,
            taskScope: {
              ...taskScope,
              assertedUnchanged: affectedRows.length - newlyAchieved.length,
              achievedByCharacter,
              emptyCharacters: taskScope.affectedCharacters - achievedByCharacter.length,
              rejectedTaskIds: [],
              supports: allowed,
              goalTasks: proposal,
            },
            decidedTaskIds: decidedIds,
            newlyAchievedTaskIds: newlyAchieved,
            source: 'micro_goal_tasks',
          },
          fallback: false,
          calls: [],
        };
      }
    } catch {
      // A goal-stage failure is an abstain; the proposer and LLM stages run below.
    }
  }
  if (ctx.options.microOnly) {
    return {
      changes: {},
      detail: {
        taskCoverageIds: characters,
        taskScope: { ...taskScope, assertedUnchanged: affectedRows.length, achievedByCharacter: [], emptyCharacters: taskScope.affectedCharacters, rejectedTaskIds: [], supports: [] },
        decidedTaskIds: decidedIds,
        skipped: 'micro_only_no_change',
      },
      fallback: false,
      calls: [],
    };
  }
  if (ctx.options.microTaskProposer) {
    try {
      const proposal = await ctx.options.microTaskProposer({ state: ctx.state, facts: resultFacts(ctx.results) });
      proposerEvidence = proposal;
      if (proposal?.supports.length) {
        const allowed = proposal.supports.filter((support) =>
          affectedRows.some(({ task, ownerId }) => task.id === support.taskId && ownerId === support.characterId));
        if (allowed.length) {
          const checked = await verifyTaskAchievements({
            engine: ctx.engine, state: ctx.state, results: ctx.results, options: ctx.options,
            events: ctx.groupId ? ctx.events.filter((event) => event.groupId === ctx.groupId) : [],
          }, allowed);
          const accepted = checked.judgments.filter((row) => row.satisfied === 'yes');
          if (accepted.length) {
            const changes: Record<Id, Partial<EntityDelta>> = {};
            for (const row of accepted) {
              changes[row.characterId] = {
                tasksAchieved: [...(changes[row.characterId]?.tasksAchieved ?? []), row.taskId],
              };
            }
            const newlyAchieved = [...achievedFromChanges(changes)].sort();
            const achievedByCharacter = Object.entries(changes)
              .map(([characterId, delta]) => ({ characterId, taskIds: (delta.tasksAchieved ?? []).slice().sort() }))
              .filter((row) => row.taskIds.length > 0);
            return {
              changes,
              detail: {
                taskCoverageIds: characters,
                taskScope: {
                  ...taskScope,
                  assertedUnchanged: affectedRows.length - newlyAchieved.length,
                  achievedByCharacter,
                  emptyCharacters: taskScope.affectedCharacters - achievedByCharacter.length,
                  rejectedTaskIds: allowed
                    .filter((support) => !accepted.some((row) => row.characterId === support.characterId && row.taskId === support.taskId))
                    .map((support) => ({ characterId: support.characterId, taskId: support.taskId, reason: 'verifier_rejected' })),
                  supports: allowed,
                  proposer: proposal,
                  verifier: checked.judgments,
                  verifierCached: checked.cached === true,
                },
                decidedTaskIds: decidedIds,
                newlyAchievedTaskIds: newlyAchieved,
              },
              fallback: false,
              calls: checked.calls,
            };
          }
        }
      }
    } catch {
      // A proposer failure is an abstain; the LLM tasks stage runs below.
    }
  }
  // 事实与所有待办目标的措辞零重叠 = 不可能“明确达成”；新增目标由 subtasks 阶段独立判断。
  // 与 time_scan 跳过同理：提示里一个任务编号都没有，调用只可能回“无变化”。
  const factTexts = resultFacts(ctx.results).map((fact) => fact.text);
  const shortlisted = affectedRows.some(({ task }) => task.status !== 'achieved'
    && factTexts.some((text) => sharesGoalWording(text, task.goal)));
  const globalFact = resultFacts(ctx.results).some((fact) => isGlobalFact(fact.text));
  if ((ctx.options.tasksContract ?? 'achieved') === 'achieved' && factTexts.length && !shortlisted && !globalFact) {
    return {
      changes: {},
      detail: {
        taskCoverageIds: characters,
        taskScope: { ...taskScope, assertedUnchanged: 0, achievedByCharacter: [], emptyCharacters: taskScope.affectedCharacters, rejectedTaskIds: [], supports: [] },
        decidedTaskIds: [],
        skipped: 'no_shortlisted_task',
      },
      fallback: false,
      calls: [],
    };
  }
  const prompt = buildTasksPrompt(ctx, projection.affectedTaskOwners, projection, ctx.options.tasksContract ?? 'achieved');
  // Under the 'achieved' contract, a character the prompt listed but the model
  // did not name is unchanged by default; the roster contract still requires the
  // model to name everyone.
  const defaultUnchangedFor = (ctx.options.tasksContract ?? 'achieved') === 'achieved'
    ? new Set<Id>(projection.affectedTaskOwners)
    : undefined;
  // A fact belongs to the member whose result it is; crediting another
  // character's task to it is the actor swap the real 0.6B makes (probe
  // 2026-11-11: lu's goggles fact was used to achieve caesar's bridge task).
  const factOwnerFor = new Map<string, Id>();
  const factTextFor = new Map<string, string>();
  for (const fact of resultFacts(ctx.results)) {
    factOwnerFor.set(fact.id, fact.memberId);
    factTextFor.set(fact.id, fact.text);
  }
  const factIds = new Set(resultFacts(ctx.results).map((fact) => fact.id));
  const strictSupport = ctx.options.requireTaskSupport === true;
  try {
    const answer = await callJson(ctx.engine, prompt, {
      maxTokens: stageTokens(ctx, 520),
      temperature: ctx.options.temperature ?? 0,
      timeoutMs: ctx.options.timeoutMs,
      maxPromptChars: ctx.options.maxPromptChars,
      jsonSchema: TASKS_SCHEMA,
      validate: (value) => readTaskDecisions(value, ctx.state, { strictSupport, factIds, taskIds, defaultUnchangedFor, factOwnerFor, factTextFor }),
    });
    const read = readTaskDecisions(answer.value, ctx.state, { strictSupport, factIds, taskIds, defaultUnchangedFor, factOwnerFor, factTextFor });
    let changes = read.changes;
    let acceptedSupports = read.supports;
    let rejected = read.rejected;
    let verifier: VerifierVerdict[] | null = null;
    let verifierCached = false;
    let verifierCalls: ModelCallEvidence[] = [];
    if (strictSupport && read.supports.length) {
      try {
        const checked = await verifyTaskAchievements(
          { engine: ctx.engine, state: ctx.state, results: ctx.results, options: ctx.options },
          read.supports,
        );
        verifier = checked.judgments;
        verifierCached = checked.cached === true;
        verifierCalls = checked.calls;
      } catch (error) {
        if (error instanceof JsonCallError) {
          throw new JsonCallError(error.message, [...answer.calls, ...error.calls]);
        }
        throw error;
      }
      const accepted = new Set((verifier ?? [])
        .filter((row) => row.satisfied === 'yes')
        .map((row) => `${row.characterId}:${row.taskId}`));
      const filtered: Record<Id, Partial<EntityDelta>> = {};
      for (const [ownerId, delta] of Object.entries(changes)) {
        const taskIds = (delta.tasksAchieved ?? []).filter((taskId) => accepted.has(`${ownerId}:${taskId}`));
        if (taskIds.length) filtered[ownerId] = { tasksAchieved: taskIds };
      }
      changes = filtered;
      acceptedSupports = read.supports.filter((row) => accepted.has(`${row.characterId}:${row.taskId}`));
      for (const support of read.supports) {
        if (accepted.has(`${support.characterId}:${support.taskId}`)) continue;
        const verdict = verifier?.find((row) => row.characterId === support.characterId && row.taskId === support.taskId);
        rejected = [...rejected, {
          characterId: support.characterId,
          taskId: support.taskId,
          reason: verdict?.satisfied === 'partial' ? 'condition_partial' : 'condition_not_satisfied',
        }];
      }
    }
    if (ctx.shared && Array.isArray(asRecord(answer.value).subtasks)) {
      const parsed = readSubtaskProposals(
        answer.value, ctx.state, ctx.allocator, ctx.options.maxNewTasks ?? 8,
        { facts: resultFacts(ctx.results).map((fact) => fact.text) },
      );
      // Only a non-empty merged answer short-circuits the subtask stage; an
      // empty array (which the schema always produces) used to count as an
      // answer, so the dedicated subtask prompt never ran and no point ever
      // proposed a subtask.
      if (Object.keys(parsed).length) ctx.shared.pendingSubtasks = verifier ? filterSubtasksByAccepted(parsed, changes) : parsed;
    }
    const newlyAchieved = [...achievedFromChanges(changes)];
    const achievedByCharacter = Object.entries(changes)
      .map(([characterId, delta]) => ({ characterId, taskIds: (delta.tasksAchieved ?? []).slice().sort() }))
      .filter((row) => row.taskIds.length > 0);
    return {
      changes,
      detail: {
        taskCoverageIds: characters,
        taskScope: {
          ...taskScope,
          assertedUnchanged: affectedRows.length - newlyAchieved.length,
          achievedByCharacter,
          emptyCharacters: taskScope.affectedCharacters - achievedByCharacter.length,
          rejectedTaskIds: rejected,
          supports: acceptedSupports,
          verifier: verifier ?? undefined,
          verifierCached,
          defaultedUnchanged: read.defaultedUnchanged,
          proposer: proposerEvidence,
        },
        decidedTaskIds: decidedIds,
        newlyAchievedTaskIds: newlyAchieved.sort(),
        proposer: proposerEvidence,
      },
      fallback: false,
      calls: [...answer.calls, ...verifierCalls],
    };
  } catch (error) {
    return stageFailure({ taskCoverageIds: characters, taskScope, decidedTaskIds: decidedIds }, error);
  }
}

/** The full-world task scope this stage presents and the decision granularity
 * it records. Every character with tasks appears in the prompt and must make
 * one decision; that decision covers all of the character's tasks, so silence
 * is an explicit "no task of mine changed", not a program-filled pending row. */
function taskScopeFor(state: WorldState, projection: PointProjection): {
  mode: string; characters: number; taskRows: number; excluded: string[];
  affectedCharacters: number; affectedTaskIds: Id[]; unaffectedTaskIds: Id[];
  unaffectedCharacters: Id[]; unaffectedBasis: string;
  achievedByCharacter: { characterId: Id; taskIds: Id[] }[];
  rejectedTaskIds: { characterId: Id; taskId: string; reason: string }[];
  supports: { characterId: Id; taskId: Id; basis: string }[];
} {
  const rows = allTasks(state);
  const owners = [...new Set(rows.map((row) => row.ownerId))].sort();
  const affectedOwners = new Set(projection.affectedTaskOwners);
  return {
    mode: 'affected_projection',
    characters: owners.length,
    taskRows: rows.length,
    affectedCharacters: projection.affectedTaskOwners.length,
    affectedTaskIds: projection.affectedTasks,
    unaffectedTaskIds: projection.unaffectedTasks.map((row) => row.id),
    unaffectedCharacters: owners.filter((id) => !affectedOwners.has(id)),
    unaffectedBasis: 'owner_and_goal_outside_point',
    excluded: [],
    achievedByCharacter: [],
    rejectedTaskIds: [],
    supports: [],
  };
}

async function stageSubtasks(ctx: StageContext): Promise<StageOutcome> {
  const rows = allTasks(ctx.state);
  const characters = roster(ctx.state);
  if (!rows.length) {
    return { changes: {}, detail: { parentTaskIds: [], characterIds: characters, skipped: 'no_parent_tasks' }, fallback: false, calls: [] };
  }
  if (ctx.shared?.pendingSubtasks) {
    const changes = ctx.shared.pendingSubtasks;
    return {
      changes,
      detail: {
        parentTaskIds: rows.map(({ task }) => task.id).sort(),
        characterIds: characters,
        addedTaskIds: Object.values(changes).flatMap((delta) => (delta.subtasksAdded ?? []).map((task) => task.id)).sort(),
        source: 'merged_tasks_answer',
      },
      fallback: false,
      calls: [],
    };
  }
  const facts = resultFacts(ctx.results).map((fact) => fact.text);
  if (!facts.length) {
    // A new goal has to come from this point (subtask_not_grounded). A time-scan
    // point has no settled result at all, so the only thing the model could add
    // there is an invention: with no facts the grounding check had nothing to
    // compare against and accepted whatever came back. The automatic point is
    // half of every turn, and the real 0.6B returned an empty answer in the
    // measured one, so the stage is not asked without a fact to stand on.
    return {
      changes: {},
      detail: { parentTaskIds: [], characterIds: characters, skipped: 'no_facts_to_ground' },
      fallback: false,
      calls: [],
    };
  }
  const projection = projectPoint(ctx.state, ctx.baselineState, ctx.results, ctx.priorChanges, ctx.mode);
  if (!projection.affectedTaskOwners.length) {
    return {
      changes: {},
      detail: {
        parentTaskIds: [],
        characterIds: characters,
        subtaskScope: { mode: 'affected_projection', affectedTaskIds: [], unaffectedTaskIds: projection.unaffectedTasks.map((row) => row.id) },
        skipped: 'no_affected_subtasks',
      },
      fallback: false,
      calls: [],
    };
  }
  if (ctx.options.microSubtasks) {
    try {
      const proposal = await ctx.options.microSubtasks({
        state: ctx.state,
        facts: resultFacts(ctx.results),
        ownerIds: projection.affectedTaskOwners,
      });
      if (proposal) {
        const subtaskRejections: { parentTaskId: string; goal: string; reason: string }[] = [];
        const changes = readSubtaskProposals(
          { subtasks: proposal.subtasks.map((row) => ({ parentTaskId: row.parentTaskId, goal: row.goal })) },
          ctx.state, ctx.allocator, ctx.options.maxNewTasks ?? 8,
          { facts, rejections: subtaskRejections },
        );
        return {
          changes,
          detail: {
            parentTaskIds: rows.map(({ task }) => task.id).sort(),
            characterIds: characters,
            addedTaskIds: Object.values(changes).flatMap((delta) => (delta.subtasksAdded ?? []).map((task) => task.id)).sort(),
            rejectedSubtasks: subtaskRejections,
            source: 'program',
          },
          fallback: false,
          calls: [],
        };
      }
    } catch {
      // A program proposer failure is an abstain; the LLM subtasks stage runs below.
    }
  }
  if (ctx.options.microOnly) {
    return {
      changes: {},
      detail: { parentTaskIds: rows.map(({ task }) => task.id).sort(), characterIds: characters, skipped: 'micro_only_no_change' },
      fallback: false,
      calls: [],
    };
  }
  const prompt = buildSubtasksPrompt(ctx, projection.affectedTaskOwners, projection);
  try {
    const answer = await callJson(ctx.engine, prompt, {
      maxTokens: stageTokens(ctx, 260),
      temperature: ctx.options.temperature ?? 0,
      timeoutMs: ctx.options.timeoutMs,
      maxPromptChars: ctx.options.maxPromptChars,
      jsonSchema: SUBTASKS_SCHEMA,
      validate: (value) => readSubtaskProposals(value, ctx.state, ctx.allocator, ctx.options.maxNewTasks ?? 8, { facts }),
    });
    const subtaskRejections: { parentTaskId: string; goal: string; reason: string }[] = [];
    const changes = readSubtaskProposals(answer.value, ctx.state, ctx.allocator, ctx.options.maxNewTasks ?? 8, { facts, rejections: subtaskRejections });
    return {
      changes,
      detail: {
        parentTaskIds: rows.map(({ task }) => task.id).sort(),
        characterIds: characters,
        addedTaskIds: Object.values(changes).flatMap((delta) => (delta.subtasksAdded ?? []).map((task) => task.id)).sort(),
        rejectedSubtasks: subtaskRejections,
      },
      fallback: false,
      calls: answer.calls,
    };
  } catch (error) {
    return stageFailure({ parentTaskIds: rows.map(({ task }) => task.id).sort(), characterIds: characters }, error);
  }
}

async function stagePersonality(ctx: StageContext): Promise<StageOutcome> {
  const characters = roster(ctx.state);
  if (ctx.options.microOnly) {
    if (ctx.options.personalityModel) {
      const modeled = await programPersonalityModel(ctx, characters);
      if (modeled) return modeled;
      console.info('[world-local personality] model fallback to program');
    }
    return programPersonality(ctx, characters);
  }
  const triggerIds = ctx.newAchieved.size > 0 ? [...ctx.newAchieved] : [...ctx.recoveredAchieved];
  if (!triggerIds.length) {
    return {
      changes: {},
      detail: { scannedCharacterIds: characters, triggeredByTaskIds: [], triggered: false },
      fallback: false,
      calls: [],
    };
  }
  const index = taskIndex(ctx.state);
  const triggerOwners = triggerIds.map((taskId) => index.get(taskId)?.ownerId).filter((id): id is Id => Boolean(id));
  const projection = projectPoint(ctx.state, ctx.baselineState, ctx.results, ctx.priorChanges, ctx.mode);
  const affected = new Set<Id>([
    ...triggerOwners,
    ...projection.actors,
    ...projection.sceneCharacters,
    ...projection.factEntities.filter((id) => Boolean(ctx.state.characters[id])),
  ]);
  const scanned = characters.filter((id) => affected.has(id));
  const echoFacts = resultFacts(ctx.results).map((fact) => fact.text);
  // The 0.6B copies a fact id ("<f1>") or the schema placeholder ("<人物id>")
  // into entityId; resolve it instead of aborting the point (which would drop
  // task progress). A single trigger owner makes the placeholder unambiguous.
  const factOwners = new Map(resultFacts(ctx.results).map((fact) => [fact.id, fact.memberId] as const));
  const uniqueOwners = [...new Set(triggerIds.map((taskId) => index.get(taskId)?.ownerId).filter((id): id is Id => Boolean(id)))];
  if (uniqueOwners.length === 1) factOwners.set('人物id', uniqueOwners[0]);
  const personalityLenient: { entityId: string; op: string; droppedText: string }[] = [];
  const prompt = buildPersonalityPrompt(ctx, triggerIds, ctx.recoveredAchieved.size > 0, scanned);
  try {
    const answer = await callJson(ctx.engine, prompt, {
      maxTokens: stageTokens(ctx, 520),
      temperature: ctx.options.temperature ?? 0,
      timeoutMs: ctx.options.timeoutMs,
      maxPromptChars: ctx.options.maxPromptChars,
      jsonSchema: PERSONALITY_SCHEMA,
      validate: (value) => readDescriptionOperations(value, ctx.state, 'personality', ctx.allocator, true, new Set(scanned), echoFacts, [], [], factOwners),
    });
    const personalityRejections: { entityId: string; reason: string }[] = [];
    const changes = readDescriptionOperations(answer.value, ctx.state, 'personality', ctx.allocator, true, new Set(scanned), echoFacts, personalityRejections, personalityLenient, factOwners);
    return {
      changes,
      detail: {
        scannedCharacterIds: scanned,
        allCharacterIds: characters,
        unaffectedCharacterIds: characters.filter((id) => !affected.has(id)),
        triggeredByTaskIds: triggerIds.sort(),
        triggerBasis: ctx.recoveredAchieved.size > 0 ? 'recovered_achieved_tasks' : 'new_tasks',
        changedCharacterIds: Object.keys(changes).sort(),
        rejectedPersonality: personalityRejections.sort((left, right) => left.entityId.localeCompare(right.entityId)),
        lenientDrops: personalityLenient,
        personalityScope: { mode: 'affected_projection', affectedCharacterIds: scanned, unaffectedCharacterIds: characters.filter((id) => !affected.has(id)) },
      },
      fallback: false,
      calls: answer.calls,
    };
  } catch (error) {
    // Personality is optional: a malformed answer must not discard the task
    // achievements that were verified in the same point.
    return {
      changes: {},
      detail: {
        scannedCharacterIds: scanned, allCharacterIds: characters,
        triggeredByTaskIds: triggerIds.sort(), optionalStageError: errorText(error),
      },
      fallback: true,
      calls: error instanceof JsonCallError ? error.calls : [],
    };
  }
}

const FAILED_FACT = /（被阻止）|（没有成功）/u;
const PARTIAL_FACT = /（只完成一部分）/u;
const ACHIEVED_FACT = /（达到目的）/u;
const DANGER_FACT = /受伤|交火|枪声|危险|倒下/u;
const CARE_FACT = /救|扶|包扎|医护|安慰|帮|护送|守住/u;

/** micro-only personality: three points of the same settled signal add one
 * long-term trait; a trait not reinforced within the decay window is removed. */
function programPersonality(ctx: StageContext, characters: Id[]): StageOutcome {
  if (ctx.mode === 'time_scan') {
    return { changes: {}, detail: { scannedCharacterIds: characters, skipped: 'time_scan_no_action' }, fallback: false, calls: [] };
  }
  // One point runs this stage once per group; the ledger advances on the
  // point's own clock, so groups of one point count as one observation.
  ctx.ledger.enter(`${ctx.state.time.dateTime}#${ctx.state.time.instantOrdinal}`);
  const signals = new Map<Id, { care: boolean; dangerFail: boolean }>();
  for (const fact of resultFacts(ctx.results)) {
    if (!ctx.state.characters[fact.memberId]) continue;
    const care = ACHIEVED_FACT.test(fact.text) && CARE_FACT.test(fact.text);
    const dangerFail = FAILED_FACT.test(fact.text) && DANGER_FACT.test(fact.text);
    if (!care && !dangerFail) continue;
    const prev = signals.get(fact.memberId) ?? { care: false, dangerFail: false };
    signals.set(fact.memberId, { care: prev.care || care, dangerFail: prev.dangerFail || dangerFail });
  }
  const changes: Record<Id, Partial<EntityDelta>> = {};
  const added: Record<Id, string[]> = {};
  const removed: Record<Id, string[]> = {};
  const used = activeChangeIds(ctx.state);
  for (const actor of characters) {
    const active = activeRecords(ctx.state, 'personality', actor).filter((record) => record.active);
    const activeTexts = new Set(active.map((record) => record.text ?? '').filter(Boolean));
    for (const text of activeTexts) ctx.ledger.adopt(actor, text);
    const list: Change[] = [];
    const signal = signals.get(actor);
    if (signal) {
      for (const text of ctx.ledger.observe(actor, signal, activeTexts)) {
        added[actor] = [...(added[actor] ?? []), text];
        const change: Change = { id: ctx.allocator.changeId('personality', actor, used), text, supersedes: [] };
        used.add(change.id);
        list.push(change);
      }
    }
    const activeRows = active.map((record) => ({ id: record.id, text: record.text ?? '' }));
    for (const recordId of ctx.ledger.decay(actor, activeRows)) {
      removed[actor] = [...(removed[actor] ?? []), recordId];
      const change: Change = { id: ctx.allocator.changeId('personality', actor, used), text: null, supersedes: [recordId] };
      used.add(change.id);
      list.push(change);
    }
    if (list.length) changes[actor] = { personalityChanges: list };
  }
  return {
    changes,
    detail: { scannedCharacterIds: characters, addedTraits: added, removedTraitRecordIds: removed, source: 'program_tendency' },
    fallback: false,
    calls: [],
  };
}

/** S45: the model port decides trait add/remove; any missing or malformed
 * answer returns null so the caller records the program fallback once. */
async function programPersonalityModel(ctx: StageContext, characters: Id[]): Promise<StageOutcome | null> {
  const model = ctx.options.personalityModel;
  if (!model) return null;
  const byActor = new Map<Id, string[]>();
  for (const fact of resultFacts(ctx.results)) {
    if (!ctx.state.characters[fact.memberId]) continue;
    byActor.set(fact.memberId, [...(byActor.get(fact.memberId) ?? []), fact.text]);
  }
  const answers = new Map<Id, NonNullable<Awaited<ReturnType<typeof model>>>>();
  for (const [actor, texts] of byActor) {
    const activeTraits = activeRecords(ctx.state, 'personality', actor).filter((record) => record.active)
      .map((record) => record.text ?? '').filter(Boolean);
    let answer;
    try {
      answer = await model({ personality: personalityTextFor(ctx.state, actor), activeTraits, facts: texts });
    } catch {
      return null;
    }
    if (!answer || !Array.isArray(answer.changes)) return null;
    answers.set(actor, answer);
  }
  const changes: Record<Id, Partial<EntityDelta>> = {};
  const added: Record<Id, string[]> = {};
  const removed: Record<Id, string[]> = {};
  const rejected: Array<{ actor: Id; reason: string }> = [];
  const used = activeChangeIds(ctx.state);
  for (const [actor, answer] of answers) {
    const active = activeRecords(ctx.state, 'personality', actor).filter((record) => record.active);
    const activeById = new Map(active.map((record) => [record.id, record] as const));
    const activeTexts = new Set(active.map((record) => record.text ?? '').filter(Boolean));
    const list: Change[] = [];
    for (const raw of answer.changes.slice(0, 4)) {
      if (raw.op === 'add') {
        const text = normalizeChangeText(raw.text ?? '');
        if (!text || text.length < 2 || text.length > 24) { rejected.push({ actor, reason: 'text' }); continue; }
        if (activeTexts.has(text) || list.some((change) => change.text === text)) continue;
        const change: Change = { id: ctx.allocator.changeId('personality', actor, used), text, supersedes: [] };
        used.add(change.id);
        list.push(change);
        added[actor] = [...(added[actor] ?? []), text];
      } else if (raw.op === 'remove') {
        const record = typeof raw.recordId === 'string' ? activeById.get(raw.recordId) : undefined;
        if (!record) { rejected.push({ actor, reason: 'record' }); continue; }
        const change: Change = { id: ctx.allocator.changeId('personality', actor, used), text: null, supersedes: [record.id] };
        used.add(change.id);
        list.push(change);
        removed[actor] = [...(removed[actor] ?? []), record.id];
      } else {
        rejected.push({ actor, reason: 'op' });
      }
    }
    if (list.length) changes[actor] = { personalityChanges: list };
  }
  return {
    changes,
    detail: {
      scannedCharacterIds: characters, source: 'model_personality',
      changedCharacterIds: Object.keys(changes).sort(), addedTraits: added,
      removedTraitRecordIds: removed, rejected,
    },
    fallback: false,
    calls: [],
  };
}

const DEATH_FACT = /死亡|死了|断气|阵亡|没了呼吸|不再动弹/u;
const SUDDEN_FACT = /突然|骤然|猛地|毫无预兆|来不及|猛然/u;
const RELIEF_FACT = /获救|脱险|安全了|解除|松了口气|危险过去/u;
const THREAT_FACT = /受伤|交火|枪声|爆炸|危险|倒下|追捕|威胁/u;
const CAUTION_TRAIT = /遇事先退半步/u;
const CARE_TRAIT = /愿意照护同伴/u;

interface SanityEvent { delta: number; kind: string }

/** S37: sanity tracks event severity, not action success. Routine failure and
 * routine care settle no psychological event. */
function sanityEvent(text: string): SanityEvent {
  if (DEATH_FACT.test(text)) return { delta: -10, kind: 'death' };
  if (RELIEF_FACT.test(text)) return { delta: 3, kind: 'relief' };
  if (THREAT_FACT.test(text)) {
    if (SUDDEN_FACT.test(text)) return { delta: -5, kind: 'sudden_threat' };
    if (FAILED_FACT.test(text) || PARTIAL_FACT.test(text)) return { delta: -1, kind: 'expected_danger' };
    return { delta: 0, kind: 'danger_handled' };
  }
  return { delta: 0, kind: 'none' };
}

/** Appraisal: a cautious trait and low sanity amplify threats, a care trait
 * amplifies a death. These are proxies, not relationship values. */
function appraiseSanity(state: WorldState, actor: Id, event: SanityEvent): number {
  if (event.delta >= 0) return event.delta;
  let delta = event.delta;
  const traits = activeRecords(state, 'personality', actor).filter((record) => record.active)
    .map((record) => record.text ?? '').join('，');
  if (CAUTION_TRAIT.test(traits)) delta -= 1;
  if (CARE_TRAIT.test(traits) && event.kind === 'death') delta -= 2;
  if (state.characters[actor].sanity < 40) delta -= 1;
  return delta;
}

/** Personality line for a model port: initial text plus active changes. */
function personalityTextFor(state: WorldState, actor: Id): string {
  const initial = state.initial.characters[actor]?.initialPersonality ?? '';
  const active = activeRecords(state, 'personality', actor).filter((record) => record.active)
    .map((record) => record.text ?? '').filter(Boolean);
  return [initial, ...active].filter(Boolean).join('，');
}

/** micro-only sanity: an optional model decides each actor's delta from facts
 * and personality; without it (or on an invalid answer) the severity rule is
 * the recorded control arm. Clamped to 0..100; idle time-scan +1 is a game rule. */
async function programSanity(ctx: StageContext): Promise<StageOutcome> {
  const facts = resultFacts(ctx.results);
  if (ctx.mode === 'time_scan' && !facts.length) {
    const changes: Record<Id, Partial<EntityDelta>> = {};
    const values: Record<Id, number> = {};
    for (const id of Object.keys(ctx.state.characters)) {
      const current = ctx.state.characters[id].sanity;
      if (current >= 100) continue;
      const next = Math.min(100, current + 1);
      changes[id] = { sanitySet: next };
      values[id] = next;
    }
    return { changes, detail: { owners: Object.keys(values).sort(), values, source: 'program_idle_recovery' }, fallback: false, calls: [] };
  }
  const totals = new Map<Id, number>();
  const events: Record<Id, string[]> = {};
  const modelUsed = new Map<Id, string>();
  const modelAllowed = new Set<Id>();
  if (ctx.options.sanityModel) {
    const byActor = new Map<Id, string[]>();
    for (const fact of facts) {
      if (!ctx.state.characters[fact.memberId]) continue;
      byActor.set(fact.memberId, [...(byActor.get(fact.memberId) ?? []), fact.text]);
    }
    for (const [id, texts] of byActor) {
      let answer: SanityModelAnswer | null = null;
      try {
        answer = await ctx.options.sanityModel({
          currentSanity: ctx.state.characters[id].sanity,
          personality: personalityTextFor(ctx.state, id),
          facts: texts,
        });
      } catch {
        console.info(`[world-local sanity] model error ${id}`);
      }
      if (answer) {
        const delta = answer.delta;
        if (answer.update === 'no' && delta === undefined) {
          events[id] = [...(events[id] ?? []), 'model:no_update'];
          modelUsed.set(id, answer.reason ?? 'model:no_update');
          continue;
        }
        if (Number.isInteger(delta) && Math.abs(delta as number) <= 25
          && (answer.update === undefined || answer.update === 'yes')) {
          if (delta !== 0) totals.set(id, (totals.get(id) ?? 0) + (delta as number));
          events[id] = [...(events[id] ?? []), `model:${delta}`];
          modelUsed.set(id, answer.reason ?? 'model');
          continue;
        }
        if (answer.update === 'yes') {
          // The model owns the threshold; the numeric magnitude stays with the
          // program policy until a magnitude head is defensible (S49).
          modelAllowed.add(id);
          events[id] = [...(events[id] ?? []), 'model:yes'];
          continue;
        }
      }
      console.info(`[world-local sanity] model fallback ${id}`);
    }
  }
  for (const fact of facts) {
    if (!ctx.state.characters[fact.memberId]) continue;
    if (modelUsed.has(fact.memberId) && !modelAllowed.has(fact.memberId)) continue;
    const event = sanityEvent(fact.text);
    if (event.kind === 'none') continue;
    const delta = appraiseSanity(ctx.state, fact.memberId, event);
    if (!delta) continue;
    totals.set(fact.memberId, (totals.get(fact.memberId) ?? 0) + delta);
    events[fact.memberId] = [...(events[fact.memberId] ?? []), event.kind];
  }
  const changes: Record<Id, Partial<EntityDelta>> = {};
  const values: Record<Id, number> = {};
  for (const [id, delta] of totals) {
    const current = ctx.state.characters[id].sanity;
    const next = Math.max(0, Math.min(100, current + delta));
    if (next === current) continue;
    changes[id] = { sanitySet: next };
    values[id] = next;
  }
  // Every personality owner must carry its sanity recalculation; the current
  // value keeps the pair legal without inventing a psychological change.
  for (const owner of ctx.personalityOwners) {
    if (changes[owner] || !ctx.state.characters[owner]) continue;
    changes[owner] = { sanitySet: ctx.state.characters[owner].sanity };
    values[owner] = ctx.state.characters[owner].sanity;
  }
  return {
    changes,
    detail: {
      owners: Object.keys(values).sort(), values, events,
      source: modelAllowed.size ? 'model_gate_with_program_severity'
        : (modelUsed.size ? 'model_with_program_fallback' : 'program_severity'),
      modelOwners: [...modelUsed.keys()].sort(),
      modelAllowed: [...modelAllowed].sort(),
      modelReasons: Object.fromEntries(modelUsed),
    },
    fallback: false,
    calls: [],
  };
}

async function stageSanity(ctx: StageContext): Promise<StageOutcome> {
  if (ctx.options.microOnly) return await programSanity(ctx);
  const owners = [...ctx.personalityOwners].filter((id) => Boolean(ctx.state.characters[id])).sort();
  if (!owners.length) {
    return { changes: {}, detail: { owners: [], skipped: 'no_personality_change' }, fallback: false, calls: [] };
  }
  const prompt = buildSanityPrompt(ctx, owners);
  try {
    const answer = await callJson(ctx.engine, prompt, {
      maxTokens: stageTokens(ctx, 160),
      temperature: ctx.options.temperature ?? 0,
      timeoutMs: ctx.options.timeoutMs,
      maxPromptChars: ctx.options.maxPromptChars,
      jsonSchema: SANITY_SCHEMA,
      validate: (value) => readSanityValues(value, owners, ctx.state),
    });
    const values = readSanityValues(answer.value, owners, ctx.state);
    const changes: Record<Id, Partial<EntityDelta>> = {};
    for (const owner of owners) changes[owner] = { sanitySet: values[owner] };
    return {
      changes,
      detail: { owners, values },
      fallback: false,
      calls: answer.calls,
    };
  } catch (error) {
    // Personality changes and sanity values must pair. A conservative recalc
    // that keeps the current value is legal and visible; it never invents a
    // psychological change.
    const changes: Record<Id, Partial<EntityDelta>> = {};
    for (const owner of owners) changes[owner] = { sanitySet: ctx.state.characters[owner].sanity };
    const calls = error instanceof JsonCallError ? error.calls : [];
    return {
      changes,
      detail: { owners, fallback: 'current_sanity', optionalStageError: errorText(error) },
      fallback: true,
      calls,
    };
  }
}

function stageFailure(detail: Record<string, unknown>, error: unknown): StageOutcome {
  const calls = error instanceof JsonCallError ? error.calls : [];
  return {
    changes: {},
    detail: { ...detail, reason: errorText(error) },
    error: errorText(error),
    fallback: true,
    calls,
  };
}

function stageTokens(ctx: StageContext, fallback: number): number {
  return ctx.options.maxTokens?.updates ?? fallback;
}

function difference(left: Set<Id>, right: Set<Id>): Set<Id> {
  const result = new Set<Id>();
  for (const id of left) if (!right.has(id)) result.add(id);
  return result;
}

function achievedFromChanges(changes: Record<Id, Partial<EntityDelta>>): Set<Id> {
  const achieved = new Set<Id>();
  for (const delta of Object.values(changes)) for (const taskId of delta.tasksAchieved ?? []) achieved.add(taskId);
  return achieved;
}

function latestPersonalityOwners(state: WorldState): Set<Id> {
  let latest = -1;
  for (const id of Object.keys(state.characters)) {
    for (const record of state.characters[id].personalityChanges) {
      if (record.active) latest = Math.max(latest, record.sourceSequence);
    }
  }
  const owners = new Set<Id>();
  if (latest < 0) return owners;
  for (const id of Object.keys(state.characters)) {
    if (state.characters[id].personalityChanges.some((record) => record.active && record.sourceSequence === latest)) owners.add(id);
  }
  return owners;
}

/** Identical first block for all six stage prompts. The runtime caches the
 * prompt prefix across calls (wllama cache_prompt), so the settled results and
 * time are read once instead of being re-prefilled by every stage. */
function sharedHeader(state: WorldState, results: Record<Id, string>): string {
  const facts = resultFacts(results);
  return [
    `当前世界时间：${state.time.dateTime}`,
    '本组结算结果（任务达成必须引用其中的编号）：',
    // The fact text names characters by display name; printing only the raw id
    // made the 0.6B credit a fact to whichever character was listed first.
    facts.length
      ? facts.map((fact) => {
        const name = state.initial.characters[fact.memberId]?.name ?? '';
        return `${fact.id} [${fact.memberId}${name ? ` ${name}` : ''}] ${fact.text}`;
      }).join(String.fromCharCode(10))
      : '（无）',
  ].join('\n');
}

/** Position and appearance are two questions about the same entity list and the
 * same settled facts, and the runtime paid two prefills for them (10.4 s + 9.1 s
 * per point on the real 0.6B). They are asked in one call and reported as two
 * stages; the appearance stage reuses this answer instead of calling again. */
/** Structural check of the merged answer: both halves must be arrays of the
 * shapes the two separate stages accept. */
function validateSceneAnswer(value: unknown, state: WorldState): void {
  const payload = asRecord(value);
  const positions = positionsOfSceneAnswer(payload);
  if (!Array.isArray(positions)) throw new Error('positions must be an array');
  readPositionChanges({ changes: positions }, state);
  if (payload.appearances != null && !Array.isArray(payload.appearances)) throw new Error('appearances must be an array');
}

/** The merged answer's two halves. A model (or a recorded older answer) may
 * still use the single-stage names, so `changes` is read as positions and a
 * missing `appearances` key means "not answered here": the appearance stage then
 * asks its own question instead of silently recording "no change". */
function positionsOfSceneAnswer(payload: Record<string, unknown>): unknown {
  return payload.positions ?? payload.changes;
}

function buildScenePrompt(
  state: WorldState,
  results: Record<Id, string>,
  positionIds: Id[],
  appearanceIds: Id[],
): string {
  const allMovable = movableIds(state);
  const listed = allMovable.filter((id) => positionIds.includes(id));
  const entities = listed.map((id) => `- ${positionLineFor(state, id)}`);
  const sampleId = listed.find((id) => state.characters[id]) ?? listed[0] ?? '';
  const sampleContainer = state.characters[sampleId]?.position.containerId
    ?? state.items[sampleId]?.position.containerId
    ?? allEntityIds(state)[0] ?? '';
  const allIds = allEntityIds(state);
  const looks = allIds.filter((id) => appearanceIds.includes(id));
  const tail = Math.max(20, Math.min(88, Math.floor(2400 / Math.max(1, looks.length))));
  const lookLines = looks.map((id) => appearanceLine(state, id, { compactTail: tail }));
  return [
    sharedHeader(state, results),
    '你是中文跑团游戏的位置结算器，同一次回答里顺带结算外貌。只输出 JSON，不要解释。',
    '第一部分：位置。下面只列本轮可能受影响的可移动实体（人物和物品）的当前位置；未列出的由程序记录为依赖未触发，不要为它们写判断。根据本组结算结果，判断哪些实体改变了位置；没有移动就不要列出。',
    '- entityId 必须是下面实体之一；containerId 必须是已登记实体 id；slotId 只能填该容器的槽位 id；relativeTo 只能指向同一地点的实体。',
    '- 不要新增地点、物品或人物；不要重复列出同一实体。位置变化是同时发生的，最终结构不能成环。',
    '可移动实体：',
    ...entities,
    '地点和容器（id=名字，槽位）：',
    ...containerCatalog(state),
    '第二部分：外貌。下面只列本轮可能受影响的实体（人物、物品、地点）；未列出的不要写判断。判断是否需要新增、解除或替换外貌变化；没有变化就留空。',
    '- 不能修改初始外貌；remove/replace 只能用 recordIds 引用该实体已有的有效变化 id。',
    '- add 的 text 必须非空，recordIds 为空；replace 的 text 必须与旧文本不同；remove 的 text 为 null。',
    '- 同一个有效记录不能被重复 keep/remove/replace；如果一个实体有操作，它的全部有效记录都必须被 keep 或替换/解除覆盖，否则整段拒绝。',
    '- 不要新增实体；没有实际变化就不要写，不要为了凑变化而改写。',
    '外貌：',
    ...lookLines,
    `输出 {"positions":[{"entityId":"${sampleId}","containerId":"${sampleContainer}"}],"appearances":[]}；` +
      '进入槽位再加 "slotId"（必须是该容器的槽位 id），贴在某实体旁再加 "relativeTo"；' +
      '外貌操作用 {"entityId":"实体id","op":"keep|add|remove|replace","recordIds":[],"text":null} 写进 appearances；两边都没有变化输出 {"positions":[],"appearances":[]}。',
  ].join(String.fromCharCode(10));
}

function buildPositionPrompt(state: WorldState, results: Record<Id, string>, onlyIds?: Id[]): string {
  const allMovable = movableIds(state);
  const listed = onlyIds ? allMovable.filter((id) => onlyIds.includes(id)) : allMovable;
  const entities = listed.map((id) => `- ${positionLineFor(state, id)}`);
  // The example shows a real CHARACTER id, not `listed[0]`: movableIds sorts
  // items before characters, so the template used to read
  // {"entityId":"goggles_lu","containerId":"lu"}. The real 0.6B copied that
  // example verbatim and never moved the character the fact named, even when
  // the fact was a plain walk into an existing room.
  const sampleId = listed.find((id) => state.characters[id]) ?? listed[0] ?? '';
  const sampleContainer = state.characters[sampleId]?.position.containerId
    ?? state.items[sampleId]?.position.containerId
    ?? allEntityIds(state)[0] ?? '';
  return [
    sharedHeader(state, results),
    '你是中文跑团游戏的位置结算器。只输出 JSON，不要解释。',
    onlyIds
      ? '下面只列本轮可能受影响的可移动实体（人物和物品）的当前位置；未列出的由程序记录为依赖未触发，不要为它们写判断。根据本组结算结果，判断哪些实体改变了位置；没有移动就不要列出。'
      : '下面列出所有可移动实体（人物和物品）的当前位置。根据本组结算结果，判断哪些实体改变了位置；没有移动就不要列出。',
    '规则：',
    '- entityId 必须是下面实体之一；containerId 必须是已登记实体 id；slotId 只能填该容器的槽位 id；relativeTo 只能指向同一地点的实体。',
    '- 不要新增地点、物品或人物；不要重复列出同一实体。',
    '- 位置变化是同时发生的，最终结构不能成环。',
    '实体：',
    ...entities,
    '地点和容器（id=名字，槽位）：',
    ...containerCatalog(state),
    // The example carries only the two required fields. With slotId/relativeTo in
    // it the real 0.6B copied the example's container into slotId
    // ("containerId":"control","slotId":"lane") and the whole entry was rejected.
    `输出 {"changes":[{"entityId":"${sampleId}","containerId":"${sampleContainer}"}]}；` +
      '进入槽位再加 "slotId"（必须是该容器的槽位 id），贴在某实体旁再加 "relativeTo"；没有变化输出 {"changes":[]}。',
  ].join('\n');
}

function positionLineFor(state: WorldState, id: Id): string {
  const name = state.initial.characters[id]?.name ?? state.initial.items[id]?.name ?? id;
  const entity = state.characters[id] ?? state.items[id];
  const position = entity.position;
  const base = `${position.containerId}${position.slotId ? `/${position.slotId}` : ''}`;
  const relative = position.relativeTo
    ? `~${position.relativeTo.relation}:${position.relativeTo.entityId}`
    : '';
  return `${id}=${name}@${base}${relative}`;
}

function containerCatalog(state: WorldState): string[] {
  // The catalog is reference data for the whole roster (116 entities, ~3.4k
  // chars, the largest block in the position prompt). Two forms carry no
  // information and cost prefill on every call: `[]` for the 67 slotless items
  // and the same five body slots printed for all 14 characters. Print the shared
  // character slot set once and leave empty brackets out; every id and every
  // non-empty slot id is still listed exactly once.
  const slotIds = (id: Id): string[] => (state.initial.locations[id]?.slots
    ?? state.initial.items[id]?.slots
    ?? state.initial.characters[id]?.slots
    ?? []).map((slot) => slot.id);
  const characterSlots = Object.keys(state.initial.characters).map((id) => slotIds(id).join(','));
  const sharedCharacterSlots = characterSlots.length > 0
    && characterSlots.every((row) => row === characterSlots[0]) && characterSlots[0]
    ? characterSlots[0] : null;
  const lines: string[] = [];
  for (const id of allEntityIds(state)) {
    const name = state.initial.locations[id]?.name ?? state.initial.items[id]?.name ?? state.initial.characters[id]?.name ?? id;
    const slots = slotIds(id);
    const isCharacter = Boolean(state.initial.characters[id]);
    // A slotless item cannot hold anything, and the world never uses one as a
    // container; 67 of the 74 items are slotless and their lines were 1.7k of
    // the position prompt's 3.1k characters. The catalogue is prefill paid on
    // every point, so only real containers (locations, characters, items with
    // slots) are listed now.
    if (!isCharacter && !state.initial.locations[id] && !slots.length) continue;
    if (isCharacter && sharedCharacterSlots) {
      lines.push(`${id}=${name}`);
      continue;
    }
    lines.push(`${id}=${name}${slots.length ? `[${slots.join(',')}]` : ''}`);
  }
  if (sharedCharacterSlots) lines.push(`人物槽位统一为：${sharedCharacterSlots}`);
  return lines;
}

/** A fact that names a known place right after a movement word. The real 0.6B
 * answered "路明非…走进演习观察席" with {"changes":[]} (or copied the example's
 * current container), so the player's walk was silently dropped and every later
 * stage kept the old room. The check is literal: an existing location name plus
 * a movement word in the fact text, and the actor's answer must move them. */
const MOVE_WORDS = ['走进', '走入', '走到', '走向', '进入', '来到', '回到', '退回', '退到', '跑到', '冲向', '赶到', '爬上', '走下', '钻出', '穿过'] as const;

export function destinationOfFact(state: WorldState, text: string): { locationId: Id; name: string; at: number } | null {
  if (!MOVE_WORDS.some((word) => text.includes(word))) return null;
  const matched = matchLocation(state, text);
  return matched ? { locationId: matched.id, name: matched.name, at: matched.at } : null;
}

function missingMoves(state: WorldState, results: Record<Id, string>,
                     changes: Record<Id, Partial<EntityDelta>>): { factId: string; entityId: Id; text: string; locationId: Id; name: string }[] {
  const missing = [];
  for (const fact of resultFacts(results)) {
    const destination = destinationOfFact(state, fact.text);
    if (!destination) continue;
    const entity = state.characters[fact.memberId];
    if (!entity) continue;
    // The fact belongs to one member, but the sentence may describe somebody
    // else walking ("诺诺走进钟楼" inside lu's result). Only demand a move when
    // the member is named before the place in their own fact.
    const name = state.initial.characters[fact.memberId]?.name ?? '';
    const at = name ? fact.text.indexOf(name) : -1;
    if (at < 0 || at > destination.at) continue;
    if (entity.position.containerId === destination.locationId) continue;
    // A no-op "move" to the room they are already in (the example's container)
    // does not satisfy the fact either: the walk has to reach the named place.
    if (changes[fact.memberId]?.positionSet?.containerId === destination.locationId) continue;
    missing.push({ factId: fact.id, entityId: fact.memberId, text: fact.text, locationId: destination.locationId, name: destination.name });
  }
  return missing;
}

interface PositionRead {
  changes: Record<Id, Partial<EntityDelta>>;
  rejected: { entityId: string; reason: string }[];
  relativeDropped: { entityId: string; target: string }[];
}

/** Reject a single bad position entry instead of discarding the whole stage.
 * The 21c3 trace invented lane/slot_waist: the model's other valid entries
 * (here a real lane move) must survive, and the invalid one stays in evidence. */
function roomOf(state: WorldState, id: Id): Id | null {
  const seen = new Set<Id>();
  let node: Id | null = id;
  while (node != null && !state.locations[node]) {
    if (seen.has(node)) return null;
    seen.add(node);
    const entity: { position?: { containerId?: Id } } | undefined = state.characters[node] ?? state.items[node];
    node = entity?.position?.containerId ?? null;
  }
  return node;
}

function readPositionChanges(value: unknown, state: WorldState, onlyIds?: Set<Id>): PositionRead {
  const rows = asRecord(value).changes;
  if (!Array.isArray(rows)) throw new Error('changes must be an array');
  const movable = new Set(movableIds(state));
  const known = new Set(allEntityIds(state));
  const seen = new Set<Id>();
  const changes: Record<Id, Partial<EntityDelta>> = {};
  const rejected: PositionRead['rejected'] = [];
  const relativeDropped: PositionRead['relativeDropped'] = [];
  for (const raw of rows) {
    try {
      if (!isRecord(raw)) throw new Error('change must be an object');
      const rawEntityId = asString(raw.entityId);
      const entityId = resolveEntityId(state, rawEntityId);
      if (!entityId) throw new Error(referenceError(state, rawEntityId, 'entity', movableIds(state)[0]));
      if (!movable.has(entityId)) throw new Error(`position entity is not movable: ${rawEntityId}${entityId !== rawEntityId ? ` (${entityId})` : ''}`);
      if (onlyIds && !onlyIds.has(entityId)) continue;
      if (seen.has(entityId)) throw new Error(`duplicate position change: ${entityId}`);
      seen.add(entityId);
      const position = positionFromRow(raw);
      if (!position) throw new Error(`invalid position for ${entityId}`);
      const rawContainerId = position.containerId;
      const containerId = resolveEntityId(state, rawContainerId);
      if (!containerId) throw new Error(referenceError(state, rawContainerId, 'entity', sampleContainerId(state)));
      position.containerId = containerId;
      if (!known.has(position.containerId)) throw new Error(`unknown container ${rawContainerId}${containerId !== rawContainerId ? ` (${containerId})` : ''}`);
      if (position.containerId === entityId) throw new Error(`entity ${entityId} cannot contain itself`);
      const slots = slotsOf(state, position.containerId);
      if (position.slotId != null && !slots.some((slot) => slot.id === position.slotId)) {
        throw new Error(`slot ${position.slotId} does not belong to ${position.containerId}`);
      }
      if (position.relativeTo) {
        const rawRelativeId = position.relativeTo.entityId;
        const relativeId = resolveEntityId(state, rawRelativeId);
        if (!relativeId) throw new Error(referenceError(state, rawRelativeId, 'entity', movableIds(state)[0]));
        position.relativeTo.entityId = relativeId;
        if (!known.has(position.relativeTo.entityId)) throw new Error(`unknown relative target ${rawRelativeId}${relativeId !== rawRelativeId ? ` (${relativeId})` : ''}`);
        if (position.relativeTo.entityId === entityId) throw new Error(`entity ${entityId} cannot be relative to itself`);
        if (!RELATIONS.includes(position.relativeTo.relation)) throw new Error(`invalid relation ${position.relativeTo.relation}`);
        // A relation outside the new container's location trips the kernel;
        // keep the position, drop the decorative relation (run127 g8-t4).
        const targetRoom = roomOf(state, position.relativeTo.entityId);
        const containerRoom = roomOf(state, position.containerId);
        if (targetRoom != null && containerRoom != null && targetRoom !== containerRoom) {
          relativeDropped.push({ entityId, target: position.relativeTo.entityId });
          position.relativeTo = null;
        }
      }
      changes[entityId] = { positionSet: position };
    } catch (error) {
      // A literal placeholder is a contract error: it must trigger the repair
      // call and, if still present, abort the point. Only bad references inside
      // an otherwise usable answer are skipped per entry.
      if (errorText(error).includes('placeholder_id')) throw error;
      rejected.push({ entityId: isRecord(raw) ? asString(raw.entityId) : '?', reason: errorText(error) });
    }
  }
  return { changes, rejected, relativeDropped };
}

function sampleContainerId(state: WorldState): Id {
  return allEntityIds(state)[0] ?? '';
}

function slotsOf(state: WorldState, containerId: Id): { id: Id; label: string }[] {
  return state.initial.locations[containerId]?.slots
    ?? state.initial.items[containerId]?.slots
    ?? state.initial.characters[containerId]?.slots
    ?? [];
}

function buildDescriptionPrompt(
  state: WorldState,
  results: Record<Id, string>,
  kind: 'appearance' | 'personality',
  onlyIds?: Id[],
): string {
  const allIds = kind === 'appearance' ? allEntityIds(state) : roster(state);
  const ids = onlyIds ? allIds.filter((id) => onlyIds.includes(id)) : allIds;
  // The per-line prose budget is derived from the listed set: a bigger world
  // gets shorter tails, the line set itself is never cut.
  const tail = kind === 'appearance' ? Math.max(20, Math.min(88, Math.floor(3400 / Math.max(1, ids.length)))) : 0;
  const lines = ids.map((id) => (kind === 'appearance'
    ? appearanceLine(state, id, { compactTail: tail })
    : `- ${personalityLine(state, id)}`));
  const title = kind === 'appearance' ? '外貌' : '个性';
  return [
    sharedHeader(state, results),
    `你是中文跑团游戏的${title}结算器。只输出 JSON，不要解释。`,
    onlyIds
      ? `下面只列本轮可能受影响的${kind === 'appearance' ? '实体（人物、物品、地点）' : '人物'}；未列出的由程序记录为依赖未触发，不要为它们写判断。根据结算结果，判断是否需要新增、解除或替换${title}变化。没有变化就返回空操作。`
      : `扫描下面所有${kind === 'appearance' ? '实体（人物、物品、地点）' : '人物（包括不在场人物）'}的${title}。根据结算结果，判断是否需要新增、解除或替换${title}变化。没有变化就返回空操作。`,
    '规则：',
    `- 不能修改初始${title}；remove/replace 只能用 recordIds 引用该实体已有的有效变化 id。`,
    '- add 的 text 必须非空，recordIds 为空；replace 的 text 必须与旧文本不同；remove 的 text 为 null。',
    '- 同一个有效记录不能被重复 keep/remove/replace；如果一个实体有操作，它的全部有效记录都必须被 keep 或替换/解除覆盖，否则整段拒绝。',
    '- 不要新增实体；没有实际变化就 keep，不要为了凑变化而改写。',
    kind === 'appearance' ? '实体：' : '人物：',
    ...lines,
    `输出 {"operations":[{"entityId":"${ids[0] ?? ''}","op":"keep|add|remove|replace","recordIds":[],"text":null}]}。`,
  ].join('\n');
}

function readDescriptionOperations(
  value: unknown,
  state: WorldState,
  kind: 'appearance' | 'personality',
  allocator: LocalIdAllocator,
  requireEveryEntity: boolean,
  onlyIds?: Set<Id>,
  /** Personality text must be a tendency, not the settled fact again; a text
   * that repeats a fact is dropped and reported instead of becoming a permanent
   * trait. */
  echoFacts: string[] = [],
  rejections?: { entityId: string; reason: string }[],
  lenient?: { entityId: string; op: string; droppedText: string }[],
  factOwners?: Map<string, Id>,
): Record<Id, Partial<EntityDelta>> {
  const resolvePersonalityId = (raw: string): Id | null => {
    const bare = unwrapIdBrackets(raw);
    return resolveCharacterId(state, bare) ?? factOwners?.get(bare) ?? null;
  };
  // Personality is an optional attribute: one bad row must not discard the
  // task achievements settled in the same point. Reject the row, keep the rest.
  const rejectRow = (entityId: string, reason: string): boolean => {
    if (kind !== 'personality') return false;
    rejections?.push({ entityId: entityId || '(empty)', reason });
    return true;
  };
  const rejectEntity = (entityId: string, reason: string): boolean => {
    if (kind !== 'personality') return false;
    rejections?.push({ entityId, reason });
    return true;
  };
  const payload = asRecord(value);
  let rows = payload.operations;
  if (!Array.isArray(rows) && kind === 'personality' && !Array.isArray(payload.scanned) && Array.isArray(payload.changes)) {
    // Changes-only answer: unnamed characters are unchanged by default.
    rows = payload.changes;
    requireEveryEntity = false;
  }
  if (!Array.isArray(rows) && kind === 'personality' && Array.isArray(payload.scanned)) {
    const scannedRaw = payload.scanned.map(asString);
    const changesRaw = Array.isArray(payload.changes) ? payload.changes : [];
    const changed = new Set<Id>();
    for (const raw of changesRaw) {
      if (!isRecord(raw)) throw new Error('changes entries must be objects');
      const entityId = resolvePersonalityId(asString(raw.entityId));
      if (!entityId) {
        if (rejectRow(asString(raw.entityId), 'unknown_character')) continue;
        throw new Error(referenceError(state, asString(raw.entityId), 'character', roster(state)[0]));
      }
      if (onlyIds && !onlyIds.has(entityId)) continue;
      changed.add(entityId);
    }
    const keep: Record<string, unknown>[] = [];
    for (const raw of scannedRaw) {
      const entityId = resolvePersonalityId(raw);
      if (!entityId) {
        if (rejectRow(raw, 'unknown_character')) continue;
        throw new Error(referenceError(state, raw, 'character', roster(state)[0]));
      }
      if (onlyIds && !onlyIds.has(entityId)) continue;
      if (changed.has(entityId)) continue;
      const recordIds = activeRecords(state, 'personality', entityId).filter((record) => record.active).map((record) => record.id);
      keep.push({ entityId: raw, op: 'keep', recordIds, text: null });
    }
    rows = [...keep, ...changesRaw];
  }
  if (!Array.isArray(rows)) throw new Error('operations or scanned/changes must be an array');
  const allTargets = kind === 'appearance' ? new Set(allEntityIds(state)) : new Set(roster(state));
  const targets = onlyIds ? new Set([...onlyIds].filter((id) => allTargets.has(id))) : allTargets;
  const byEntity = new Map<Id, OperationRow[]>();
  for (const raw of rows) {
    if (!isRecord(raw)) throw new Error('operation must be an object');
    const rawEntityId = asString(raw.entityId);
    const bareEntityId = unwrapIdBrackets(rawEntityId);
    const entityId = kind === 'appearance' ? resolveEntityId(state, bareEntityId) : resolvePersonalityId(rawEntityId);
    if (!entityId) {
      if (rejectRow(rawEntityId, 'unknown_character')) continue;
      throw new Error(referenceError(state, rawEntityId, kind === 'appearance' ? 'entity' : 'character', [...targets][0]));
    }
    if (!targets.has(entityId)) continue;
    if (!allTargets.has(entityId)) {
      if (rejectRow(rawEntityId, 'not_a_character')) continue;
      throw new Error(`operation targets an unknown ${kind === 'appearance' ? 'entity' : 'character'}: ${rawEntityId}${entityId !== rawEntityId ? ` (${entityId})` : ''}`);
    }
    const op = asString(raw.op);
    if (!OPS.has(op)) {
      if (rejectRow(entityId, `invalid_operation:${op || '?'}`)) continue;
      throw new Error(`invalid operation ${op || '?'} for ${entityId}`);
    }
    let recordIds = Array.isArray(raw.recordIds) ? raw.recordIds.map(asString).filter(Boolean) : null;
    if (recordIds && op === 'add') {
      // The 0.6B copies the shape's id field into recordIds ("<lu>"). An `add`
      // cannot supersede anything, and an id that does not exist cannot be a
      // record: drop those copies; a real record id on `add` is still an error.
      const known = new Set(activeRecords(state, kind, entityId).filter((record) => record.active).map((record) => record.id));
      recordIds = recordIds.filter((id) => known.has(unwrapIdBrackets(id)));
    }
    if (!recordIds) {
      if (rejectRow(entityId, 'recordIds_not_array')) continue;
      throw new Error(`recordIds must be an array for ${entityId}`);
    }
    let text = raw.text == null ? null : asString(raw.text);
    // A 0.6B often writes the current text next to `keep` (or next to `remove`).
    // The op is unambiguous and the text is redundant there; failing the whole
    // point 88 s in (09's 'keep cannot add text for spare_mag1') is not worth it.
    // The dropped text stays in evidence, never in state.
    if ((op === 'keep' || op === 'remove') && text != null && text !== '') {
      lenient?.push({ entityId, op, droppedText: text });
      text = null;
    }
    const invalidRow = op === 'add' && !text ? 'add_without_text'
      : op === 'add' && recordIds.length ? 'add_with_records'
        : op === 'remove' && !recordIds.length ? 'remove_without_records'
          : op === 'replace' && !text ? 'replace_without_text'
            : op === 'replace' && !recordIds.length ? 'replace_without_records' : null;
    if (invalidRow) {
      if (rejectRow(entityId, invalidRow)) continue;
      throw new Error(`${invalidRow.replace(/_/g, ' ')} for ${entityId}`);
    }
    const list = byEntity.get(entityId) ?? [];
    list.push({ op: op as OperationRow['op'], recordIds, text });
    byEntity.set(entityId, list);
  }
  // The personality prompt says unnamed characters are unchanged; missing
  // entries are the default, not a reason to reject the whole point.
  if (requireEveryEntity && kind !== 'personality') {
    for (const id of targets) if (!byEntity.has(id)) throw new Error(`personality scan omitted ${id}`);
  }
  const used = activeChangeIds(state);
  const changes: Record<Id, Partial<EntityDelta>> = {};
  for (const [entityId, ops] of byEntity) {
    try {
      const active = activeRecords(state, kind, entityId).filter((record) => record.active);
      const activeIds = new Set(active.map((record) => record.id));
      const covered = new Set<Id>();
      const generated: { change: Change; oldTexts: string[] }[] = [];
      for (const op of ops) {
        for (const recordId of op.recordIds) {
          if (!activeIds.has(recordId)) throw new Error(`${entityId} has no active record ${recordId}`);
          if (covered.has(recordId)) throw new Error(`${entityId} record ${recordId} is covered twice`);
          covered.add(recordId);
        }
        if (op.op === 'keep') continue;
        if (kind === 'personality' && op.text && echoFacts.some((fact) => repeatsText(op.text as string, fact))) {
          rejections?.push({ entityId, reason: 'personality_echoes_fact' });
          continue;
        }
        if (kind === 'personality' && op.text && namesWorldEntity(state, op.text as string)) {
          // The real 0.6B stored "护目镜戴好并确认镜片无裂纹" as a personality change:
          // a compressed event sentence, not a tendency. A trait that names a
          // character, item or place is the event again, so it is dropped. The
          // prompt already forbids names; this is the structural enforcement.
          rejections?.push({ entityId, reason: 'personality_names_entity' });
          continue;
        }
        if (kind === 'personality' && op.text && /[<>]/u.test(op.text as string)) {
          // 0.6B 曾把 "<...>" 占位符文本入库；尖括号即占位残留。
          rejections?.push({ entityId, reason: 'personality_placeholder_text' });
          continue;
        }
        const supersedes = op.op === 'remove' || op.op === 'replace' ? [...op.recordIds] : [];
        const change: Change = {
          id: allocator.changeId(kind, entityId, used),
          text: op.op === 'remove' ? null : op.text,
          supersedes,
        };
        used.add(change.id);
        generated.push({
          change,
          oldTexts: active.filter((record) => supersedes.includes(record.id)).map((record) => record.text).filter((text): text is string => Boolean(text)),
        });
      }
      if (activeIds.size > 0 && covered.size !== activeIds.size) {
        // An add never supersedes a record; implicit keep keeps it visible.
        if (kind === 'appearance') {
          for (const id of activeIds) if (!covered.has(id)) covered.add(id);
        } else {
          throw new Error(`${entityId} record operation coverage incomplete`);
        }
      }
      const remaining = active
        .filter((record) => !covered.has(record.id))
        .map((record) => record.text)
        .filter((text): text is string => Boolean(text));
      const seenTexts = new Set(remaining.map(normalizeChangeText));
      for (const { change, oldTexts } of generated) {
        if (change.text == null) continue;
        const normalized = normalizeChangeText(change.text);
        if (!normalized) throw new Error(`${entityId} has empty ${kind} text`);
        if (seenTexts.has(normalized)) throw new Error(`${entityId} ${kind} operation makes no effective change`);
        for (const oldText of oldTexts) if (sameChangeText(oldText, change.text)) {
          throw new Error(`${entityId} ${kind} replacement repeats an old record`);
        }
        seenTexts.add(normalized);
      }
      if (generated.length) {
        changes[entityId] = kind === 'appearance'
          ? { appearanceChanges: generated.map(({ change }) => change) }
          : { personalityChanges: generated.map(({ change }) => change) };
      }
    } catch (error) {
      if (!rejectEntity(entityId, errorText(error))) throw error;
    }
  }
  return changes;
}

function buildTasksPrompt(
  ctx: StageContext,
  ownerIds: Id[],
  projection: PointProjection,
  contract: 'roster' | 'achieved' = 'roster',
): string {
  const keys = taskKeyIndex(ctx.state);
  // Characters who produced a result come first: the 0.6B anchors on the first
  // row it reads, and sorted ids put an uninvolved character (caesar) there.
  const factOwners = new Set(resultFacts(ctx.results).map((fact) => fact.memberId));
  const owners = [...ownerIds].sort((left, right) => {
    const rank = (id: Id) => (factOwners.has(id) ? 0 : 1);
    return rank(left) - rank(right) || left.localeCompare(right);
  });
  // Under the 'achieved' contract a character's row lists only the tasks whose
  // goal wording the settled facts mention. With six tasks per character the
  // 0.6B achieved the first id it read (lu's match task for a goggles fact); the
  // shortlist is a deterministic necessary condition, and the model still decides
  // which shortlisted task (if any) is met.
  const factTexts = resultFacts(ctx.results).map((fact) => fact.text);
  const rows = owners.map((id) => {
    if (contract !== 'achieved') return taskLine(ctx.state, id, keys);
    const shortlisted = Object.values(ctx.state.characters[id]?.tasks ?? {})
      .filter((task) => task.status !== 'achieved'
        && factTexts.some((text) => sharesGoalWording(text, task.goal)))
      .map((task) => task.id);
    return taskLine(ctx.state, id, keys, new Set(shortlisted));
  });
  const required = owners;
  const checklist = required.map((id) => `${ctx.state.initial.characters[id]?.name ?? id}(${id})`).join('、');
  // A 0.6B copies the example verbatim; a one-row example made it answer for a
  // single character. The skeleton names every required character, so copying
  // it still produces coverage for the affected set.
  const unchanged = required.map((id) => `"${id}"`).join(',');
  if (contract === 'achieved') {
    // The model asserts changes only. Listing the roster under `unchanged` made
    // a 0.6B copy the skeleton: 171/171 recorded answers named every character
    // as unchanged, no task ever became achieved, and the personality, sanity and
    // task-verifier stages therefore never ran.
    return [
      sharedHeader(ctx.state, ctx.results),
      '你是中文跑团游戏的任务判定器。只输出 JSON，不要解释。',
      `下面只列本轮可能受影响的人物和任务（${required.length} 人）；程序已按依赖投影保留其余 ${projection.unaffectedTasks.length} 条任务，未列出的人物/任务不需要判断。`,
      '规则：',
      '- achieved 只列本轮**新达成**的任务；没有达成任何任务就输出空数组。没有变化的人物不要写，程序默认他们不变。',
      '- 每个任务写成 {"characterId":"人物id","tasks":[{"taskId":"t1","basis":"f1"}]}：taskId 逐字复制该人物行开头的编号，basis 引用本轮结算结果里的 f1、f2…；只有目标确实由时间推移直接触发时才可写 basis: "time"。',
      '- characterId 必须是人物 id（如 lu、fingel），不能写 f1 这类事实编号；f1 只能出现在 basis 里。',
      '- 同一人物只能出现一次，不要在 achieved 里写两遍。',
      '- 只有结算结果明确表明目标条件已经满足，才列入 achieved；尝试、接近、部分完成、被制止、行动成功但目标未满足，都留空。',
      '- 一条事实只能用来达成它自己那位人物的任务：f1 是第一个人物的结果，只能写那个人物；除非事实正文里明确写了另一个人的名字，才可以写那个人。',
      '- 只有结算结果里明确提到该人物的事实，才可列入 achieved；不能因为时间过去就替不在场人物完成任务。',
      '- 行动结果里的 achieved 只描述那次行动，不等于任务完成；任务是否达成必须看目标本身。',
      '- 已完成的任务保持 achieved，不要重复列出；任务编号必须逐字复制，不能自己造编号。',
      '如果本组结算结果产生了新的具体目标，也可以在同一答案里给出 subtasks：',
      '- 小任务必须挂在已有任务下，parentTaskId 用行首任务编号；负责人必须是父任务的负责人；新任务一律 pending。',
      '- 没有新的具体目标就输出空数组，不要为了凑数量新增。',
      '人物和任务：',
      ...rows,
      `输出格式（尖括号里换成真实值；没有达成就是空数组）：`,
      `{"achieved":[{"characterId":"${required[0] ?? 'lu'}","tasks":[{"taskId":"t1","basis":"f1"}]}],"subtasks":[]}`,
    ].join(String.fromCharCode(10));
  }
  return [
    sharedHeader(ctx.state, ctx.results),
    '你是中文跑团游戏的任务判定器。只输出 JSON，不要解释。',
    `下面只列本轮可能受影响的人物和任务（${required.length} 人）；程序已按依赖投影保留其余 ${projection.unaffectedTasks.length} 条任务，未列出的人物/任务不需要判断，也不要为它们写 unchanged。`,
    '规则：',
    '- 每个列出的人物必须出现一次：没有变化的放进 unchanged（人物 id 或全名），有变化的放进 achieved；不能只写其中一部分，也不能两边都写。',
    '- characterId 必须是人物 id（如 lu、fingel），不能写 f1 这类事实编号；f1 只能出现在 basis 里。',
    '- 同一人物只能出现一次，不能在 achieved 里写两遍。',
    '- achieved 只列本轮新达成的任务编号（每行开头的 t1、t2…）；该人物其余任务保持原状，不要逐条输出 pending。',
    '- 没有新达成就写空数组；已完成的任务保持 achieved，不能改回 pending，也不要在 achieved 里重复列出。',
    '- 只有结算结果明确表明目标已经达成，才列入 achieved；只是尝试、接近、部分完成、被制止，都保持原状。',
    '- achieved 里每个任务必须同时写 basis：引用结算结果里的 f1、f2…；只有目标确实由时间推移直接触发时才可写 basis: "time"。没有 basis 的任务不得列入。',
    '- 只有本组结算结果里明确提到该人物的事实，才可列入 achieved；结算结果没有提到的人物保持原状，不能因为时间过去就替不在场人物完成任务。',
    '- 行动结果里的 achieved 只描述那次行动，不等于任务完成；任务是否达成必须看目标本身。',
    '- 本轮是时间扫描：没有行动结果时，只有时间推移本身明确触发或到期的任务才可达成，其余保持原状。',
    '- 任务编号必须逐字复制该人物行里已有的编号，不能自己造编号；不确定就留空，不要写近似的名字。',
    '如果本组结算结果产生了新的具体目标，也可以在同一答案里给出 subtasks：',
    '- 小任务必须挂在已有任务下，parentTaskId 用行首任务编号（t1、t2…）；负责人必须是父任务的负责人；新任务一律 pending。',
    '- 没有新的具体目标就输出空数组，不要为了凑数量新增。',
    '人物和任务：',
    ...rows,
    `有任务、必须各写一条的人物（${required.length} 人）：${checklist}`,
    `输出 {"unchanged":[${unchanged}],"achieved":[],"subtasks":[]}（unchanged 列出所有没有变化的人物；achieved 只写有变化的人物，形如 {"characterId":"lu","tasks":[{"taskId":"t1","basis":"f1"}]}；每个有任务的人物必须出现一次；subtasks 只在真的有新目标时填写）。`,
  ].join('\n');
}

/** One decision per character covers all of that character's tasks. A missing
 * character is a hard coverage failure (retry, then abort the point); a missing
 * task row is not silently filled as pending because the character decision
 * itself asserts "none of my other tasks changed". */
interface TaskDecisionRead {
  changes: Record<Id, Partial<EntityDelta>>;
  rejected: { characterId: Id; taskId: string; reason: string }[];
  supports: { characterId: Id; taskId: Id; basis: string }[];
  /** Characters the prompt presented, for which the answer asserted nothing.
   * Under the 'achieved' contract that is the intended "unchanged" default; the
   * list is kept in evidence so a model that answered nothing at all is visible
   * instead of looking like a well-judged no-change point. */
  defaultedUnchanged: Id[];
}

/** One decision per character covers all of that character's tasks. Character
 * coverage is hard (retry, then abort). A task id that does not exist, is a
 * placeholder, or belongs to another character is rejected per entry and kept
 * in evidence. In product mode every new achievement must also cite the settled
 * fact it rests on (f1.. or time); a known task id alone is not proof of goal
 * satisfaction. */
/** A small model sometimes writes the whole row object into characterId
 * (`{"characterId":"fingel",...`), or a truncated fragment of it. Recover the
 * intended id deterministically; anything else stays as written. */
function repairTaskCharacterId(raw: string): string {
  const text = raw.trim();
  if (!text.startsWith('{')) return raw;
  try {
    const parsed = JSON.parse(text) as { characterId?: unknown };
    if (typeof parsed.characterId === 'string') return parsed.characterId;
  } catch { /* truncated fragment */ }
  const match = /"characterId"\s*:\s*"([^"]+)"/u.exec(text);
  return match?.[1] ?? raw;
}

function readTaskDecisions(
  value: unknown,
  state: WorldState,
  options: {
    strictSupport?: boolean;
    factIds?: Set<string>;
    taskIds?: Set<Id>;
    /** Present under the 'achieved' contract: characters the prompt listed, for
     * which an omitted answer means unchanged. */
    defaultUnchangedFor?: Set<Id>;
    /** Which member produced each result fact. A fact has an owner; crediting
     * another character's task to it without the fact naming that character is
     * the actor-swap error the real 0.6B makes. */
    factOwnerFor?: Map<string, Id>;
    /** The frozen fact text, for the name lookup above. */
    factTextFor?: Map<string, string>;
  } = {},
): TaskDecisionRead {
  const payload = asRecord(value);
  type Entry = { taskId: string; basis?: string };
  type Row = { characterId: string; entries: Entry[] };
  // A fact id (`f1`) is a member's result, not a person. Resolve it to that
  // member when the caller provided the ownership map; otherwise leave it.
  const resolveId = (raw: string): string => {
    const repaired = repairTaskCharacterId(raw);
    if (/^f\d+$/u.test(repaired)) return options.factOwnerFor?.get(repaired) ?? repaired;
    return repaired;
  };
  let decisions: Row[] | undefined;
  if (Array.isArray(payload.decisions)) {
    decisions = payload.decisions.map((raw): Row => {
      if (!isRecord(raw)) throw new Error('decision must be an object');
      const characterId = resolveId(asString(raw.characterId));
      if (!Array.isArray(raw.achieved)) throw new Error(`achieved must be an array for ${characterId}`);
      return { characterId, entries: raw.achieved.map((item) => ({ taskId: asString(item) })) };
    });
  } else if (Array.isArray(payload.unchanged) || Array.isArray(payload.achieved)) {
    const unchanged = Array.isArray(payload.unchanged) ? payload.unchanged.map(asString) : [];
    const achievedRows = Array.isArray(payload.achieved) ? payload.achieved : [];
    const named = new Set<string>();
    decisions = [];
    for (const raw of unchanged) {
      const characterId = resolveId(asString(raw));
      if (!characterId) throw new Error('unchanged must contain character ids or full names');
      if (named.has(characterId)) throw new Error(`duplicate task decision for ${characterId}`);
      named.add(characterId);
      decisions.push({ characterId, entries: [] });
    }
    for (const row of achievedRows as unknown[]) {
      if (!isRecord(row)) throw new Error('achieved entries must be objects');
      const characterId = resolveId(asString(row.characterId));
      if (!characterId) throw new Error('achieved entry needs characterId');
      if (named.has(characterId)) throw new Error(`character ${characterId} appears in both unchanged and achieved`);
      named.add(characterId);
      let entries: Entry[];
      if (Array.isArray(row.tasks)) {
        entries = row.tasks.map((item) => {
          if (!isRecord(item)) throw new Error(`task entry must be an object for ${characterId}`);
          return { taskId: asString(item.taskId), basis: asString(item.basis) };
        });
      } else if (Array.isArray(row.achieved)) {
        // Pre-support compact shape: accepted only outside product mode.
        entries = row.achieved.map((item) => ({ taskId: asString(item) }));
      } else {
        throw new Error(`achieved entry needs tasks for ${characterId}`);
      }
      decisions.push({ characterId, entries });
    }
  }
  if (!decisions) throw new Error('decisions or unchanged/achieved must be an array');
  const rows = allTasks(state).filter((row) => !options.taskIds || options.taskIds.has(row.task.id));
  const byTask = new Map(rows.map((row) => [row.task.id, row]));
  const keys = taskKeyIndex(state);
  const realByKey = new Map([...keys].map(([id, key]) => [key, id]));
  const ownerTasks = new Map<Id, Set<Id>>();
  for (const { ownerId, task } of rows) {
    const list = ownerTasks.get(ownerId) ?? new Set<Id>();
    list.add(task.id);
    ownerTasks.set(ownerId, list);
  }
  const required = [...ownerTasks.keys()].sort();
  const byCharacter = new Map<Id, Id[]>();
  const rejected: TaskDecisionRead['rejected'] = [];
  const supports: TaskDecisionRead['supports'] = [];
  for (const raw of decisions) {
    const rawCharacterId = asString(raw.characterId);
    const characterId = resolveCharacterId(state, unwrapIdBrackets(rawCharacterId));
    if (!characterId) throw new Error(referenceError(state, rawCharacterId, 'character', required[0]));
    if (!state.characters[characterId]) throw new Error(referenceError(state, rawCharacterId, 'character', required[0]));
    if (!ownerTasks.has(characterId)) {
      for (const entry of raw.entries) rejected.push({ characterId, taskId: entry.taskId, reason: 'character_has_no_tasks' });
      continue;
    }
    if (byCharacter.has(characterId)) throw new Error(`duplicate task decision for ${characterId}`);
    const seen = new Set<Id>();
    const list: Id[] = [];
    for (const entry of raw.entries) {
      const rawTaskId = entry.taskId;
      if (!rawTaskId) { rejected.push({ characterId, taskId: rawTaskId, reason: 'empty_task_id' }); continue; }
      const keyed = /^t\d+$/.test(rawTaskId) ? realByKey.get(rawTaskId) : undefined;
      if (/^t\d+$/.test(rawTaskId) && !keyed) {
        rejected.push({ characterId, taskId: rawTaskId, reason: 'unknown_task_key' });
        continue;
      }
      const taskId = keyed ?? rawTaskId;
      if (isPlaceholderId(taskId)) { rejected.push({ characterId, taskId, reason: 'placeholder_task_id' }); continue; }
      if (!byTask.has(taskId)) { rejected.push({ characterId, taskId, reason: 'unknown_task_id' }); continue; }
      const row = byTask.get(taskId)!;
      if (row.ownerId !== characterId) {
        rejected.push({ characterId, taskId, reason: `task_belongs_to_${row.ownerId}` });
        continue;
      }
      if (seen.has(taskId)) { rejected.push({ characterId, taskId, reason: 'duplicate_task_id' }); continue; }
      seen.add(taskId);
      if (row.task.status === 'achieved') continue;
      if (options.strictSupport) {
        if (!entry.basis) { rejected.push({ characterId, taskId, reason: 'missing_support' }); continue; }
        if (entry.basis !== 'time' && !options.factIds?.has(entry.basis)) {
          rejected.push({ characterId, taskId, reason: 'unknown_support' });
          continue;
        }
        if (entry.basis !== 'time' && options.factOwnerFor && options.factTextFor) {
          const owner = options.factOwnerFor.get(entry.basis);
          const text = options.factTextFor.get(entry.basis) ?? '';
          const name = state.initial.characters[characterId]?.name ?? '';
          const named = (name.length > 0 && text.includes(name)) || text.includes(characterId);
          if (owner && owner !== characterId && !named) {
            rejected.push({ characterId, taskId, reason: `support_belongs_to_${owner}` });
            continue;
          }
          // Necessary condition only: the cited fact must mention something the
          // goal is about. The 0.6B verifier approves any pairing (real probe
          // 2026-11-11: lu's goggles fact "satisfied" lu's match task), so a fact
          // that shares no wording with the goal never reaches the verifier.
          // Paraphrased true achievements may be dropped; false ones may not pass.
          if (text && !sharesGoalWording(text, row.task.goal)) {
            rejected.push({ characterId, taskId, reason: 'support_does_not_mention_goal' });
            continue;
          }
        }
      }
      list.push(taskId);
      if (options.strictSupport && entry.basis) supports.push({ characterId, taskId, basis: entry.basis });
    }
    byCharacter.set(characterId, list);
  }
  const missing = required.filter((id) => !byCharacter.has(id));
  const defaultedUnchanged: Id[] = [];
  if (missing.length) {
    const defaultFor = options.defaultUnchangedFor;
    const undeclared = defaultFor ? missing.filter((id) => !defaultFor.has(id)) : missing;
    if (undeclared.length) {
      throw new Error(`task character coverage incomplete: ${byCharacter.size}/${required.length}; missing ${undeclared.join(',')}`);
    }
    // The 'achieved' contract: the model asserts changes, the program applies
    // "unchanged" to every character it presented but the model did not name.
    for (const id of missing) {
      byCharacter.set(id, []);
      defaultedUnchanged.push(id);
    }
  }
  if (options.strictSupport) {
    const unsupported = rejected.filter((row) => row.reason === 'missing_support' || row.reason === 'unknown_support');
    if (unsupported.length) {
      const list = unsupported.map((row) => `${row.characterId}:${row.taskId}:${row.reason}`).join(',');
      throw new Error(`task_support_incomplete:${list}; 每个新达成任务必须引用结算结果里的 f1、f2… 或 time`);
    }
  }
  const changes: Record<Id, Partial<EntityDelta>> = {};
  for (const [ownerId, taskIds] of byCharacter) {
    if (taskIds.length) changes[ownerId] = { tasksAchieved: taskIds.sort() };
  }
  return { changes, rejected, supports, defaultedUnchanged };
}

/** How much of a task goal's wording the settled fact repeats. A deterministic
 * necessary condition, never a decision: the model verifier still decides
 * whether the goal is met. Measured pairs (2026-11-11): lu's goggles fact vs the
 * goggles goal 0.50+; the same fact vs lu's match goal 0.07. */
export function goalWordingOverlap(factText: string, goal: string): number {
  const clean = (text: string) => text.replace(/[^一-鿿A-Za-z0-9]/g, '');
  const left = clean(factText);
  const right = clean(goal);
  if (!left || !right) return 0;
  if (left.includes(right) || right.includes(left)) return 1;
  const grams = (text: string) => {
    const set = new Set<string>();
    for (let index = 0; index + 2 <= text.length; index += 1) set.add(text.slice(index, index + 2));
    return set;
  };
  const goalGrams = grams(right);
  if (!goalGrams.size) return 0;
  let shared = 0;
  for (const gram of grams(left)) if (goalGrams.has(gram)) shared += 1;
  return shared / goalGrams.size;
}
const GOAL_WORDING_MIN = 0.2;
export function sharesGoalWording(factText: string, goal: string): boolean {
  return goalWordingOverlap(factText, goal) >= GOAL_WORDING_MIN;
}

/** Does a personality text name a character or item? Literal lookup on the
 * state's own names, never a semantic judgement. Places are deliberately not
 * checked: "开始留意远处的动静" is a trait, and "远处" is also a room name. */
function namesWorldEntity(state: WorldState, text: string): boolean {
  const names: string[] = [];
  for (const space of [state.initial.characters, state.initial.items]) {
    for (const entry of Object.values(space ?? {})) {
      const name = (entry as { name?: string } | undefined)?.name ?? '';
      if (name.length >= 2) names.push(name);
      // "路明非的护目镜" is also named "护目镜" in prose; the core after the
      // possessor is a literal part of the state name, not a guess.
      const core = name.split("的").pop() ?? "";
      if (core.length >= 2 && core !== name) names.push(core);
    }
  }
  return names.some((name) => text.includes(name));
}

function buildSubtasksPrompt(ctx: StageContext, ownerIds: Id[] = roster(ctx.state), projection?: PointProjection): string {
  const keys = taskKeyIndex(ctx.state);
  // The subtask stage needs the parent task's id, owner and goal — not the
  // owner's appearance, personality or position, which `taskLine` also prints.
  // Those lines were most of a 1.3k-token prompt that cost 16.6 s a point and
  // returned an empty array in five measured points.
  const rows = [...ownerIds].sort().map((id) => {
    const name = ctx.state.initial.characters[id]?.name ?? id;
    const tasks = Object.values(ctx.state.characters[id]?.tasks ?? {})
      .filter((task) => task.status !== 'achieved')
      .map((task) => `${keys.get(task.id) ?? task.id}：${task.goal}`);
    return `- ${name}（id=${id}）待办任务：${tasks.join('；') || '无'}`;
  });
  return [
    sharedHeader(ctx.state, ctx.results),
    '你是中文跑团游戏的新增小任务判断器。只输出 JSON，不要解释。',
    `根据本组结算结果和当前任务状态，判断已有任务是否需要新增小任务。下面只列本轮可能受影响的人物；未列出的由程序记录为依赖未触发${projection ? `（其余 ${projection.unaffectedTasks.length} 条任务）` : ''}。`,
    '规则：',
    '- 小任务必须挂在已有任务下，parentTaskId 用下面行首的任务编号（t1、t2…）；负责人必须是父任务的负责人。',
    '- 新任务一律 pending，不要输出 status 或 ownerId；没有就输出空数组。',
    '- 不要为了凑数量新增任务；只有结算结果确实产生了新的具体目标时才新增。',
    '人物和任务：',
    ...rows,
    '输出 {"subtasks":[{"parentTaskId":"t1","goal":"一句话具体目标"}]}。',
  ].join('\n');
}

function readSubtaskProposals(
  value: unknown,
  state: WorldState,
  allocator: LocalIdAllocator,
  maxNewTasks: number,
  options: { facts?: string[]; rejections?: { parentTaskId: string; goal: string; reason: string }[] } = {},
): Record<Id, Partial<EntityDelta>> {
  const rows = asRecord(value).subtasks;
  if (!Array.isArray(rows)) throw new Error('subtasks must be an array');
  if (rows.length > maxNewTasks) throw new Error(`subtask_budget_exceeded:${rows.length}>${maxNewTasks}`);
  const index = taskIndex(state);
  const keys = taskKeyIndex(state);
  const realByKey = new Map([...keys].map(([id, key]) => [key, id]));
  const used = new Set<Id>([...allKnownTaskIds(state), ...allEntityIds(state)]);
  const usedGoals = new Set<string>();
  const existingGoals = new Set(allTasks(state).map(({ task }) => normalizeChangeText(task.goal)));
  const characterNames = Object.entries(state.initial.characters)
    .map(([id, character]) => [id, character.name ?? ''] as const);
  const changes: Record<Id, Partial<EntityDelta>> = {};
  for (const raw of rows) {
    if (!isRecord(raw)) throw new Error('subtask must be an object');
    const rawParent = asString(raw.parentTaskId);
    const keyedParent = /^t\d+$/.test(rawParent) ? realByKey.get(rawParent) : undefined;
    if (/^t\d+$/.test(rawParent) && !keyedParent) throw new Error(`unknown_task_key:${rawParent}`);
    const parentTaskId = keyedParent ?? rawParent;
    if (isPlaceholderId(parentTaskId)) throw new Error(referenceError(state, parentTaskId, 'task', rows[0]?.task.id));
    const parent = index.get(parentTaskId);
    if (!parent) throw new Error(referenceError(state, parentTaskId, 'task', allTasks(state)[0]?.task.id));
    const goal = asString(raw.goal);
    if (!goal) throw new Error(`subtask for ${parentTaskId} has an empty goal`);
    // A subtask that restates its parent or any existing task is not a new
    // goal; it only repeats the ledger and would make the next round look busy.
    const normalizedGoal = normalizeChangeText(goal);
    if (normalizedGoal === normalizeChangeText(parent.task.goal) || existingGoals.has(normalizedGoal)) {
      options.rejections?.push({ parentTaskId, goal, reason: 'subtask_duplicates_existing' });
      continue;
    }
    // 别人的动作不是负责任务的目标（路明非走到东回廊 → caesar 的任务）
    if (characterNames.some(([id, name]) => id !== parent.ownerId && name && goal.startsWith(name))) {
      options.rejections?.push({ parentTaskId, goal, reason: 'subtask_foreign_subject' });
      continue;
    }
    // 复述本轮事实是事件记录，不是新目标（"路明非成功翻开记录单" 曾被写成任务）
    if (options.facts?.some((fact) => goalWordingOverlap(fact, goal) >= 0.85)) {
      options.rejections?.push({ parentTaskId, goal, reason: 'subtask_restates_fact' });
      continue;
    }
    // A new goal has to come from this point: the 0.6B invented one unrelated
    // subtask ("红方确认可溪小桥的通行权") under t1 in all four probe cases,
    // including the point where nothing happened at all.
    if (options.facts && options.facts.length && !options.facts.some((fact) => sharesGoalWording(fact, goal))) {
      options.rejections?.push({ parentTaskId, goal, reason: 'subtask_not_grounded' });
      continue;
    }
    const key = `${parentTaskId}:${normalizeChangeText(goal)}`;
    if (usedGoals.has(key)) throw new Error(`duplicate subtask under ${parentTaskId}`);
    usedGoals.add(key);
    const task = {
      id: allocator.taskId(parentTaskId, used),
      ownerId: parent.ownerId,
      parentTaskId,
      goal,
      status: 'pending' as const,
    };
    used.add(task.id);
    const list = changes[parent.ownerId]?.subtasksAdded ?? [];
    list.push(task);
    changes[parent.ownerId] = { subtasksAdded: list };
  }
  return changes;
}

function buildPersonalityPrompt(ctx: StageContext, triggerIds: Id[], recovered: boolean, onlyIds?: Id[]): string {
  const index = taskIndex(ctx.state);
  const triggerLines = triggerIds.map((taskId) => {
    const row = index.get(taskId);
    return row ? `- ${row.ownerId}：${row.task.id} ${row.task.goal}` : `- ${taskId}`;
  });
  const scannedIds = onlyIds ?? roster(ctx.state);
  const scanned = scannedIds.map((id) => `"${id}"`).join(',');
  return [
    sharedHeader(ctx.state, ctx.results),
    '你是中文跑团游戏中的人物个性变化判断器。只输出 JSON，不要解释。',
    onlyIds
      ? '本轮有新任务达成。下面只列本轮可能受影响的人物；未列出的由程序记录为依赖未触发，不要为它们写判断。判断这些人物是否因达成或当前处境发生变化。'
      : '本轮有新任务达成。请扫描所有人物（包括不在场人物），判断他们的个性是否因这些达成或当前处境发生变化。',
    '规则：',
    '- 只能新增、解除或替换已有有效个性变化；不能改初始个性；remove/replace 必须用 recordIds 引用该人物已有的有效变化 id。',
    '- scanned 必须列出上面列出的人物（包括没有变化的）；程序会为 scanned 里没有出现在 changes 的人物补 keep 并带上其全部有效记录。',
    '- changes 只写真的有变化的人物操作；每个有效记录必须被 remove/replace 覆盖一次，不能重复。',
    '- 新个性文本必须与旧文本有实际差异；没有实际变化就 keep。',
    '- 个性变化只由新达成任务触发；不要因为普通动作直接改个性。',
    '- entityId 只能写人物 id（如 lu），不能写事实编号 f1/f2，也不要保留 <人物id> 占位符。',
    recovered ? '- 本次是恢复后的补判定：只考虑本轮结算结果能够支持的新达成任务，不要把以前达成的任务当成新触发。' : '',
    '触发任务：',
    ...triggerLines,
    '人物个性：',
    ...scannedIds.map((id) => `- ${personalityLine(ctx.state, id)}`),
    '- 个性变化只写一句长期倾向，12 个字以内；不要出现人名、地名、物品名，不要复述本轮发生了什么。照抄结算事实会被程序丢弃。',
    '- 如果这次经历不会改变性格，就把 changes 留空；不要为了有输出硬编一句。',
    '输出格式（尖括号里换成真实值；没有变化就输出空数组）：',
    '{"changes":[{"entityId":"<人物id>","op":"add","text":"<一句性格倾向，12字以内>"}]}',
    '没有变化的人物不要写，程序默认他们保持原样。',
  ].filter(Boolean).join('\n');
}

function buildSanityPrompt(ctx: StageContext, owners: Id[]): string {
  // No filled skeleton: printing each owner with the current value made the
  // answer a copyable "everyone unchanged".
  const skeleton = '{"sanity":[{"characterId":"<人物id>","value":<0-100 的新理智值>}]}';
  return [
    sharedHeader(ctx.state, ctx.results),
    '你是中文跑团游戏中的人物理智重算器。只输出 JSON，不要解释。',
    '下面这些人物在本轮发生了有效个性变化。请根据他们变化后的当前个性，重新给出 0-100 的整数理智值。',
    '规则：',
    '- 只为下面列出的人物输出；没有个性变化的人物不要输出。',
    '- 理智必须是 0 到 100 的整数；不要用小数、布尔或字符串。',
    '- 只依据变化后的个性和本轮已结算事实，不要新增任务、往事或心理原因。',
    ...owners.map((id) => `- ${personalityLine(ctx.state, id)}`),
    '输出格式（尖括号里换成真实值；只为上面列出的人物各写一条）：',
    skeleton,
  ].join('\n');
}

function readSanityValues(value: unknown, owners: Id[], state: WorldState): Record<Id, number> {
  const rows = asRecord(value).sanity;
  if (!Array.isArray(rows)) throw new Error('sanity must be an array');
  const expected = new Set(owners);
  const seen = new Set<Id>();
  const values: Record<Id, number> = {};
  for (const raw of rows) {
    if (!isRecord(raw)) throw new Error('sanity row must be an object');
    const rawCharacterId = asString(raw.characterId);
    const characterId = resolveCharacterId(state, unwrapIdBrackets(rawCharacterId));
    if (!characterId) throw new Error(referenceError(state, rawCharacterId, 'character', owners[0]));
    if (!expected.has(characterId)) throw new Error(`sanity for a character without a personality change: ${rawCharacterId}${characterId !== rawCharacterId ? ` (${characterId})` : ''}`);
    if (seen.has(characterId)) throw new Error(`duplicate sanity for ${characterId}`);
    seen.add(characterId);
    const value = asInteger(raw.value);
    if (value == null || value < 0 || value > 100) throw new Error(`sanity must be an integer 0..100 for ${characterId}`);
    values[characterId] = value;
  }
  for (const owner of owners) if (!seen.has(owner)) throw new Error(`missing sanity for ${owner}`);
  return values;
}

function resultText(results: Record<Id, string>): string {
  return Object.entries(results).map(([id, text]) => `${id}：${text}`).join('；');
}
