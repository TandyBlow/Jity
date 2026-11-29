import { describe, expect, it } from 'vitest';
import type { InitialState, TimelinePoint } from '../../types';
import { buildInitialState } from '../state';
import { knowledgeView, rebuildKnowledge } from './knowledge';

const initial: InitialState = {
  engineVersion: 'world-engine-v1', schemaVersion: 1, worldId: 'w_knowledge', protagonistId: 'a',
  initialTime: { calendar: 'gregorian', dateTime: '2026-11-09T12:00:00', instantOrdinal: 0 },
  locations: {
    roomA: { id: 'roomA', name: '房间甲', parentLocationId: null, initialAppearance: '甲房。' },
    roomB: { id: 'roomB', name: '房间乙', parentLocationId: null, initialAppearance: '乙房。' },
  },
  items: {
    key: { id: 'key', name: '钥匙', initialPosition: { containerId: 'roomA' }, initialAppearance: '一把钥匙。' },
    map: { id: 'map', name: '地图', initialPosition: { containerId: 'roomA' }, initialAppearance: '一张地图。' },
  },
  characters: {
    a: { id: 'a', name: '甲', initialPosition: { containerId: 'roomA' }, initialAppearance: '甲。', initialPersonality: '谨慎。', initialSanity: 60, tasks: { a1: { id: 'a1', ownerId: 'a', parentTaskId: null, goal: '找到钥匙', status: 'pending' } } },
    b: { id: 'b', name: '乙', initialPosition: { containerId: 'roomA' }, initialAppearance: '乙。', initialPersonality: '直率。', initialSanity: 60, tasks: {} },
    c: { id: 'c', name: '丙', initialPosition: { containerId: 'roomB' }, initialAppearance: '丙。', initialPersonality: '安静。', initialSanity: 60, tasks: {} },
  },
};

function point(sequence: number, entityDeltas: TimelinePoint['entityDeltas']): TimelinePoint {
  return {
    worldId: 'w_knowledge', id: `p${sequence}`, sequence, kind: 'normal', previousPointId: sequence === 1 ? 'initial' : `p${sequence - 1}`,
    roundId: 'r1', advanceId: 'adv1', trigger: 'player', linkedFromPointId: null,
    timeAdvance: { boundary: 'elapsed', duration: { amount: 1, unit: 'minute' } }, entityDeltas,
  };
}

describe('knowledge ledger (S38)', () => {
  it('seeds start rooms, same-room characters and direct items', () => {
    const ledger = rebuildKnowledge(initial, []);
    const a = knowledgeView(ledger, 'a');
    expect(a.knowsLocation('roomA')).toBe(true);
    expect(a.knowsLocation('roomB')).toBe(false);
    expect(a.knowsCharacter('b')).toBe(true);
    expect(a.knowsItem('key')).toBe(true);
    expect(a.knowsItem('map')).toBe(true);
    expect(a.knowsCharacter('c')).toBe(false);
    const c = knowledgeView(ledger, 'c');
    expect(c.knowsCharacter('a')).toBe(false);
  });

  it('learns a move from both rooms with provenance at the point', () => {
    const p1 = point(1, { a: { entityId: 'a', positionSet: { containerId: 'roomB' } } });
    const ledger = rebuildKnowledge(initial, [p1]);
    const a = knowledgeView(ledger, 'a');
    expect(a.knowsLocation('roomB')).toBe(true);
    expect(a.knowsCharacter('c')).toBe(true);
    expect(a.fact('location', 'roomB')?.pointId).toBe('p1');
    expect(a.fact('location', 'roomB')?.role).toBe('actor');
    const b = knowledgeView(ledger, 'b');
    // b watched a leave but has never been to room B.
    expect(b.knowsCharacter('a')).toBe(true);
    expect(b.knowsLocation('roomB')).toBe(false);
  });

  it('tracks an item move as an effect witnessed in both rooms', () => {
    const p1 = point(1, { key: { entityId: 'key', positionSet: { containerId: 'roomB' } } });
    const ledger = rebuildKnowledge(initial, [p1]);
    expect(knowledgeView(ledger, 'b').knowsItem('key')).toBe(true);
    expect(knowledgeView(ledger, 'c').knowsItem('key')).toBe(true);
    expect(knowledgeView(ledger, 'a').knowsItem('key')).toBe(true);
    // b already saw the key directly; c now sees it in room B and knows it.
    expect(knowledgeView(ledger, 'b').fact('item', 'key')?.confidence).toBe(0.8);
    expect(knowledgeView(ledger, 'c').fact('item', 'key')?.confidence).toBe(0.8);
    expect(knowledgeView(ledger, 'a').fact('location', 'roomA')?.pointId).toBe('initial');
  });

  it('learns own achievements and subtasks only', () => {
    const p1 = point(1, {
      a: { entityId: 'a', tasksAchieved: ['a1'], subtasksAdded: [{ id: 'a2', ownerId: 'a', parentTaskId: 'a1', goal: '打开盒子', status: 'pending' }] },
    });
    const ledger = rebuildKnowledge(initial, [p1]);
    expect(knowledgeView(ledger, 'a').knows('task', 'a1')).toBe(true);
    expect(knowledgeView(ledger, 'a').knows('task', 'a2')).toBe(true);
    expect(knowledgeView(ledger, 'b').knows('task', 'a1')).toBe(false);
  });

  it('is deterministic across replays and keeps the highest confidence', () => {
    const p1 = point(1, { a: { entityId: 'a', positionSet: { containerId: 'roomB' } } });
    const p2 = point(2, { a: { entityId: 'a', positionSet: { containerId: 'roomA' } } });
    const first = rebuildKnowledge(initial, [p2, p1]);
    const second = rebuildKnowledge(initial, [p1, p2]);
    expect(first).toEqual(second);
    // Directly standing in room B at p1 outranks the 0.6 effect later.
    expect(knowledgeView(first, 'a').confidence('location', 'roomB')).toBe(1);
  });

  it('drops notes that point beyond the head', () => {
    const note = {
      id: 'location:a:roomB', subjectId: 'a', kind: 'location' as const, objectId: 'roomB', role: 'told' as const,
      confidence: 0.8, pointId: 'p9', sequence: 9, time: '2026-11-09T12:09:00',
    };
    const p1 = point(1, { a: { entityId: 'a', positionSet: { containerId: 'roomB' } } });
    expect(rebuildKnowledge(initial, [p1], [note]).facts.some((fact) => fact.pointId === 'p9')).toBe(false);
    expect(rebuildKnowledge(initial, [], [{ ...note, sequence: 0, pointId: 'initial' }]).facts.some((fact) => fact.role === 'told')).toBe(true);
  });

  it('replays the same points over the start state without mutating it', () => {
    const start = buildInitialState(initial);
    const snapshot = JSON.stringify(start);
    rebuildKnowledge(initial, [point(1, { a: { entityId: 'a', positionSet: { containerId: 'roomB' } } })]);
    expect(JSON.stringify(start)).toBe(snapshot);
  });
});
