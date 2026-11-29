import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { InitialState, TimelinePoint } from '../../../types';
import { applyPoint, buildInitialState } from '../state';

interface Step { op: 'add' | 'remove'; id: string; text?: string; supersedes?: string[] }
interface Row { id: string; characterId: string; scenario: string; steps: Step[]; finalActive: Array<{ id: string; active: boolean }> }

const rows: Row[] = readFileSync(new URL('./fixtures/personality-persistence.jsonl', import.meta.url), 'utf8')
  .trim().split(/\r?\n/).map((line) => JSON.parse(line) as Row);

function worldFor(characterId: string): InitialState {
  return {
    engineVersion: 'world-engine-v1', schemaVersion: 1, worldId: 'w_persist', protagonistId: characterId,
    initialTime: { calendar: 'gregorian', dateTime: '2026-11-09T12:00:00', instantOrdinal: 0 },
    locations: { room: { id: 'room', name: '房间', parentLocationId: null, initialAppearance: '房间。' } },
    items: {},
    characters: {
      [characterId]: {
        id: characterId, name: characterId, initialPosition: { containerId: 'room' },
        initialAppearance: '站着。', initialPersonality: '普通', initialSanity: 60, tasks: {},
      },
    },
  };
}

function point(sequence: number, characterId: string, changes: Array<{ id: string; text: string | null; supersedes: string[] }>): TimelinePoint {
  return {
    worldId: 'w_persist', id: `p${sequence}`, sequence, kind: 'normal', previousPointId: sequence === 1 ? 'initial' : `p${sequence - 1}`,
    roundId: 'r1', advanceId: 'adv1', trigger: 'player', linkedFromPointId: null,
    timeAdvance: { boundary: 'elapsed', duration: { amount: 1, unit: 'minute' } },
    entityDeltas: { [characterId]: { entityId: characterId, personalityChanges: changes } },
  };
}

describe('T39 personality persistence through the kernel', () => {
  it.each(rows.map((row) => [row.id, row] as const))('%s', (_id, row) => {
    let state = buildInitialState(worldFor(row.characterId));
    row.steps.forEach((step, index) => {
      const change = step.op === 'remove'
        ? { id: `rm_${index}_${step.id}`, text: null, supersedes: [step.id] }
        : { id: step.id, text: step.text ?? null, supersedes: step.supersedes ?? [] };
      state = applyPoint(state, point(index + 1, row.characterId, [change]));
    });
    const active = state.characters[row.characterId].personalityChanges
      .filter((record) => !record.id.startsWith('rm_'))
      .map((record) => ({ id: record.id, active: record.active }))
      .sort((left, right) => left.id.localeCompare(right.id));
    const expected = row.finalActive
      .map((record) => ({ id: record.id, active: record.active }))
      .sort((left, right) => left.id.localeCompare(right.id));
    expect(active).toEqual(expected);
  });
});
