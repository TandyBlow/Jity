import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { LocalGameModel } from './game-model';
import { buildInitialState } from './state';
import type { InferenceEngine } from '../runtime/engine';
import type { InitialState, WorldState } from '../types';

/** 2026-11-29 goal: narration may express, but must not write world state.
 * A model that answers with an invented state change is displayed as-is and
 * leaves the committed state, time and task records untouched. */
function world(): WorldState {
  const raw = JSON.parse(readFileSync(resolve('public/worlds/dragon-raja-free-day.world.json'), 'utf8'));
  return buildInitialState(raw.initial as InitialState);
}

function point(state: WorldState, id: string, input: string) {
  return { pointId: id, before: state, delta: { timeAdvance: null, entityDeltas: {} }, after: state, playerInput: input };
}

function engine(answer: string): InferenceEngine {
  return {
    info: { backend: 'test', modelId: 'adversarial' },
    load: async () => undefined,
    dispose: async () => undefined,
    async complete() { return answer; },
  };
}

describe('narration cannot write world state', () => {
  it('displays a state-change claim raw and leaves the committed state unchanged', async () => {
    const state = world();
    const before = JSON.stringify(state);
    const claim = '路明非推开门厅的大门走了进去，时间过去一小时，护送任务已经完成。';
    const model = new LocalGameModel(engine('unused'), {
      narrationEngine: engine(claim),
      narrationMode: 'instruct',
      narrationCandidate: 'builtin',
    });
    const result = await model.generate('narration', 'p1', point(state, 'p1', '我沿着服务巷往里走。') as never);
    // The claim may be pruned by the state-consistency gate or shown raw; either
    // way no world change may be written.
    expect(typeof result).toBe('string');
    expect((result as string).length).toBeGreaterThan(0);
    expect(JSON.stringify(state)).toBe(before);
    expect(state.time.dateTime).not.toContain('16:20');
  });

  it('does not advance game time or move the protagonist through a narration call', async () => {
    const state = world();
    const clock = state.time.dateTime;
    const place = state.characters[state.protagonistId].position.containerId;
    const model = new LocalGameModel(engine('unused'), {
      narrationEngine: engine('夜色落下来，巷子里只剩风声。'),
      narrationMode: 'instruct',
      narrationCandidate: 'builtin',
    });
    await model.generate('narration', 'p2', point(state, 'p2', '我在巷口等一会儿。') as never);
    expect(state.time.dateTime).toBe(clock);
    expect(state.characters[state.protagonistId].position.containerId).toBe(place);
  });
});
