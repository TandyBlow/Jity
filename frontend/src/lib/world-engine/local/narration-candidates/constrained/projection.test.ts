/** Projection invariants locked after the E2 material gap fix. */
import { describe, expect, it } from 'vitest';
import { SHORT_STATE } from '../../../runtime/b3-short-samples';
import type { CommittedRead } from '../../../runtime/committed-narration';
import type { InitialState } from '../../../types';
import { buildInitialState } from '../../state';
import { projectConstrainedScene } from './projection';

const rootRead = (state: ReturnType<typeof buildInitialState>): CommittedRead => ({
  state, pointId: 'point_root', version: 0, stateDigest: 'digest', previousPointId: null,
  entityDeltas: {}, timeAdvance: null,
});

describe('constrained projection scene material', () => {
  it('carries an item held by the viewpoint as a room object', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    // The box is in the protagonist's hands, not on the floor.
    state.items.box.position = { containerId: 'person_c', slotId: null, relativeTo: null };
    const { scene } = projectConstrainedScene(rootRead(state), null, { inputText: '我打开盒子。' });
    const box = scene.objects.find((object) => object.id === 'box');
    expect(box).toBeTruthy();
    expect(box?.note).toContain('盒盖关闭');
  });
});
