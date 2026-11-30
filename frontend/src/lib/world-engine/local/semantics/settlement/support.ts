/** Read-only state projections and local id allocation for settlement.
 *
 * Nothing in this file is a second state authority: projectStage() is used
 * only to compose the next stage's prompt and to reject candidates before the
 * controller's own preview_point calls applyPoint on the authoritative copy.
 */
import type { Change, EntityDelta, Id, Json, Position, StoredChange, Task, WorldState } from '../../../types';
import { applyPoint, buildTimelinePoint, clone, stateDigest } from '../../state';
import { activeText, locationName } from '../../prompt';

export const SETTLEMENT_STAGES = ['position', 'appearance', 'tasks', 'subtasks', 'personality', 'sanity'] as const;
export type SettlementStage = typeof SETTLEMENT_STAGES[number];

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function asRecord(value: unknown): Record<string, unknown> {
  return isRecord(value) ? value : {};
}

export function asString(value: unknown): string {
  return typeof value === 'string' ? value.trim() : '';
}

export function asIdList(value: unknown): Id[] {
  return Array.isArray(value) ? value.filter((item): item is Id => typeof item === 'string' && item.trim().length > 0) : [];
}

export function asNumber(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

export function asInteger(value: unknown): number | null {
  return typeof value === 'number' && Number.isInteger(value) ? value : null;
}

export function toJson(value: unknown): Json {
  return JSON.parse(JSON.stringify(value)) as Json;
}

export function errorText(error: unknown): string {
  return error instanceof Error ? `${error.name}: ${error.message}` : String(error);
}

export function stripCodeFence(raw: string): string {
  return raw.trim().replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/i, '').trim();
}

/** Parse the first complete JSON object/array in a free-form answer. Small
 * models often add a short lead-in even when constrained; the controller's
 * JSON decoder stays the final gate for its own tasks, but this lane needs to
 * inspect semantic coverage before returning a candidate. */
export function parseJsonValue(raw: string): unknown {
  const text = stripCodeFence(raw);
  const objectStart = text.indexOf('{');
  const arrayStart = text.indexOf('[');
  let start = -1;
  let close = '';
  if (objectStart >= 0 && (arrayStart < 0 || objectStart < arrayStart)) {
    start = objectStart;
    close = '}';
  } else if (arrayStart >= 0) {
    start = arrayStart;
    close = ']';
  }
  if (start < 0) throw new Error('model output is not JSON');
  // The first BALANCED object, not the last closing brace: a model that keeps
  // talking after its JSON (WebLLM 4B does) would otherwise make the slice
  // include prose and fail the parse.
  const open = close === '}' ? '{' : '[';
  let depth = 0;
  let inString = false;
  let escaped = false;
  let end = -1;
  for (let index = start; index < text.length; index += 1) {
    const char = text[index];
    if (inString) {
      if (escaped) escaped = false;
      else if (char === '\\') escaped = true;
      else if (char === '"') inString = false;
      continue;
    }
    if (char === '"') { inString = true; continue; }
    if (char === open) depth += 1;
    else if (char === close) {
      depth -= 1;
      if (depth === 0) { end = index; break; }
    }
  }
  if (end <= start) throw new Error('model output is incomplete JSON');
  return JSON.parse(text.slice(start, end + 1)) as unknown;
}

export function roster(state: WorldState): Id[] {
  return Object.keys(state.characters).sort();
}

export function movableIds(state: WorldState): Id[] {
  return [...Object.keys(state.items), ...Object.keys(state.characters)].sort();
}

export function allEntityIds(state: WorldState): Id[] {
  return [...Object.keys(state.locations), ...Object.keys(state.items), ...Object.keys(state.characters)].sort();
}

export function allTasks(state: WorldState): { ownerId: Id; task: Task }[] {
  const rows: { ownerId: Id; task: Task }[] = [];
  for (const ownerId of Object.keys(state.characters).sort()) {
    for (const task of Object.values(state.characters[ownerId].tasks).sort((a, b) => a.id.localeCompare(b.id))) {
      rows.push({ ownerId, task });
    }
  }
  return rows;
}

/** Short, stable task keys for prompts and answers. The program owns the
 * mapping; the model never repeats long record ids for every task. */
/** Facts with stable f1.. ids: the task answer must quote one of these (or
 * `time`) for every new achievement, so a known task id alone is not proof. */
