/** CPU-only verification of the durable local session: simulated storage,
 * refresh-style mid-settlement restore, duplicate submit, multi-tab fencing,
 * legacy migration and cancel. No GPU/model weights involved. */
import { describe, expect, it } from 'vitest';
import type { WorldModelPort } from '../controller';
import type { ModelTask } from '../schedule';
import type { InitialTemplate, Json } from '../types';
import { SHORT_STATE } from '../runtime/b3-short-samples';
import { LocalGameSession, type LocalSessionEvent } from './session';
import { LocalWorldTransport } from './transport';
import { restoredEntries } from './history';
import type { TaskLedgerSnapshot } from './micro/task-proposer';
import type { GoalTaskLedgerSnapshot } from './micro/goal-verifier';
import {
  createLocalProgressStore, LEGACY_SNAPSHOT_KEY, MemoryProgressBackend, migrateLegacySnapshot, ProgressConflictError,
  SessionLeaseHeldError, type LegacyStorageLike, type LocalProgressStore,
} from './persistence';

function template(): InitialTemplate {
  const initial = structuredClone(SHORT_STATE.initial) as InitialTemplate & { worldId?: string };
  delete initial.worldId;
  return initial;
}

interface ModelHooks {
  /** Override the round plan for one test (default: one point, whole roster). */
  plan?: (input: Json) => Json;
  /** Override a targets answer for one test. */
  targets?: (key: string) => Json;
  /** Override an action answer for one test. */
  action?: (key: string) => Json | undefined;
  /** Continuation answers, consumed in order; the default is a handback. */
  continuations?: Json[];
  /** Character that moves to the hall in the position stage (split or merged). */
  move?: string;
  /** Throw after the transport write this task follows (simulated refresh). */
  crashOn?: (task: ModelTask, key: string) => Error | null;
  /** Await before answering, to hold a step in flight. */
  blockOn?: (task: ModelTask, key: string) => Promise<void> | null;
}

function scriptedModel(log: string[], hooks: ModelHooks = {}): WorldModelPort {
  return {
    async generate(task: ModelTask, key: string, input: Json): Promise<Json> {
      log.push(`${task}:${key}`);
      const crash = hooks.crashOn?.(task, key);
      if (crash) throw crash;
      const blocked = hooks.blockOn?.(task, key);
      if (blocked) await blocked;
      const data = input as {
        actor?: string; workingState?: { protagonistId: string };
        advance?: { inputText: string | null };
      };
      switch (task) {
        case 'pointPlan': {
          if (hooks.plan) return hooks.plan(input);
          const round = (input as { round?: { roundId?: string } }).round;
          return [{ pointId: `point_${round?.roundId ?? 'round'}_1`, kind: 'normal',
            timeAdvance: { boundary: 'elapsed', duration: { amount: 1, unit: 'minute' } },
            // One point for the whole roster, as the product plan did before
            // the player point was split off; these tests exercise recovery,
            // not the split.
            actorIds: (input as { round?: { order?: string[] } }).round?.order ?? ['person_a', 'person_c'] }];
        }
        case 'action':
          return hooks.action?.(key) ?? (data.actor === data.workingState?.protagonistId
            ? { kind: 'act', text: data.advance?.inputText ?? '我走到门厅。' }
            : { kind: 'skip' });
        case 'targets':
          if (hooks.targets) return hooks.targets(key);
          return key === 'person_c' ? { targets: [{ targetId: 'person_a' }] } : { targets: [] };
        case 'reaction':
          return '林川侧过身，让开半步。';
        case 'results':
          return { person_c: '周宁掀开盒盖。', person_a: '林川侧过身。' };
        case 'updates': {
          // The product session splits the point: scene stages per group, the
          // rest stages once per point. A staged call answers one call.
          const stage = (input as { stage?: string }).stage;
          const changes = hooks.move
            ? { [hooks.move]: { entityId: hooks.move, positionSet: { containerId: 'hall', slotId: null, relativeTo: null } } }
            : {};
          if (stage) return { stage, changes: stage === 'position' ? changes : {} };
          return [{ stage: 'position', changes }];
        }
        case 'continuation':
          if (hooks.continuations?.length) return hooks.continuations.shift()!;
          return { kind: 'handback', closedBy: 'model', cancelReason: null };
        case 'narration':
          return key === 'p1' ? '门厅里安静下来，盒盖开着。' : '走廊里很安静，盒子还盖着。';
        default:
          throw new Error(`unexpected task ${task}`);
      }
    },
  };
}

async function waitFor(predicate: () => boolean, timeoutMs = 3000): Promise<void> {
  const started = Date.now();
  while (!predicate()) {
    if (Date.now() - started > timeoutMs) throw new Error('wait_for_timeout');
    await new Promise((resolve) => setTimeout(resolve, 5));
  }
}

class MemoryStorage implements LegacyStorageLike {
  private readonly values = new Map<string, string>();
  getItem(key: string): string | null { return this.values.get(key) ?? null; }
  setItem(key: string, value: string): void { this.values.set(key, value); }
  removeItem(key: string): void { this.values.delete(key); }
}

/** Delegating store whose next n saves fail like a quota error. */
function faultStore(inner: LocalProgressStore): { store: LocalProgressStore; failSaves: (count: number) => void } {
  let failures = 0;
  return {
    failSaves: (count) => { failures = count; },
    store: {
      kind: inner.kind, durable: inner.durable,
      save: async (worldId, snapshot, options) => {
        if (failures > 0) { failures -= 1; throw new Error('simulated_quota_exceeded'); }
        return inner.save(worldId, snapshot, options);
      },
      load: (worldId) => inner.load(worldId),
      list: () => inner.list(),
      delete: (worldId, options) => inner.delete(worldId, options),
      close: () => inner.close(),
      claimLease: (worldId, holderId, ttlMs) => inner.claimLease(worldId, holderId, ttlMs),
      renewLease: (worldId, holderId, ttlMs) => inner.renewLease(worldId, holderId, ttlMs),
      takeoverLease: (worldId, holderId, ttlMs) => inner.takeoverLease(worldId, holderId, ttlMs),
      releaseLease: (worldId, holderId) => inner.releaseLease(worldId, holderId),
      readLease: (worldId) => inner.readLease(worldId),
      backupLegacy: (backup) => inner.backupLegacy(backup),
      loadLegacyBackup: (key) => inner.loadLegacyBackup(key),
    },
  };
}

