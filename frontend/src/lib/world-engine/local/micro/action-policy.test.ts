import { describe, expect, it } from 'vitest';
import type { StructuredAction } from './action-space';
import { rankStructuredActions } from './action-policy';

const row = (id: string, overrides: Partial<StructuredAction> = {}): StructuredAction => ({
  id, category: 'communicate', verb: '求助', text: `t${id}`, taskId: null, taskGoal: null, ...overrides,
});

const nameOf = (id: string) => ({ ally: '阿宁', torch: '手电' } as Record<string, string>)[id] ?? id;

describe('structured action ranking (W1 prototype)', () => {
  it('prefers a task-linked candidate over a neutral one', () => {
    const ranked = rankStructuredActions([row('a'), row('b', { taskId: 't1', taskGoal: '找到手电' })], [], nameOf);
    expect(ranked[0]?.row.id).toBe('b');
    expect(ranked[0]?.reasons).toContain('task');
  });

  it('adds a goal-entity bonus when the task goal names the object', () => {
    const ranked = rankStructuredActions([
      row('a', { taskId: 't1', taskGoal: '找到手电', objectId: 'torch' }),
      row('b', { taskId: 't1', taskGoal: '找到手电' }),
    ], [], nameOf);
    expect(ranked[0]?.row.id).toBe('a');
    expect(ranked[0]?.reasons).toContain('goal_names_entity');
  });

  it('suppresses the same verb/object signature used recently', () => {
    const used = row('a', { taskId: 't1', taskGoal: '找到手电', objectId: 'torch' });
    const fresh = row('b', { taskId: 't1', taskGoal: '找到手电', targetId: 'ally' });
    const ranked = rankStructuredActions([used, fresh], [used], nameOf);
    expect(ranked[0]?.row.id).toBe('b');
    expect(ranked.find((entry) => entry.row.id === 'a')?.reasons).toContain('recent_signature');
  });

  it('rewards a verb that has not been used recently', () => {
    const ranked = rankStructuredActions([row('a')], [row('x', { verb: '询问' })], nameOf);
    expect(ranked[0]?.reasons).toContain('new_verb');
  });
});