export function resultFacts(results: Record<Id, string>): { id: string; memberId: Id; text: string }[] {
  return Object.entries(results)
    .filter(([, text]) => typeof text === 'string' && text.trim())
    .map(([memberId, text], index) => ({ id: `f${index + 1}`, memberId, text }));
}

export function taskKeyIndex(state: WorldState): Map<Id, string> {
  const keys = new Map<Id, string>();
  allTasks(state).forEach(({ task }, index) => keys.set(task.id, `t${index + 1}`));
  return keys;
}

export function taskIndex(state: WorldState): Map<Id, { ownerId: Id; task: Task }> {
  const index = new Map<Id, { ownerId: Id; task: Task }>();
  for (const row of allTasks(state)) index.set(row.task.id, row);
  return index;
}

export function currentAchieved(state: WorldState): Set<Id> {
  const achieved = new Set<Id>();
  for (const { task } of allTasks(state)) if (task.status === 'achieved') achieved.add(task.id);
  return achieved;
}

export function activeRecords(state: WorldState, kind: 'appearance' | 'personality', entityId: Id): StoredChange[] {
  if (kind === 'appearance') {
    return state.locations[entityId]?.appearanceChanges
      ?? state.items[entityId]?.appearanceChanges
      ?? state.characters[entityId]?.appearanceChanges
      ?? [];
  }
  return state.characters[entityId]?.personalityChanges ?? [];
}

export function activeRecordText(records: StoredChange[]): string[] {
  return activeText(records);
}

export function containerLabel(state: WorldState, entityId: Id): string {
  const position = state.items[entityId]?.position ?? state.characters[entityId]?.position;
  if (!position) return '（无位置）';
  const base = `${locationName(state, position.containerId)}${position.slotId ? `/${position.slotId}` : ''}`;
  return position.relativeTo ? `${base}（${position.relativeTo.relation} ${locationName(state, position.relativeTo.entityId)}）` : base;
}

export function positionLine(state: WorldState, entityId: Id): string {
  const kind = state.characters[entityId] ? '人物' : '物品';
  const name = state.initial.characters[entityId]?.name ?? state.initial.items[entityId]?.name ?? entityId;
  return `- ${name}（id=${entityId}，${kind}）当前位置=${containerLabel(state, entityId)}`;
}

export function appearanceLine(state: WorldState, entityId: Id, options: { compactTail?: number } = {}): string {
  const initial = state.initial.locations[entityId]?.initialAppearance
    ?? state.initial.items[entityId]?.initialAppearance
    ?? state.initial.characters[entityId]?.initialAppearance
    ?? '';
  const kind = state.locations[entityId] ? '地点' : state.items[entityId] ? '物品' : '人物';
  const name = state.initial.locations[entityId]?.name
    ?? state.initial.items[entityId]?.name
    ?? state.initial.characters[entityId]?.name
    ?? entityId;
  const records = activeRecords(state, 'appearance', entityId).filter((record) => record.active)
    .map((record) => `${record.id}=${record.text ?? '（已解除）'}`);
  const position = kind === '地点' ? '' : `；当前位置=${containerLabel(state, entityId)}`;
  if (options.compactTail) {
    // The appearance stage scans the whole cast (114 entities in the product
    // world), so non-character lines must stay short enough for one call.
    // Positions are the position stage's input, not this one's; the tail of the
    // current text is enough for the model to write a different replacement.
    const current = [...(initial ? [initial] : []), ...records.map((row) => row.split('=').slice(1).join('='))];
    const tail = current.length ? current[current.length - 1] : '';
    const cut = [...tail].slice(-options.compactTail).join('');
    const ids = records.map((row) => row.split('=')[0]).join(',');
    return `- ${name}（id=${entityId}，${kind}）当前外貌=${cut || '（未记录）'}；记录=[${ids}]`;
  }
  return `- ${name}（id=${entityId}，${kind}）初始外貌=${initial}；有效变化=[${records.join('；')}]${position}`;
}

