import { describe, expect, it } from 'vitest';
import { SHORT_STATE } from '../../../runtime/b3-short-samples';
import type { InitialState, SettlementEvent } from '../../../types';
import { buildInitialState } from '../../state';
import { eventBasisLine, verifyTaskAchievements } from './task-verifier';

const state = () => buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);

const event: SettlementEvent = {
  id: 'ev1', pointId: 'p', groupId: 'g', sequence: 0, memberId: 'person_a', actorId: 'person_a',
  action: { kind: 'guard', text: '林川守在走廊。（达到目的）', objectIds: [], targetIds: ['person_c'] },
  occurred: 'yes', goalOutcome: 'achieved', sourceFactId: 'f1', details: '守住了门',
};

describe('task verifier event context (D-149 S4)', () => {
  it('renders structured fields for the prompt', () => {
    const line = eventBasisLine(state(), event);
    expect(line).toContain('事件：林川 kind=guard');
    expect(line).toContain('occurred=yes goalOutcome=achieved');
    expect(line).toContain('目标=周宁');
    expect(line).toContain('细节=守住了门');
  });

  it('includes the structured event line in the verifier prompt', async () => {
    let captured = '';
    const engine = {
      info: { backend: 'stub', modelId: null },
      load: async () => {},
      complete: async (prompt: string) => {
        captured = prompt;
        return JSON.stringify({ judgments: [{ characterId: 'person_a', taskId: 'task_watch', satisfied: 'no', reason: '未达成' }] });
      },
      dispose: async () => {},
    } as never;
    const wrongFactEvent: SettlementEvent = { ...event, id: 'ev_other', sourceFactId: 'f2',
      action: { ...event.action, kind: 'observe' }, details: '别的事实' };
    const result = await verifyTaskAchievements(
      { engine, state: state(), results: { person_a: '林川守在走廊。（达到目的）' }, events: [wrongFactEvent, event], options: {} },
      [{ characterId: 'person_a', taskId: 'task_watch', basis: 'f1' }],
    );
    expect(result.judgments[0].satisfied).toBe('no');
    expect(captured).toContain('事件：林川 kind=guard');
    expect(captured).toContain('occurred=yes goalOutcome=achieved');
    // The same-actor event from another fact is present but must not be cited.
    expect(captured).not.toContain('kind=observe');
  });
});
