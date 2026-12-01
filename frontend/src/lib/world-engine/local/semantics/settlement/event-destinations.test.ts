import { describe, expect, it } from 'vitest';
import { SHORT_STATE } from '../../../runtime/b3-short-samples';
import type { InitialState, SettlementEvent } from '../../../types';
import { buildInitialState } from '../../state';
import { eventDestinations } from './updates';

type Destination = NonNullable<SettlementEvent['action']['destination']>;

const world = () => buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);

function event(destination: Destination, occurred: SettlementEvent['occurred'] = 'yes',
  goalOutcome: SettlementEvent['goalOutcome'] = 'achieved'): SettlementEvent {
  return {
    id: 'ev1', pointId: 'p', groupId: 'g', sequence: 0, memberId: 'person_c', actorId: 'person_c',
    action: { kind: 'assist', text: '递盒子', objectIds: ['box'], targetIds: ['person_a'], destination },
    occurred, goalOutcome,
  };
}

describe('event destinations (D-149 S3)', () => {
  it('reads a structured destination from an occurred event', () => {
    const map = eventDestinations(world(), [event({ entityId: 'box', containerId: 'person_a', slotId: null })]);
    expect(map.get('box')).toEqual({ containerId: 'person_a', slotId: null });
  });

  it('ignores failed goals even when the action occurred', () => {
    const failed = event({ entityId: 'box', containerId: 'person_a', slotId: null }, 'yes', 'failed');
    expect(eventDestinations(world(), [failed]).size).toBe(0);
  });

  it('ignores blocked events, unknown entities and unknown containers', () => {
    const state = world();
    const blocked = event({ entityId: 'box', containerId: 'person_a', slotId: null }, 'blocked');
    const ghost = event({ entityId: 'ghost', containerId: 'person_a', slotId: null });
    const nowhere = event({ entityId: 'box', containerId: 'nowhere', slotId: null });
    expect(eventDestinations(state, [blocked]).size).toBe(0);
    expect(eventDestinations(state, [ghost]).size).toBe(0);
    expect(eventDestinations(state, [nowhere]).size).toBe(0);
  });
});