export function taskLine(state: WorldState, ownerId: Id, keys?: Map<Id, string>, onlyTaskIds?: Set<Id>): string {
  const name = state.initial.characters[ownerId]?.name ?? ownerId;
  const position = containerLabel(state, ownerId);
  const initial = state.initial.characters[ownerId];
  const appearance = [initial?.initialAppearance ?? '', ...activeRecordText(activeRecords(state, 'appearance', ownerId))]
    .filter(Boolean).join('；');
  const personality = [initial?.initialPersonality ?? '', ...activeRecordText(activeRecords(state, 'personality', ownerId))]
    .filter(Boolean).join('；');
  const all = Object.values(state.characters[ownerId]?.tasks ?? {});
  const tasks = onlyTaskIds ? all.filter((task) => onlyTaskIds.has(task.id)) : all;
  const prefix = `- ${name}（id=${ownerId}）位置=${position}；外貌=${appearance}；个性=${personality}`;
  if (!all.length) return `${prefix}：无任务`;
  if (!tasks.length) return `${prefix}：本组事实与这些任务的目标无关，保持原状`;
  const rows = tasks.map((task) => `${keys?.get(task.id) ?? task.id}：${task.goal}（${task.status === 'achieved' ? '已完成' : '待办'}）`);
  return `${prefix}：${rows.join('；')}`;
}

export function personalityLine(state: WorldState, characterId: Id): string {
  const initial = state.initial.characters[characterId];
  const name = initial?.name ?? characterId;
  const records = activeRecords(state, 'personality', characterId).filter((record) => record.active)
    .map((record) => `${record.id}=${record.text ?? '（已解除）'}`);
  return `- ${name}（id=${characterId}）初始个性=${initial?.initialPersonality ?? ''}；有效个性变化=[${records.join('；')}]；当前理智=${state.characters[characterId]?.sanity ?? '?'}`;
}

export function taskDecisionsText(rows: { ownerId: Id; task: Task }[]): string {
  return rows.map(({ ownerId, task }) => `${ownerId}:${task.id}`).join(',');
}

export function taskParentIds(state: WorldState): Id[] {
  return allTasks(state).map(({ task }) => task.id);
}

export function maxChangeSequence(state: WorldState): number {
  let latest = -1;
  for (const entityId of Object.keys(state.items)) for (const record of state.items[entityId].appearanceChanges) latest = Math.max(latest, record.sourceSequence);
  for (const entityId of Object.keys(state.locations)) for (const record of state.locations[entityId].appearanceChanges) latest = Math.max(latest, record.sourceSequence);
  for (const entityId of Object.keys(state.characters)) {
    for (const record of state.characters[entityId].appearanceChanges) latest = Math.max(latest, record.sourceSequence);
    for (const record of state.characters[entityId].personalityChanges) latest = Math.max(latest, record.sourceSequence);
  }
  return latest;
}

export function personalityOwnersAbove(state: WorldState, sequence: number): Set<Id> {
  const owners = new Set<Id>();
  for (const id of Object.keys(state.characters)) {
    if (state.characters[id].personalityChanges.some((record) => record.active && record.sourceSequence > sequence)) owners.add(id);
  }
  return owners;
}

export function activeChangeIds(state: WorldState): Set<Id> {
  const ids = new Set<Id>();
  for (const entityId of Object.keys(state.items)) {
    for (const record of state.items[entityId].appearanceChanges) { ids.add(record.id); for (const old of record.supersedes) ids.add(old); }
  }
  for (const entityId of Object.keys(state.locations)) {
    for (const record of state.locations[entityId].appearanceChanges) { ids.add(record.id); for (const old of record.supersedes) ids.add(old); }
  }
  for (const entityId of Object.keys(state.characters)) {
    for (const record of state.characters[entityId].appearanceChanges) { ids.add(record.id); for (const old of record.supersedes) ids.add(old); }
    for (const record of state.characters[entityId].personalityChanges) { ids.add(record.id); for (const old of record.supersedes) ids.add(old); }
  }
  return ids;
}

export function allKnownTaskIds(state: WorldState): Set<Id> {
  return new Set(allTasks(state).map(({ task }) => task.id));
}

export function hasDeltaContent(delta: Partial<EntityDelta> | undefined): boolean {
  if (!delta) return false;
  return delta.positionSet != null
    || (delta.appearanceChanges?.length ?? 0) > 0
    || (delta.personalityChanges?.length ?? 0) > 0
    || delta.sanitySet != null
    || (delta.tasksAchieved?.length ?? 0) > 0
    || (delta.subtasksAdded?.length ?? 0) > 0;
}

/** What a completed round actually did, not which fields the action answer
 * happened to fill. A position assignment that equals the current state is not
 * progress; a real minute, a new action, a new settled fact, or any committed
 * state change is. The port computes this from the state before the round and
 * the state after it; the continuation runner falls back to the old field test
 * only for callers that do not have the state (unit fixtures). */