describe('local progress store', () => {
  it('derives immutable metadata, rejects stale revisions and deletes', async () => {
    const backend = new MemoryProgressBackend();
    const store = createLocalProgressStore(backend, { now: () => 1_000 });
    const session = await LocalGameSession.create(template(), scriptedModel([]), { roll: () => 13 });
    await session.start();
    const snapshot = session.snapshot;
    const worldId = snapshot.transport.worldId;

    const first = await store.save(worldId, snapshot, { expectedRevision: 0, writerId: 'tab_a', digest: true });
    expect(first.revision).toBe(1);
    expect(first.headPointId).toBe(snapshot.transport.headPointId);
    expect(first.version).toBe(snapshot.transport.version);
    expect(first.hasWork).toBe(false);
    expect(first.writerId).toBe('tab_a');
    expect(first.narrationStatus).toBe('ready');
    expect(first.snapshotDigest).toMatch(/^[0-9a-f]{64}$/);

    await expect(store.save(worldId, snapshot, { expectedRevision: 0 })).rejects.toBeInstanceOf(ProgressConflictError);
    const second = await store.save(worldId, snapshot, { expectedRevision: 1, now: 2_000 });
    expect(second.revision).toBe(2);
    expect(second.savedAtEpochMilli).toBe(2_000);

    const loaded = await store.load(worldId);
    expect(loaded?.metadata.revision).toBe(2);
    expect(loaded?.snapshot.transport.headPointId).toBe(snapshot.transport.headPointId);
    expect((await store.list()).map((item) => item.revision)).toEqual([2]);

    await store.delete(worldId, { force: true });
    expect(await store.load(worldId)).toBeNull();
    expect(await store.list()).toEqual([]);
  });

  it('refuses to save with another writer lease', async () => {
    const backend = new MemoryProgressBackend();
    const store = createLocalProgressStore(backend, { now: () => 1_000 });
    const session = await LocalGameSession.create(template(), scriptedModel([]), { roll: () => 13 });
    await session.start();
    const snapshot = session.snapshot;
    const worldId = snapshot.transport.worldId;
    const claim = await store.claimLease(worldId, 'tab_a', 30_000);
    expect(claim.acquired).toBe(true);
    await expect(store.save(worldId, snapshot, { expectedRevision: 0, sessionId: 'tab_b', requireLease: true }))
      .rejects.toMatchObject({ name: 'SessionLeaseLostError' });
    await store.save(worldId, snapshot, { expectedRevision: 0, sessionId: 'tab_a', requireLease: true });
    const fenced = await store.claimLease(worldId, 'tab_b', 30_000);
    expect(fenced.acquired).toBe(false);
  });

  it('rejects a corrupt snapshot instead of writing it', async () => {
    const backend = new MemoryProgressBackend();
    const store = createLocalProgressStore(backend);
    const broken = { transport: { worldId: 'w1' }, commands: [] } as never;
    await expect(store.save('w1', broken, { expectedRevision: 0 })).rejects.toThrow('local_progress_snapshot_invalid');
    expect(await store.load('w1')).toBeNull();
  });
});

