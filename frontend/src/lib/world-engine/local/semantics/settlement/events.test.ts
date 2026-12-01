import { describe, expect, it } from 'vitest';
import { SHORT_STATE } from '../../../runtime/b3-short-samples';
import type { InitialState } from '../../../types';
import { buildInitialState } from '../../state';
import { buildPointEvents, buildSettlementEvents, cleanEventText, eventMarker, eventMarkers, readOutcomes, validateSettlementEvents } from './events';

const state = () => buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);

describe('settlement events (D-149)', () => {
  it('maps text markers to occurred and goalOutcome separately', () => {
    expect(readOutcomes('推门（被阻止）')).toEqual({ occurred: 'blocked', goalOutcome: 'failed' });
    expect(readOutcomes('递过去（达到目的）')).toEqual({ occurred: 'yes', goalOutcome: 'achieved' });
    expect(readOutcomes('搬箱子（只完成一部分）')).toEqual({ occurred: 'yes', goalOutcome: 'partial' });
    expect(readOutcomes('撬门（没有成功）')).toEqual({ occurred: 'yes', goalOutcome: 'failed' });
    expect(readOutcomes('看了一眼（没有变化）')).toEqual({ occurred: 'yes', goalOutcome: 'no_change' });
    expect(readOutcomes('没有标记')).toEqual({ occurred: 'unknown', goalOutcome: 'unjudged' });
  });

  it('keeps occurrence and outcome independent and preserves sequence', () => {
    const world = state();
    const events = buildSettlementEvents('point_x', 'group_1', [
      { memberId: 'person_c', text: '推门（没有成功）', actionKind: 'push' },
      { memberId: 'person_a', text: '递盒子（达到目的）', participants: ['person_c'],
        objectIds: ['box'], relatedEventIds: ['ev1'], details: '盒盖打开了' },
    ]);
    expect(events.map((event) => event.sequence)).toEqual([0, 1]);
    expect(events[0]).toMatchObject({ occurred: 'yes', goalOutcome: 'failed', action: { kind: 'push' } });
    expect(events[1]).toMatchObject({ occurred: 'yes', goalOutcome: 'achieved', participants: ['person_c'],
      action: { objectIds: ['box'] }, details: '盒盖打开了', relatedEventIds: ['ev1'] });
    expect(validateSettlementEvents(world, events)).toEqual([]);
  });

  it('carries structured action fields from the staged unit', () => {
    const world = state();
    const [event] = buildPointEvents('point_x', [{
      groupId: 'group_1',
      results: { person_c: '周宁把盒子递给林川。（达到目的）' },
      actions: [{ memberId: 'person_c', structured: {
        category: 'assist', itemIds: ['box'], targetIds: ['person_a'],
        destination: { entityId: 'box', containerId: 'person_a', slotId: null },
      } }],
    }]);
    expect(event.action.kind).toBe('assist');
    expect(event.action.objectIds).toEqual(['box']);
    expect(event.action.targetIds).toEqual(['person_a']);
    expect(event.action.destination).toEqual({ entityId: 'box', containerId: 'person_a', slotId: null });
    expect(validateSettlementEvents(world, [event])).toEqual([]);
  });

  it('renders the legacy 去向 marker from the event itself', () => {
    const world = state();
    const [event] = buildPointEvents('point_x', [{
      groupId: 'group_1',
      results: { person_c: '周宁把盒子递给林川。（达到目的）' },
      actions: [{ memberId: 'person_c', structured: { category: 'assist', itemIds: ['box'], targetIds: ['person_a'],
        destination: { entityId: 'box', containerId: 'person_a', slotId: null } } }],
    }]);
    expect(eventMarker(event)).toBe('去向=box:person_a');
    expect(eventMarkers([event])).toEqual(['去向=box:person_a']);
    const blocked = { ...event, occurred: 'blocked' as const };
    expect(eventMarker(blocked)).toBeNull();
    expect(validateSettlementEvents(world, [event])).toEqual([]);
  });

  it('strips marker clauses from the text the delta stages see (S5)', () => {
    expect(cleanEventText('周宁把盒子递给林川。（达到目的）；去向=box:person_a；涉及=person_a'))
      .toBe('周宁把盒子递给林川。（达到目的）');
    expect(cleanEventText('林川检查盒子。（没有变化）；信息=box:盒底有编号'))
      .toBe('林川检查盒子。（没有变化）');
  });

  it('rejects unknown ids, duplicate events, disorder and dangling relations', () => {
    const world = state();
    const base = buildSettlementEvents('point_x', 'group_1', [
      { memberId: 'person_c', text: '递盒子（达到目的）', participants: ['ghost'], objectIds: ['box'], targetIds: ['nowhere'], locationId: 'moon' },
      { id: 'ev1', memberId: 'person_a', text: '接盒子（达到目的）', relatedEventIds: ['ev404'] },
      { id: 'ev1', memberId: 'person_a', text: '重复（达到目的）' },
    ]);
    const codes = validateSettlementEvents(world, base).map((issue) => issue.code);
    expect(codes).toContain('unknown_participant');
    expect(codes).toContain('unknown_entity');
    expect(codes).toContain('unknown_location');
    expect(codes).toContain('duplicate_event');
    expect(codes).toContain('unknown_related_event');
    const disordered = buildSettlementEvents('point_x', 'group_1', [
      { memberId: 'person_c', text: 'a' }, { memberId: 'person_a', text: 'b' },
    ]);
    disordered[0].sequence = 5;
    expect(validateSettlementEvents(world, disordered).map((issue) => issue.code)).toContain('sequence_disorder');
  });
});