export interface RoundProgressEvidence {
  progress: boolean;
  reason: 'state_changed' | 'time_advanced' | 'new_action' | 'new_settled_fact' | 'action_not_settled' | 'no_change';
  stateChanged: boolean;
  timeAdvanced: boolean;
  newActionCount: number;
  newSettledFactCount: number;
  beforeDigest?: string;
  afterDigest?: string;
  /** Automatic rounds only: did the settled facts cover the proposed action? A
   * proposal that settled something else made no progress toward itself. */
  actionSettled?: boolean;
  /** The after state with the clock pinned. A candidate accepted at this world
   * digest that is proposed again while the digest is unchanged is a repeat,
   * not a new event (the clock alone advancing is not a change). */
  worldDigest?: string;
}

export interface RoundProgressComputation {
  before: WorldState | null;
  after: WorldState | null;
  /** Settled result facts of the completed round. */
  facts: string[];
  /** Actions the action lane actually resolved this round. */
  actions: string[];
  /** Facts/actions already consumed earlier in this submission. */
  knownFacts: ReadonlySet<string>;
  knownActions: ReadonlySet<string>;
  /** Explicit real time advance when the caller already knows it. */
  timeAdvanced?: boolean;
  /** Automatic rounds pass false when the point settled no fact related to the
   * action it proposed. Time passing is not progress toward that action, and
   * counting it made a chain repeat the same beat for five points. */
  actionSettled?: boolean;
}

/** Digest of everything except the clock, so "the world moved" and "a minute
 * passed" are different questions. */
export async function worldDigestOf(state: WorldState | null): Promise<string | undefined> {
  if (!state) return undefined;
  const pinned = JSON.parse(JSON.stringify(state)) as WorldState;
  pinned.time = { ...pinned.time, dateTime: '1970-01-01T00:00:00' };
  return stateDigest(pinned);
}

export async function roundProgressFromState(input: RoundProgressComputation): Promise<{
  evidence: RoundProgressEvidence;
  newActions: string[];
  newFacts: string[];
}> {
  const before = input.before;
  const after = input.after;
  const beforeDigest = before ? await stateDigest(before) : undefined;
  const afterDigest = after ? await stateDigest(after) : undefined;
  const stateChanged = Boolean(before && after && beforeDigest !== afterDigest);
  const timeAdvanced = input.timeAdvanced === true
    || Boolean(before && after && before.time.dateTime !== after.time.dateTime);
  const newActions = [...new Set(input.actions.map(normalizeChangeText).filter((text) => text && !input.knownActions.has(text)))];
  const newFacts = [...new Set(input.facts.map(normalizeChangeText).filter((text) => text && !input.knownFacts.has(text)))];
  const actionSettled = input.actionSettled !== false;
  const progress = input.actionSettled === false
    ? stateChanged
    : stateChanged || timeAdvanced || newActions.length > 0 || newFacts.length > 0;
  const reason: RoundProgressEvidence['reason'] = stateChanged
    ? 'state_changed'
    : input.actionSettled === false
      ? 'action_not_settled'
      : timeAdvanced
        ? 'time_advanced'
        : newActions.length
          ? 'new_action'
          : newFacts.length
            ? 'new_settled_fact'
            : 'no_change';
  const worldDigest = await worldDigestOf(after);
  return {
    evidence: {
      progress,
      reason,
      ...(worldDigest ? { worldDigest } : {}),
      stateChanged,
      timeAdvanced,
      newActionCount: newActions.length,
      newSettledFactCount: newFacts.length,
      ...(input.actionSettled === false ? { actionSettled: false } : {}),
      ...(beforeDigest ? { beforeDigest } : {}),
      ...(afterDigest ? { afterDigest } : {}),
    },
    newActions,
    newFacts,
  };
}

/** Local projection only: uses the same browser state kernel so an illegal
 * candidate is caught here instead of failing the controller's preview. The
 * caller keeps the returned value for prompt composition; it is never stored. */
let localPointSequence = 0;

