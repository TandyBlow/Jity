/** Restore of a save the old build actually wrote (t7 of the 2026-12-01
 * 10-turn run): the page had cancelled the open advance before mapping the
 * committed command point, so the stored map ends with a null slot while the
 * point and its prose exist. The new restore must rebuild the map and keep
 * both points of every turn when history is rebuilt. */
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { WorldModelPort } from '../controller';
import { restoredEntries } from './history';
import { LocalGameSession, type LocalGameSnapshot } from './session';

const evidencePath = resolve('..', 'artifacts/goal/events-acceptance/real-10turn-baseline-20261201.json');
const available = existsSync(evidencePath);

const noModel = {
  async generate(): Promise<never> { throw new Error('model must not run during restore'); },
} as unknown as WorldModelPort;

describe.skipIf(!available)('restore of the real post-refresh save', () => {
  it('rebuilds the stale command map and keeps both points of every turn', async () => {
    const evidence = JSON.parse(readFileSync(evidencePath, 'utf8'));
    const turn = evidence.turns.find((row: { id: string }) => row.id === 't7-move-foyer');
    const snapshot = turn.snapshotAfterTurn as unknown as LocalGameSnapshot;
    const headId = snapshot.transport.headPointId;
    expect(snapshot.transport.advance).toBeNull();
    expect(snapshot.commandPointIds?.at(-1)).toBeNull();

    const session = await LocalGameSession.restore(snapshot, noModel, { leaseHeartbeat: false });
    expect(session.snapshot.commandPointIds?.at(-1)).toBe(headId);
    const entries = restoredEntries(session.snapshot);
    expect(entries).toHaveLength(6);
    expect(entries.every((entry) => !entry.unfinished)).toBe(true);
    expect(entries[0].points?.map((part) => part.pointId))
      .toEqual(['point_round_3_1', 'point_round_3_2']);
    expect(entries[5].points?.map((part) => part.pointId)).toEqual(['point_round_105_1']);
    expect(entries[5].text).toBe(session.snapshot.transport.narrations[headId].text?.trim() ?? '');
  });
});
