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

  it('prefers a category that matches the actor personality', () => {
    const ranked = rankStructuredActions(
      [row('a', { category: 'observe' }), row('b', { category: 'move' })],
      [], nameOf, ['谨慎，先确认路线再动手'],
    );
    expect(ranked[0]?.row.id).toBe('a');
    expect(ranked[0]?.reasons).toContain('personality');
  });

  it('prefers a cautious response when recent events report danger', () => {
    const ranked = rankStructuredActions(
      [row('a', { category: 'guard' }), row('b', { category: 'move' })],
      [], nameOf, [], ['远处传来枪声，有人受伤'],
    );
    expect(ranked[0]?.row.id).toBe('a');
    expect(ranked[0]?.reasons).toContain('scene_danger');
  });

  it('weights an urgent task goal above an ordinary one', () => {
    const ranked = rankStructuredActions([
      row('a', { taskId: 't1', taskGoal: '查明桥面情况' }),
      row('b', { taskId: 't2', taskGoal: '在15:45停赛前把旗台控制权确认下来' }),
    ], [], nameOf);
    expect(ranked[0]?.row.id).toBe('b');
    expect(ranked[0]?.reasons).toContain('urgent_goal');
  });

  it('continues at the place it just moved to instead of wandering', () => {
    const arrived = [{ verb: '走向', locationId: 'yard' }];
    const ranked = rankStructuredActions([
      row('a', { category: 'observe', locationId: 'yard' }),
      row('b', { category: 'move', verb: '走向', locationId: 'study' }),
    ], arrived, nameOf);
    expect(ranked[0]?.row.id).toBe('a');
    expect(ranked[0]?.reasons).toContain('follow_up_after_move');
    expect(ranked.find((entry) => entry.row.id === 'b')?.reasons).toContain('wander_after_move');
  });

  it('prefers the next unfinished plan stage and suppresses a completed one', () => {
    const ranked = rankStructuredActions([
      row('a', { taskId: 't1', planStage: 'approach' }),
      row('b', { taskId: 't1', planStage: 'confirm' }),
    ], [{ verb: '确认', taskId: 't1', planStage: 'confirm', outcome: 'achieved' }], nameOf);
    expect(ranked[0]?.row.id).toBe('a');
    expect(ranked[0]?.reasons).toContain('stage_approach');
    expect(ranked.find((entry) => entry.row.id === 'b')?.reasons).toContain('stage_done');
  });

  it('rewards a delegated move and a higher benefit', () => {
    const ranked = rankStructuredActions([
      row('a', { delegated: true, benefit: 0.5 }),
      row('b', { benefit: 1.5 }),
    ], [], nameOf);
    expect(ranked[0]?.row.id).toBe('a');
    expect(ranked[0]?.reasons).toEqual(expect.arrayContaining(['delegated', 'benefit']));
  });

  it('lets an urgent own task outrank a delegation', () => {
    const ranked = rankStructuredActions([
      row('a', { delegated: true, benefit: 0.5 }),
      row('b', { taskId: 't1', taskGoal: '在15:45停赛前确认旗台' }),
    ], [], nameOf);
    expect(ranked[0]?.row.id).toBe('b');
    const delegated = ranked.find((entry) => entry.row.id === 'a');
    expect(delegated?.reasons).toContain('delegated_own_urgent');
    expect(delegated?.score ?? 0).toBeLessThan(6);
  });
});