export function projectStage(state: WorldState, stage: SettlementStage, changes: Record<Id, Partial<EntityDelta>>): WorldState {
  const deltas: Record<Id, EntityDelta> = {};
  for (const [entityId, partial] of Object.entries(changes)) {
    if (!partial) continue;
    const delta: EntityDelta = { entityId };
    if (partial.positionSet !== undefined) delta.positionSet = partial.positionSet;
    if (partial.appearanceChanges !== undefined) delta.appearanceChanges = partial.appearanceChanges;
    if (partial.personalityChanges !== undefined) delta.personalityChanges = partial.personalityChanges;
    if (partial.sanitySet !== undefined) delta.sanitySet = partial.sanitySet;
    if (partial.tasksAchieved !== undefined) delta.tasksAchieved = partial.tasksAchieved;
    if (partial.subtasksAdded !== undefined) delta.subtasksAdded = partial.subtasksAdded;
    if (!hasDeltaContent(delta)) continue;
    deltas[entityId] = delta;
  }
  if (!Object.keys(deltas).length) return clone(state);
  // Kernel compatibility (06 tree): the product kernel requires a positive
  // sequence and an `instant` kind for a zero-duration internal projection, and
  // the projection is linked to the point it projects from. Values are local
  // placeholders; the transport never commits this point.
  const point = buildTimelinePoint({
    worldId: state.worldId,
    id: `local_${stage}_${++localPointSequence}`,
    sequence: 1,
    kind: 'instant',
    previousPointId: 'local',
    roundId: 'local',
    advanceId: 'local',
    trigger: 'automatic',
    linkedFromPointId: 'local',
    timeAdvance: { boundary: 'instant', duration: { amount: 0, unit: 'second' } },
    entityDeltas: deltas,
  });
  const next = applyPoint(state, point);
  next.time = clone(state.time);
  return next;
}

export function normalizeChangeText(text: string): string {
  return text.replace(/\s+/gu, '').replace(/[。！？!?；;，,、]+$/u, '').trim();
}

/** Character-bigram containment over the smaller text. Used to recognise a
 * model answer that repeats a source sentence instead of producing a new one
 * (9711 pair 0.93; a reworded question 0.71; a different find 0.60). */