describe('LocalGameSession durability', () => {
  it('exposes a read-only knowledge view over committed points (S57)', async () => {
    const session = await LocalGameSession.create(template(), scriptedModel([]), { roll: () => 13 });
    const view = session.knowledgeView('person_a');
    expect(view.knowsLocation('corridor')).toBe(true);
    expect(view.knowsCharacter('person_c')).toBe(true);
    expect(view.knowsItem('box')).toBe(true);
    expect(view.knows('task', 'task_watch')).toBe(true);
    expect(view.knowsLocation('hall')).toBe(false);
    expect(session.snapshot.commands).toEqual([]);
  });

  it('persists told knowledge notes across restore and drops stale ones (S58)', async () => {
    const session = await LocalGameSession.create(template(), scriptedModel([]), { roll: () => 13 });
    const base = session.snapshot;
    const note = {
      id: 'location:person_a:hall', subjectId: 'person_a', kind: 'location' as const,
      objectId: 'hall', role: 'told' as const, confidence: 0.8,
      pointId: 'initial', sequence: 0, time: '2026-11-09T12:00:00',
    };
    const restored = await LocalGameSession.restore({ ...base, knowledgeNotes: [note] }, scriptedModel([]), { roll: () => 13 });
    expect(restored.knowledgeView('person_a').knowsLocation('hall')).toBe(true);
    const stale = { ...note, pointId: 'missing_point', sequence: 999 };
    const dropped = await LocalGameSession.restore({ ...base, knowledgeNotes: [stale] }, scriptedModel([]), { roll: () => 13 });
    expect(dropped.knowledgeView('person_a').knowsLocation('hall')).toBe(false);
  });

  it('keeps playing after a failed save and catches up on the next checkpoint', async () => {
    const backend = new MemoryProgressBackend();
    const store = createLocalProgressStore(backend);
    const fault = faultStore(store);
    fault.failSaves(1);
    const events: LocalSessionEvent[] = [];
    const session = await LocalGameSession.create(template(), scriptedModel([]), {
      roll: () => 13, storage: fault.store, leaseHeartbeat: false, onEvent: (event) => events.push(event),
    });
    expect(session.persistence.state).toBe('error');
    expect(events.some((event) => event.type === 'save_failed')).toBe(true);

    await session.start();
    expect(await store.load(session.worldId)).not.toBeNull();
    expect(session.persistence.state).toBe('saved');
    expect(session.persistence.revision).toBeGreaterThan(0);

    const status = await session.submit('我打开盒盖。');
    expect(status.kind).not.toBe('error');
    const saved = await store.load(session.worldId);
    expect(saved?.metadata.version).toBe(1);
    expect(saved?.snapshot.transport.version).toBe(1);
    expect(saved?.snapshot.commands).toEqual(['我打开盒盖。']);
  });

  it('restores a mid-settlement checkpoint without repeating frozen actions or dice', async () => {
    const backend = new MemoryProgressBackend();
    const clock = { value: 100_000 };
    const store = createLocalProgressStore(backend, { now: () => clock.value });
    const log: string[] = [];
    const crashing = scriptedModel(log, { crashOn: (task) => task === 'reaction' ? new Error('simulated_refresh') : null });
    const session = await LocalGameSession.create(template(), crashing, {
      storage: store, sessionId: 'tab_a', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    await session.start();
    await expect(session.submit('我打开盒盖。')).rejects.toThrow('simulated_refresh');

    const saved = await store.load(session.worldId);
    expect(saved?.metadata.hasWork).toBe(true);
    expect(saved?.metadata.advanceId).not.toBeNull();
    const savedRecord = saved!.snapshot.transport;
    const rollKeys = Object.keys(savedRecord.rolls);
    expect(rollKeys).toHaveLength(1);
    const rollBefore = savedRecord.rolls[rollKeys[0]];
    expect(savedRecord.work?.pendingGroup?.actionTexts.person_c).toBe('我打开盒盖。');
    expect(saved?.snapshot.checkpoint).toBeDefined();

    // The dead tab never released its lease: after the TTL another tab takes
    // over instead of assuming a single process.
    clock.value += 5_000;
    const restored = await LocalGameSession.restoreFromStore(store, session.worldId, scriptedModel([]), {
      sessionId: 'tab_b', leaseHeartbeat: false, leaseTtlMs: 1_000,
    });
    expect(restored).not.toBeNull();
    expect(await restored!.submit('另一次行动')).toEqual({ kind: 'stop', reason: 'turn_in_progress' });
    expect(restored!.commandsPlayed).toEqual(['我打开盒盖。']);

    const status = await restored!.start();
    expect(status.kind).not.toBe('error');
    const record = restored!.snapshot.transport;
    expect(record.version).toBe(1);
    expect(Object.keys(record.rolls)).toEqual(rollKeys);
    expect(record.rolls[rollKeys[0]].rollId).toBe(rollBefore.rollId);
    expect(record.rolls[rollKeys[0]].result).toBe(rollBefore.result);
    expect(record.advance).toBeNull();
    expect(record.work).toBeNull();
    expect(record.narrations[record.headPointId].status).toBe('ready');

    // Provenance saved with the snapshot must survive the reload: a fresh page
    // has an empty in-memory source ref, so without this the restored program
    // text would look like ordinary model prose.
    const withSources = {
      ...saved!.snapshot,
      narrationSources: { [saved!.snapshot.transport.headPointId]: { source: 'program' as const } },
    };
    const sourcedSession = await LocalGameSession.restore(withSources, scriptedModel([]), { leaseHeartbeat: false });
    expect(sourcedSession.snapshot.narrationSources).toEqual({
      [saved!.snapshot.transport.headPointId]: { source: 'program' },
    });

    // A raw snapshot without the scheduler hint is the legacy shape: the
    // open point is still rebuilt from the record and finishes identically.
    const legacy = { ...saved!.snapshot, checkpoint: undefined };
    const legacySession = await LocalGameSession.restore(legacy, scriptedModel([]), { leaseHeartbeat: false });
    const legacyStatus = await legacySession.start();
    expect(legacyStatus.kind).not.toBe('error');
    expect(Object.keys(legacySession.snapshot.transport.rolls)).toEqual(rollKeys);
    expect(legacySession.snapshot.transport.rolls[rollKeys[0]].rollId).toBe(rollBefore.rollId);
    expect(legacySession.snapshot.transport.version).toBe(1);
  });

  it('carries the strict goal-task ledger through save and restore', async () => {
    const goalLedger: GoalTaskLedgerSnapshot = {
      version: 1, worldId: 'w',
      entries: [{ taskId: 't1', ownerId: 'hero', goal: '找到手电', labels: ['物品=手电'], covered: [{ condition: '物品=手电', factId: 'f1', factText: '路明非找到手电。' }] }],
    };
    const seen: Array<GoalTaskLedgerSnapshot | null> = [];
    const session = await LocalGameSession.create(template(), scriptedModel([]), {
      leaseHeartbeat: false, roll: () => 13, goalTaskLedgerOf: () => goalLedger,
      onRestoreGoalTaskLedger: (value) => seen.push(value),
    });
    await session.start();
    expect(session.snapshot.goalTaskLedger).toEqual(goalLedger);
    expect(seen).toEqual([null]);
    await LocalGameSession.restore(session.snapshot, scriptedModel([]), {
      leaseHeartbeat: false, onRestoreGoalTaskLedger: (value) => seen.push(value),
    });
    expect(seen.at(-1)).toEqual(goalLedger);
  });

  it('carries the task ledger through save and restore', async () => {
    const ledger: TaskLedgerSnapshot = { version: 1, worldId: 'w', seenFacts: ['hero:事实'], entries: [] };
    const seen: Array<TaskLedgerSnapshot | null> = [];
    const session = await LocalGameSession.create(template(), scriptedModel([]), {
      leaseHeartbeat: false, roll: () => 13, taskLedgerOf: () => ledger,
      onRestoreTaskLedger: (value) => seen.push(value),
    });
    await session.start();
    expect(session.snapshot.taskLedger).toEqual(ledger);
    expect(seen).toEqual([null]);
    await LocalGameSession.restore(session.snapshot, scriptedModel([]), {
      leaseHeartbeat: false, onRestoreTaskLedger: (value) => seen.push(value),
    });
    expect(seen.at(-1)).toEqual(ledger);
  });

  it('resumes a turn whose work was written but whose model input was lost', async () => {
    const backend = new MemoryProgressBackend();
    const clock = { value: 300_000 };
    const store = createLocalProgressStore(backend, { now: () => clock.value });
    const log: string[] = [];
    // The player's slot is first in the frozen order (the round's first point
    // holds only the player), so the crash lands on the next actor's action:
    // the player's action is already checkpointed when the refresh happens.
    const crashing = scriptedModel(log, {
      // The player's point commits on its own, then the second point judges
      // the remaining actor; the refresh interrupts that second action.
      plan: (input) => {
        const round = (input as { round?: { roundId?: string } }).round;
        return [
          { pointId: `point_${round?.roundId ?? 'round'}_1`, kind: 'normal',
            timeAdvance: { boundary: 'elapsed', duration: { amount: 1, unit: 'minute' } }, actorIds: ['person_c'] },
          { pointId: `point_${round?.roundId ?? 'round'}_2`, kind: 'instant',
            timeAdvance: { boundary: 'instant', duration: { amount: 0, unit: 'second' } }, actorIds: ['person_a'] },
        ];
      },
      // A target pulled into the player's group is not judged again, so this
      // test keeps the player's action solo; the other actor still acts.
      targets: () => ({ targets: [] }),
      crashOn: (task, key) => task === 'action' && key === 'person_a' ? new Error('simulated_refresh') : null,
    });
    const session = await LocalGameSession.create(template(), crashing, {
      storage: store, sessionId: 'tab_a', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    await session.start();
    // The player's point is already settled and committed before the crash;
    // the refresh interrupts the second point's action.
    await expect(session.submit('我打开盒盖。')).rejects.toThrow('simulated_refresh');
    expect(log).toContain('action:person_a');
    const saved = await store.load(session.worldId);
    expect(saved?.metadata.hasWork).toBe(true);
    expect(saved?.metadata.workPhase).toBe('select_actor');
    expect(saved!.snapshot.transport.work?.pendingGroup).toBeNull();
    expect(saved!.metadata.advanceId).toBe(saved!.snapshot.transport.advance?.advanceId);

    const revisionBefore = saved!.metadata.revision;

    clock.value += 5_000;
    const restored = await LocalGameSession.restoreFromStore(store, session.worldId, scriptedModel([]), {
      sessionId: 'tab_b', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    expect(restored).not.toBeNull();
    // The resume's group allocation is itself checkpointed, on top of the
    // revision the record already had (never a conflict, never a rollback).
    expect(restored!.persistence.state).toBe('saved');
    expect(restored!.persistence.revision).toBe(revisionBefore + 1);
    const afterResume = await store.load(session.worldId);
    expect(afterResume!.metadata.revision).toBe(revisionBefore + 1);
    // The player's point committed before the crash; the resume finishes the
    // second point without re-settling the first.
    expect(afterResume!.metadata.version).toBe(1);
    // Only the resume bucket must be stable; later trigger allocations are new
    // facts of the turn that followed, not duplicate group identities.
    const resumeBuckets = (record: { allocations: Record<string, Record<string, string>> }) =>
      JSON.stringify(Object.entries(record.allocations).filter(([key]) => key.startsWith('resume_')).sort());
    const allocations = resumeBuckets(afterResume!.snapshot.transport);

    const status = await restored!.start();
    expect(status.kind).not.toBe('error');
    expect(restored!.snapshot.transport.version).toBe(2);
    expect(restored!.snapshot.transport.advance).toBeNull();
    expect(restored!.commandsPlayed).toEqual(['我打开盒盖。']);

    // A second refresh finds the checkpointed record with no conflict.
    clock.value += 5_000;
    const again = await LocalGameSession.restoreFromStore(store, session.worldId, scriptedModel([]), {
      sessionId: 'tab_c', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    expect(again).not.toBeNull();
    expect(again!.persistence.blocked).toBeNull();
    expect(resumeBuckets(again!.snapshot.transport)).toBe(allocations);
  });

  it('recovers a reload after the player point committed but its prose died with the page', async () => {
    const backend = new MemoryProgressBackend();
    const store = createLocalProgressStore(backend);
    const log: string[] = [];
    const crashing = scriptedModel(log, {
      plan: (input) => {
        const round = (input as { round?: { roundId?: string } }).round;
        return [
          { pointId: `point_${round?.roundId ?? 'round'}_1`, kind: 'normal',
            timeAdvance: { boundary: 'elapsed', duration: { amount: 1, unit: 'minute' } }, actorIds: ['person_c'] },
          { pointId: `point_${round?.roundId ?? 'round'}_2`, kind: 'instant',
            timeAdvance: { boundary: 'instant', duration: { amount: 0, unit: 'second' } }, actorIds: ['person_a'] },
        ];
      },
      targets: () => ({ targets: [] }),
      // Both points of the advance commit; the reload interrupts the
      // continuation call that would close the round.
      crashOn: (task) => task === 'continuation' ? new Error('simulated_refresh') : null,
    });
    const session = await LocalGameSession.create(template(), crashing, {
      storage: store, sessionId: 'tab_a', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    await session.start();
    await expect(session.submit('我打开盒盖。')).rejects.toThrow('simulated_refresh');
    const saved = await store.load(session.worldId);
    const savedRecord = saved!.snapshot.transport;
    const headId = savedRecord.headPointId;
    expect(savedRecord.advance).not.toBeNull();
    const advanceId = savedRecord.advance!.advanceId;
    const advancePoints = Object.values(savedRecord.points)
      .filter((point) => point.advanceId === advanceId)
      .sort((left, right) => left.sequence - right.sequence);
    // One command owns one advance; the turn's first point is its point.
    expect(advancePoints.length).toBeGreaterThan(1);
    const firstPointId = advancePoints[0].id;
    expect(firstPointId).not.toBe(headId);

    // 1) The page died before the committed point's narration finished.
    const record = structuredClone(savedRecord);
    const generation = record.narrations[headId].generation;
    record.narrations[headId] = { status: 'pending', text: null, generation, claim: null };
    const transport = await LocalWorldTransport.restore(record);
    const base = {
      protocolVersion: 2 as const, worldId: record.worldId,
      leaseToken: record.lease!.leaseToken, fenceEpoch: record.lease!.fenceEpoch,
      expectedPointId: record.headPointId, expectedVersion: record.version,
      expectedCheckpointRevision: record.control.revision,
      operation: 'cancel' as const, advanceId: record.advance!.advanceId, roundId: record.round!.roundId,
    };
    // A live cancel still waits for the prose it is writing.
    await expect(transport.execute('round_conclusion_cancel',
      { ...base, requestId: 'cancel_live', cancelReason: 'player_cancelled' }, { worldId: record.worldId }))
      .rejects.toMatchObject({ response: { error: { code: 'narration_blocked' } } });
    // A restored turn's claim died with the page; abandoning it is allowed.
    await transport.execute('round_conclusion_cancel',
      { ...base, requestId: 'cancel_restored', cancelReason: 'restored_unfinished' }, { worldId: record.worldId });
    const after = transport.snapshot();
    expect(after.advance).toBeNull();
    expect(after.narrations[headId]).toMatchObject({ status: 'failed', text: null, claim: null, generation: generation + 1 });

    // 2) The reloaded session rebuilds the command→point map from the open advance.
    const snapshot = structuredClone(saved!.snapshot);
    snapshot.commands = ['我打开盒盖。'];
    snapshot.commandPointIds = [null];
    snapshot.transport.narrations[headId] = { status: 'pending', text: null, generation, claim: null };
    const restored = await LocalGameSession.restore(snapshot, scriptedModel([]), { leaseHeartbeat: false });
    expect(restored.snapshot.commandPointIds).toEqual([firstPointId]);
    const entries = restoredEntries(restored.snapshot);
    expect(entries).toHaveLength(1);
    expect(entries[0].unfinished).toBeUndefined();
    expect(entries[0].input).toBe('我打开盒盖。');

    // 3) Load-time recovery: abandon the old turn, write its saved prose, then play.
    const cancelled = await restored.cancel('restored_unfinished');
    expect(cancelled.kind).not.toBe('error');
    expect(restored.snapshot.transport.advance).toBeNull();
    const finished = await restored.start();
    expect(finished.kind).not.toBe('error');
    expect(restored.snapshot.transport.narrations[headId].status).toBe('ready');
    // A save from a page that cancelled before mapping its command keeps the
    // null slot; with no open advance the ordered counts still rebuild it.
    const stale = structuredClone(restored.snapshot);
    stale.commandPointIds = [null];
    const repaired = await LocalGameSession.restore(stale, scriptedModel([]), { leaseHeartbeat: false });
    expect(repaired.snapshot.commandPointIds).toEqual([firstPointId]);
    const next = await restored.submit('我退回走廊。');
    expect(next).not.toEqual({ kind: 'stop', reason: 'turn_in_progress' });
  });

  it('finishes the round after a refresh at the continuation boundary', async () => {
    const backend = new MemoryProgressBackend();
    const clock = { value: 350_000 };
    const store = createLocalProgressStore(backend, { now: () => clock.value });
    const log: string[] = [];
    const crashing = scriptedModel(log, { crashOn: (task) => task === 'continuation' ? new Error('simulated_refresh') : null });
    const session = await LocalGameSession.create(template(), crashing, {
      storage: store, sessionId: 'tab_a', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    await session.start();
    await expect(session.submit('我打开盒盖。')).rejects.toThrow('simulated_refresh');
    const saved = await store.load(session.worldId);
    // The point is committed, the round is not concluded yet.
    expect(saved?.metadata.version).toBe(1);
    expect(saved?.metadata.hasWork).toBe(false);
    expect(saved?.metadata.phase).toBe('assess_continuation');
    expect(saved?.metadata.roundId).toBe(saved!.snapshot.transport.round?.roundId);

    clock.value += 5_000;
    const restored = await LocalGameSession.restoreFromStore(store, session.worldId, scriptedModel([]), {
      sessionId: 'tab_b', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    expect(restored).not.toBeNull();
    const status = await restored!.start();
    expect(status.kind).not.toBe('error');
    const record = restored!.snapshot.transport;
    expect(record.version).toBe(1);
    expect(record.control.phase).toBe('complete');
    expect(record.advance).toBeNull();
    expect(record.round?.conclusion).toEqual({ kind: 'handback', closedBy: 'model', cancelReason: null });
    expect(record.narrations[record.headPointId].status).toBe('ready');
  });

  it('restores an automatic round whose reaction admitted an out-of-order target', async () => {
    const log: string[] = [];
    const model = scriptedModel(log, {
      // The product plan: the player alone in the first point, the rest in an
      // instant point, then a normal point for the automatic round. The instant
      // point leaves instantOrdinal=1 and the next elapsed advance resets it.
      plan: (input) => {
        const round = (input as { round?: { roundId?: string; order?: string[] } }).round;
        const order = round?.order ?? [];
        const first = { pointId: `point_${round?.roundId ?? 'round'}_1`, kind: 'normal' as const,
          timeAdvance: { boundary: 'elapsed' as const, duration: { amount: 1, unit: 'minute' as const } } };
        // The automatic round's order has one candidate: one normal point. The
        // player round (full roster) splits into the player's point and an
        // instant point, as the product plan does.
        if (order.length <= 1) return [{ ...first, actorIds: order }];
        const rest = order.filter((id) => id !== 'person_c');
        return [
          { ...first, actorIds: ['person_c'] },
          ...(rest.length ? [{ pointId: `point_${round?.roundId ?? 'round'}_2`, kind: 'instant' as const,
            timeAdvance: { boundary: 'instant' as const, duration: { amount: 0, unit: 'second' as const } }, actorIds: rest }] : []),
        ];
      },
      // In the automatic round only person_a is scheduled; its reaction admits
      // the protagonist person_c, who has no slot in that round's frozen order.
      action: (key) => key === 'person_a' ? { kind: 'act', text: '林川掀开盒盖。' } : undefined,
      targets: (key) => key === 'person_a' ? { targets: [{ targetId: 'person_c' }] } : { targets: [] },
      continuations: [
        { kind: 'continue', closedBy: 'model', cancelReason: null, candidateCharacterIds: ['person_a'], nextRoundId: 'round_auto_test' },
        { kind: 'handback', closedBy: 'model', cancelReason: null },
      ],
    });
    const session = await LocalGameSession.create(template(), model, { leaseHeartbeat: false, roll: () => 13 });
    await session.start();
    const status = await session.submit('我打开盒盖。');
    expect(status.kind).not.toBe('error');
    const record = session.snapshot.transport;
    expect(record.round?.trigger).toBe('automatic');
    expect(record.round?.order).toEqual(['person_a']);
    expect(record.round?.actedIds).toEqual(['person_a']);
    expect(record.round?.visitedIds).toEqual(['person_a']);
    // The record the page saves must pass the same invariants restore runs.
    await expect(LocalGameSession.restore(session.snapshot, scriptedModel([]), { leaseHeartbeat: false })).resolves.toBeTruthy();
  });

  it('runs the scene stages per group and the rest stages once per point', async () => {
    const log: string[] = [];
    const model = scriptedModel(log, {
      plan: (input) => {
        const round = (input as { round?: { roundId?: string; order?: string[] } }).round;
        return [{ pointId: `point_${round?.roundId ?? 'round'}_1`, kind: 'normal' as const,
          timeAdvance: { boundary: 'elapsed' as const, duration: { amount: 1, unit: 'minute' as const } },
          actorIds: round?.order ?? [] }];
      },
      action: (key) => key === 'person_a' ? { kind: 'act', text: '林川掀开盒盖。' } : undefined,
      targets: () => ({ targets: [] }),
    });
    const session = await LocalGameSession.create(template(), model, { leaseHeartbeat: false, roll: () => 13 });
    await session.start();
    const status = await session.submit('我打开盒盖。');
    expect(status.kind).not.toBe('error');
    const updates = log.filter((row) => row.startsWith('updates:'));
    expect(updates.some((row) => row.endsWith('#position'))).toBe(true);
    for (const stage of ['#tasks', '#subtasks', '#personality', '#sanity']) {
      expect(updates.filter((row) => row.endsWith(stage))).toHaveLength(1);
    }
    // The point's rest batch is keyed once; scene stages repeat per group.
    expect(updates.filter((row) => row.includes('point_rest:')).length).toBe(4);
  });

  it('commits the same point with split and merged updates', async () => {
    const run = async (splitPointUpdates: boolean) => {
      const model = scriptedModel([], {
        plan: (input) => {
          const round = (input as { round?: { roundId?: string; order?: string[] } }).round;
          return [{ pointId: `point_${round?.roundId ?? 'round'}_1`, kind: 'normal' as const,
            timeAdvance: { boundary: 'elapsed' as const, duration: { amount: 1, unit: 'minute' as const } },
            actorIds: round?.order ?? [] }];
        },
        action: (key) => key === 'person_a' ? { kind: 'act', text: '林川走到门厅。' } : undefined,
        targets: () => ({ targets: [] }),
        move: 'person_a',
      });
      const session = await LocalGameSession.create(template(), model, { leaseHeartbeat: false, roll: () => 13, splitPointUpdates });
      await session.start();
      await session.submit('我打开盒盖。');
      return session.snapshot.transport;
    };
    const split = await run(true);
    const merged = await run(false);
    const deltas = (record: typeof split) => Object.values(record.points).map((point) => point.entityDeltas);
    expect(deltas(split)).toEqual(deltas(merged));
    // World ids are random per session; compare the committed facts only.
    const facts = (state: typeof split.state) => ({
      characters: state.characters, items: state.items, locations: state.locations, time: state.time,
    });
    expect(facts(split.state)).toEqual(facts(merged.state));
  });

  it('stops the automatic chain when the turn budget is spent', async () => {
    const log: string[] = [];
    const model = scriptedModel(log, {
      plan: (input) => {
        const round = (input as { round?: { roundId?: string; order?: string[] } }).round;
        return [{ pointId: `point_${round?.roundId ?? 'round'}_1`, kind: 'normal' as const,
          timeAdvance: { boundary: 'elapsed' as const, duration: { amount: 1, unit: 'minute' as const } },
          actorIds: round?.order ?? [] }];
      },
      action: (key) => key === 'person_a' ? { kind: 'act', text: '林川掀开盒盖。' } : undefined,
      targets: () => ({ targets: [] }),
      continuations: [
        { kind: 'continue', closedBy: 'model', cancelReason: null, candidateCharacterIds: ['person_a'], nextRoundId: 'round_auto_budget' },
        { kind: 'handback', closedBy: 'model', cancelReason: null },
      ],
    });
    const session = await LocalGameSession.create(template(), model, { leaseHeartbeat: false, roll: () => 13, turnBudgetMs: 0 });
    await session.start();
    const status = await session.submit('我打开盒盖。');
    expect(status.kind).not.toBe('error');
    // The budget stop happens before the continuation model call: a program
    // stop, never a model handback.
    expect(log.some((row) => row.startsWith('continuation:'))).toBe(false);
    const record = session.snapshot.transport;
    expect(record.round?.conclusion?.cancelReason).toBe('turn_budget');
    expect(record.advance).toBeNull();
    expect(Object.keys(record.points)).toHaveLength(1);
  });

  it('refuses a duplicate submit while the same turn is in flight', async () => {
    const log: string[] = [];
    let release!: () => void;
    const blocked = new Promise<void>((resolve) => { release = resolve; });
    const model = scriptedModel(log, { blockOn: (task, key) => task === 'action' && key === 'person_c' ? blocked : null });
    const session = await LocalGameSession.create(template(), model, { roll: () => 13 });
    await session.start();
    const first = session.submit('我打开盒盖。');
    await waitFor(() => log.includes('action:person_c'));
    const duplicate = await session.submit('我打开盒盖。');
    expect(duplicate).toEqual({ kind: 'stop', reason: 'turn_in_progress' });
    expect(session.commandsPlayed).toEqual(['我打开盒盖。']);
    release();
    const status = await first;
    expect(status.kind).not.toBe('error');
    expect(session.snapshot.transport.version).toBe(1);
  });

  it('discards the in-flight model answer on cancel and lets a new turn start', async () => {
    const log: string[] = [];
    let release!: () => void;
    const blocked = new Promise<void>((resolve) => { release = resolve; });
    const model = scriptedModel(log, { blockOn: (task, key) => task === 'action' && key === 'person_c' ? blocked : null });
    const session = await LocalGameSession.create(template(), model, { roll: () => 13 });
    await session.start();
    const turn = session.submit('我打开盒盖。');
    await waitFor(() => log.includes('action:person_c'));

    const cancelled = session.cancel('player_abort');
    release();
    const status = await cancelled;
    await turn;
    expect(status.kind).not.toBe('error');

    const record = session.snapshot.transport;
    expect(record.advance).toBeNull();
    expect(record.work).toBeNull();
    expect(record.points).toEqual({});
    expect(record.rolls).toEqual({});
    expect(record.round?.conclusion).toEqual({ kind: 'handback', closedBy: 'cancel', cancelReason: 'player_abort' });
    expect(record.control.phase).toBe('complete');

    const next = await session.submit('我退回走廊。');
    expect(next.kind).not.toBe('error');
    expect(session.snapshot.transport.version).toBe(1);
    expect(session.snapshot.commands).toEqual(['我打开盒盖。', '我退回走廊。']);
  });

  it('keeps the abandoned round usable after a refresh (cancel then restore)', async () => {
    const backend = new MemoryProgressBackend();
    const clock = { value: 600_000 };
    const store = createLocalProgressStore(backend, { now: () => clock.value });
    const log: string[] = [];
    let release!: () => void;
    const blocked = new Promise<void>((resolve) => { release = resolve; });
    const model = scriptedModel(log, { blockOn: (task, key) => (task === 'action' && key === 'person_c' ? blocked : null) });
    const session = await LocalGameSession.create(template(), model, {
      storage: store, sessionId: 'tab_a', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    await session.start();
    const turn = session.submit('我打开盒盖。');
    await waitFor(() => log.includes('action:person_c'));
    const cancelled = session.cancel('player_abort');
    release();
    expect((await cancelled).kind).not.toBe('error');
    await turn;
    await session.close();

    // The cancelled round is a durable, complete fact: a refresh restores it
    // and a new turn starts from it without replaying the abandoned one.
    clock.value += 5_000;
    const restored = await LocalGameSession.restoreFromStore(store, session.worldId, scriptedModel([]), {
      sessionId: 'tab_b', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    expect(restored).not.toBeNull();
    const saved = await store.load(session.worldId);
    expect(saved!.metadata.phase).toBe('complete');
    expect(saved!.metadata.hasWork).toBe(false);
    const boot = await restored!.start();
    expect(boot.kind).not.toBe('error');
    expect(restored!.snapshot.transport.round?.conclusion).toEqual({ kind: 'handback', closedBy: 'cancel', cancelReason: 'player_abort' });
    const next = await restored!.submit('我退回走廊。');
    expect(next.kind).not.toBe('error');
    const record = restored!.snapshot.transport;
    const points = Object.values(record.points);
    expect(record.version).toBe(1);
    expect(points).toHaveLength(1);
    expect(points[0].roundId).toBe(record.round?.roundId);
    expect(record.round?.conclusion).toEqual({ kind: 'handback', closedBy: 'model', cancelReason: null });
    expect(restored!.commandsPlayed).toEqual(['我打开盒盖。', '我退回走廊。']);
  });

  it('pauses mid-turn, restores paused, then resumes the same frozen work', async () => {
    const backend = new MemoryProgressBackend();
    const clock = { value: 400_000 };
    const store = createLocalProgressStore(backend, { now: () => clock.value });
    const log: string[] = [];
    let release!: () => void;
    const blocked = new Promise<void>((resolve) => { release = resolve; });
    const model = scriptedModel(log, { blockOn: (task) => task === 'results' ? blocked : null });
    const session = await LocalGameSession.create(template(), model, {
      storage: store, sessionId: 'tab_a', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    await session.start();
    const turn = session.submit('我打开盒盖。');
    await waitFor(() => log.some((entry) => entry.startsWith('results:')));
    const pausedStatus = session.pause();
    release();
    const paused = await pausedStatus;
    expect(paused).toEqual({ kind: 'await', reason: 'paused_externally' });
    await turn;
    const saved = await store.load(session.worldId);
    expect(saved?.metadata.paused).toBe(true);
    expect(saved?.metadata.hasWork).toBe(true);
    expect(saved!.snapshot.transport.work?.pendingGroup?.closed).toBe(true);
    expect(await session.submit('暂停时的新命令')).toEqual({ kind: 'stop', reason: 'paused' });

    clock.value += 5_000;
    const restored = await LocalGameSession.restoreFromStore(store, session.worldId, scriptedModel([]), {
      sessionId: 'tab_b', leaseHeartbeat: false, leaseTtlMs: 1_000, roll: () => 13,
    });
    expect(restored).not.toBeNull();
    const stillPaused = await restored!.start();
    expect(stillPaused).toEqual({ kind: 'await', reason: 'paused_externally' });
    expect(restored!.commandsPlayed).toEqual(['我打开盒盖。']);

    const resumed = await restored!.resume();
    expect(resumed.kind).not.toBe('error');
    const record = restored!.snapshot.transport;
    expect(record.version).toBe(1);
    expect(record.control.paused).toBe(false);
    expect(Object.keys(record.rolls)).toEqual(Object.keys(saved!.snapshot.transport.rolls));
    expect(record.advance).toBeNull();
  });

  it('fences a stale tab and lets the takeover writer win', async () => {
    const backend = new MemoryProgressBackend();
    const clock = { value: 200_000 };
    const store = createLocalProgressStore(backend, { now: () => clock.value });
    const events: LocalSessionEvent[] = [];
    const tabA = await LocalGameSession.create(template(), scriptedModel([]), {
      roll: () => 13, storage: store, sessionId: 'tab_a', leaseHeartbeat: false, leaseTtlMs: 1_000, onEvent: (event) => events.push(event),
    });
    await tabA.start();
    await expect(LocalGameSession.restoreFromStore(store, tabA.worldId, scriptedModel([]), {
      sessionId: 'tab_b', leaseHeartbeat: false, leaseTtlMs: 1_000,
    })).rejects.toBeInstanceOf(SessionLeaseHeldError);

    clock.value += 5_000;
    const tabB = await LocalGameSession.restoreFromStore(store, tabA.worldId, scriptedModel([]), {
      sessionId: 'tab_b', leaseHeartbeat: false, leaseTtlMs: 1_000,
    });
    expect(tabB).not.toBeNull();
    const before = await store.load(tabA.worldId);
    const revisionBefore = before!.metadata.revision;

    // tab A still thinks it is the writer; its save is fenced and the stored
    // record does not move.
    await tabA.submit('我打开盒盖。');
    expect(tabA.persistence.blocked).toBe('lease_lost');
    expect(events.some((event) => event.type === 'lease_lost')).toBe(true);
    expect((await store.load(tabA.worldId))!.metadata.revision).toBe(revisionBefore);
    expect(await tabA.submit('再来一次。')).toEqual({ kind: 'stop', reason: 'progress_lease_lost' });

    const status = await tabB!.submit('我退回走廊。');
    expect(status.kind).not.toBe('error');
    const after = await store.load(tabA.worldId);
    expect(after!.metadata.revision).toBeGreaterThan(revisionBefore);
    expect(after!.metadata.writerId).toBe('tab_b');
    expect(after!.snapshot.commands).toEqual(['我退回走廊。']);
    expect(after!.snapshot.transport.version).toBe(1);
  });

  it('supports an explicit takeover and fences the previous writer immediately', async () => {
    const backend = new MemoryProgressBackend();
    const clock = { value: 500_000 };
    const store = createLocalProgressStore(backend, { now: () => clock.value });
    const writer = await LocalGameSession.create(template(), scriptedModel([]), {
      storage: store, sessionId: 'tab_a', leaseHeartbeat: false, leaseTtlMs: 60_000, roll: () => 13,
    });
    await writer.start();
    const revisionBefore = (await store.load(writer.worldId))!.metadata.revision;

    // Live lease: a plain claim is refused, an explicit takeover is not.
    const refused = await store.claimLease(writer.worldId, 'tab_b', 60_000);
    expect(refused.acquired).toBe(false);
    const taken = await store.takeoverLease(writer.worldId, 'tab_b', 60_000);
    expect(taken.holderId).toBe('tab_b');
    expect(taken.epoch).toBeGreaterThanOrEqual(2);

    const fenced = await writer.submit('我打开盒盖。');
    expect(fenced).toEqual({ kind: 'stop', reason: 'progress_lease_lost' });
    expect(writer.persistence.blocked).toBe('lease_lost');
    expect((await store.load(writer.worldId))!.metadata.revision).toBe(revisionBefore);
    expect(await writer.submit('再来一次。')).toEqual({ kind: 'stop', reason: 'progress_lease_lost' });

    const winner = await LocalGameSession.restoreFromStore(store, writer.worldId, scriptedModel([]), {
      sessionId: 'tab_b', leaseHeartbeat: false, leaseTtlMs: 60_000, roll: () => 13,
    });
    const status = await winner!.submit('我退回走廊。');
    expect(status.kind).not.toBe('error');
    const saved = await store.load(writer.worldId);
    expect(saved!.metadata.writerId).toBe('tab_b');
    expect(saved!.metadata.revision).toBeGreaterThan(revisionBefore);
    expect(saved!.snapshot.transport.version).toBe(1);
  });

  it('stops when the planner keeps naming a committed point instead of spinning', async () => {
    const stuck: WorldModelPort = {
      async generate(task, _key, input): Promise<Json> {
        if (task === 'pointPlan') {
          return [{ pointId: 'point_fixed', kind: 'normal',
            timeAdvance: { boundary: 'elapsed', duration: { amount: 1, unit: 'minute' } }, actorIds: ['person_a', 'person_c'] }];
        }
        if (task === 'action') return { kind: 'skip' };
        if (task === 'targets') return { targets: [] };
        if (task === 'results') return {};
        if (task === 'updates') {
          const stage = (input as { stage?: string }).stage;
          return stage ? { stage, changes: {} } : [];
        }
        if (task === 'continuation') return { kind: 'handback', closedBy: 'model', cancelReason: null };
        if (task === 'narration') return '安静。';
        throw new Error(`unexpected ${task}`);
      },
    };
    const session = await LocalGameSession.create(template(), stuck, { roll: () => 13 });
    await session.start();
    const first = await session.submit('我打开盒盖。');
    expect(first.kind).not.toBe('error');
    const second = await session.submit('我退回走廊。');
    expect(second).toEqual({ kind: 'stop', reason: 'stalled:checkpoint_begin_point' });
    // The refused point was never committed twice and no round was invented.
    expect(Object.keys(session.snapshot.transport.points)).toEqual(['point_fixed']);
    expect(session.commandsPlayed).toEqual(['我打开盒盖。', '我退回走廊。']);
  });

  it('migrates the legacy localStorage save with a backup and keeps corrupt originals', async () => {
    const storage = new MemoryStorage();
    const legacySession = await LocalGameSession.create(template(), scriptedModel([]), { roll: () => 13 });
    await legacySession.start();
    const raw = JSON.stringify(legacySession.snapshot);
    storage.setItem(LEGACY_SNAPSHOT_KEY, raw);

    const backend = new MemoryProgressBackend();
    const store = createLocalProgressStore(backend);
    const migrated = await migrateLegacySnapshot(store, { storage, now: 500 });
    expect(migrated.status).toBe('migrated');
    expect(migrated.worldId).toBe(legacySession.worldId);
    expect(storage.getItem(LEGACY_SNAPSHOT_KEY)).toBe(raw);
    const backup = await store.loadLegacyBackup(migrated.backupKey!);
    expect(backup?.raw).toBe(raw);

    const restored = await LocalGameSession.restoreFromStore(store, legacySession.worldId, scriptedModel([]));
    expect(restored).not.toBeNull();
    expect(restored!.snapshot.transport.version).toBe(legacySession.snapshot.transport.version);

    const again = await migrateLegacySnapshot(store, { storage, now: 600 });
    expect(again.status).toBe('already_saved');
    expect((await store.load(legacySession.worldId))!.metadata.revision).toBe(1);

    storage.setItem(LEGACY_SNAPSHOT_KEY, '{not json');
    const corrupt = await migrateLegacySnapshot(store, { storage, now: 700 });
    expect(corrupt.status).toBe('corrupt');
    expect(storage.getItem(LEGACY_SNAPSHOT_KEY)).toBe('{not json');
    expect((await store.loadLegacyBackup(corrupt.backupKey!))?.raw).toBe('{not json');
    expect((await store.load(legacySession.worldId))!.metadata.revision).toBe(1);
  });
});
