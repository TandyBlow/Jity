import { describe, expect, it } from 'vitest';
import { buildTestWorld } from '../semantics/actions/fixtures';
import { readActionStructure } from './action-parse';

const state = buildTestWorld();

describe('open action parse reader (S43)', () => {
  it('accepts condition, negation, reference and dependencies', () => {
    const parsed = readActionStructure({
      subActions: [
        { id: 'p1', text: '不碰木箱，先拿起手电', category: 'use', itemIds: ['torch'], negatedObjects: ['crate'] },
        {
          id: 'p2', text: '把它推向阿宁', category: 'assist', targetIds: ['ally'], itemIds: ['torch'],
          destination: { entityId: 'torch', containerId: 'ally', slotId: null },
          dependsOn: ['p1'], reference: { pronoun: '它', antecedentId: 'torch' },
          condition: { placeId: 'hall', state: '门开着' },
        },
      ],
    }, state, 'hero');
    expect(parsed?.subActions).toHaveLength(2);
    expect(parsed?.subActions[0].negatedObjects).toEqual(['crate']);
    expect(parsed?.subActions[1].dependsOn).toEqual(['p1']);
    expect(parsed?.subActions[1].reference?.antecedentId).toBe('torch');
    expect(parsed?.subActions[1].condition?.state).toBe('门开着');
    expect(parsed?.itemIds).toEqual(['torch']);
  });

  it('drops unknown ids instead of inventing them', () => {
    const parsed = readActionStructure({
      subActions: [{ id: 'p1', text: '拿起东西', category: 'use', itemIds: ['ghost', 'torch'], targetIds: ['nobody'] }],
    }, state, 'hero');
    expect(parsed?.subActions[0].itemIds).toEqual(['torch']);
    expect(parsed?.subActions[0].targetIds).toEqual([]);
  });

  it('keeps only earlier dependency ids', () => {
    const parsed = readActionStructure({
      subActions: [
        { id: 'p1', text: '第一步', category: 'use' },
        { id: 'p2', text: '第二步', category: 'move', dependsOn: ['p2', 'p9', 'p1'] },
      ],
    }, state, 'hero');
    expect(parsed?.subActions[1].dependsOn).toEqual(['p1']);
  });

  it('rejects empty, non-text or oversized sub-action lists', () => {
    expect(readActionStructure({ subActions: [] }, state, 'hero')).toBeNull();
    expect(readActionStructure({ subActions: [{ text: '' }] }, state, 'hero')).toBeNull();
    expect(readActionStructure({ subActions: Array.from({ length: 7 }, () => ({ text: '动作' })) }, state, 'hero')).toBeNull();
    expect(readActionStructure(null, state, 'hero')).toBeNull();
  });
});