export function repeatsText(candidate: string, source: string, min = 0.85): boolean {
  const bigrams = (text: string): Set<string> => {
    const chars = [...text.replace(/[\s，。；：、！？…—,.!?:;'"“”‘’（）()]/gu, '')];
    const set = new Set<string>();
    for (let index = 0; index + 2 <= chars.length; index += 1) set.add(chars.slice(index, index + 2).join(''));
    return set;
  };
  const mine = bigrams(candidate);
  const theirs = bigrams(source);
  const smaller = Math.min(mine.size, theirs.size);
  if (!smaller) return false;
  let shared = 0;
  for (const gram of mine) if (theirs.has(gram)) shared += 1;
  return shared / smaller >= min;
}

export function sameChangeText(a: string | null | undefined, b: string | null | undefined): boolean {
  return normalizeChangeText(a ?? '') === normalizeChangeText(b ?? '');
}

export class LocalIdAllocator {
  private sequence = 0;

  changeId(prefix: 'appearance' | 'personality', entityId: Id, used: ReadonlySet<Id>): Id {
    let id = '';
    do {
      this.sequence += 1;
      id = `${prefix}_${safeId(entityId)}_${this.sequence}`;
    } while (used.has(id));
    return id;
  }

  taskId(parentTaskId: Id | null, used: ReadonlySet<Id>): Id {
    let id = '';
    do {
      this.sequence += 1;
      id = `task_${safeId(parentTaskId ?? 'root')}_${this.sequence}`;
    } while (used.has(id));
    return id;
  }

  roundId(seed?: Id): Id {
    this.sequence += 1;
    const base = seed ? safeId(seed).slice(0, 24) : Date.now().toString(36);
    return `round_auto_${base}_${this.sequence}`;
  }
}

function safeId(value: Id): Id {
  return value.replace(/[^A-Za-z0-9_-]/gu, '_').slice(0, 40) || 'x';
}

export function taskGoalById(state: WorldState, taskId: Id): string {
  return taskIndex(state).get(taskId)?.task.goal ?? taskId;
}

type RelativeRelation = 'under' | 'above' | 'beside' | 'in_front_of' | 'behind';
const RELATIVE_RELATIONS: readonly RelativeRelation[] = ['under', 'above', 'beside', 'in_front_of', 'behind'];

export function positionFromRow(row: Record<string, unknown>): Position | null {
  const containerId = asString(row.containerId);
  if (!containerId) return null;
  const slotId = row.slotId == null ? null : asString(row.slotId) || null;
  const relative = asRecord(row.relativeTo);
  const relativeId = asString(relative.entityId);
  const relation = asString(relative.relation);
  if (relativeId && !RELATIVE_RELATIONS.includes(relation as RelativeRelation)) return null;
  return {
    containerId,
    slotId,
    relativeTo: relativeId ? { entityId: relativeId, relation: relation as RelativeRelation } : null,
  };
}

export function changeFromRow(id: Id, row: Record<string, unknown>): Change | null {
  const text = row.text == null ? null : asString(row.text) || null;
  const supersedes = asIdList(row.supersedes);
  if (text == null && supersedes.length === 0) return null;
  return { id, text, supersedes };
}

/* ---------- model-written references ----------
 * The model sees full names and ids in every prompt. It may answer with either,
 * but a name is only usable when it names exactly one known entity. Unknown and
 * ambiguous references are errors (the caller retries with that error and then
 * aborts the point); a placeholder copied from an output example is never a
 * default id. Program input still uses ids and does not go through here. */

const ID_PLACEHOLDERS = new Set([
  'id', '<id>', 'entityid', 'targetid', 'characterid', 'taskid', 'memberid',
  'parenttaskid', 'containerid', '人物id', '成员id', '目标id', '任务id',
  '父任务id', '实体id', '人物ID', '成员ID', '目标ID', '任务ID',
  '地点id', '地点ID', 'locationid',
]);

/** A model may keep the shape's brackets around a real id ("<lu>"). With one
 * matching layer removed the inner text resolves like any other id; a shape
 * placeholder ("<人物id>") still fails to resolve and is rejected. */
export function unwrapIdBrackets(value: string): string {
  const trimmed = value.trim();
  const match = /^[<〈「『（(]\s*(.+?)\s*[>〉」』）)]$/u.exec(trimmed);
  return match ? match[1].trim() : trimmed;
}

export function isPlaceholderId(value: string): boolean {
  return ID_PLACEHOLDERS.has(value.trim());
}

function matchesName<T extends { name?: string }>(space: Record<Id, T> | undefined, value: string): Id[] {
  if (!space) return [];
  const wanted = value.trim();
  return Object.keys(space).filter((id) => (space[id]?.name ?? '').trim() === wanted);
}

/** Resolve a model-written character reference to its id. Throws only for an
 * ambiguous full name, because guessing between two characters is unsafe. */
export function resolveCharacterId(state: WorldState, raw: string): Id | null {
  const value = raw.trim();
  if (!value || isPlaceholderId(value)) return null;
  if (state.characters[value]) return value;
  const matches = matchesName(state.initial.characters, value);
  if (matches.length === 1) return matches[0];
  if (matches.length > 1) throw new Error(`ambiguous character name ${value}: ${matches.sort().join(',')}`);
  return null;
}

/** Resolve any world entity (character, item or location). A name shared by two
 * entities of any kind is ambiguous and rejected. */
export function resolveEntityId(state: WorldState, raw: string): Id | null {
  const value = raw.trim();
  if (!value || isPlaceholderId(value)) return null;
  if (state.characters[value] || state.items[value] || state.locations[value]) return value;
  const matches = [...new Set([
    ...matchesName(state.initial.characters, value),
    ...matchesName(state.initial.items, value),
    ...matchesName(state.initial.locations, value),
  ])];
  if (matches.length === 1) return matches[0];
  if (matches.length > 1) throw new Error(`ambiguous entity name ${value}: ${matches.sort().join(',')}`);
  return null;
}

/** Build the retry instruction for a bad reference. It names the rule and one
 * real example instead of pasting every id, so the feedback still fits beside
 * the longest stage prompt. */
export function referenceError(
  state: WorldState,
  raw: string,
  what: 'character' | 'entity' | 'task',
  example?: Id,
): string {
  const value = raw.trim();
  const sample = example ?? (what === 'character' ? roster(state)[0] : allEntityIds(state)[0]);
  if (isPlaceholderId(value)) {
    return `placeholder_id:${value || '(empty)'} for ${what}; 这是输出格式里的占位符，必须换成名单里的真实 id${sample ? `（例如 ${sample}）` : ''}`;
  }
  return `unknown ${what} ${value || '(empty)'}; 只能使用名单里已有的 id${sample ? `（例如 ${sample}）` : ''}，也可以写人物的唯一全名`;
}
