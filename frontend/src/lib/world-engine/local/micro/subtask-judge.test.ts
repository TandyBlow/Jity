import { describe, expect, it } from 'vitest';
import { buildTestWorld } from '../semantics/actions/fixtures';
import type { MicroSubtasksFn } from '../semantics/settlement/types';
import { createJudgedSubtasks, subtaskJudgeText } from './subtask-judge';

const request = () => ({
  state: buildTestWorld(),
  facts: [{ id: 'f1', memberId: 'hero', text: '路明非确认了后门的通行情况。' }],
  ownerIds: ['hero'],
});

const base: MicroSubtasksFn = () => ({
  source: 'program',
  subtasks: [
    { characterId: 'hero', parentTaskId: 'task_hero_key', goal: '确认后门是否仍能通行', basis: 'f1' },
    { characterId: 'hero', parentTaskId: 'task_hero_key', goal: '守住大厅木门', basis: 'f1' },
  ],
});

describe('subtask validity judge (S52)', () => {
  it('projects the proposal into the T59 training shape', () => {
    expect(subtaskJudgeText({
      parentGoal: '找到后门的钥匙', stateText: '房间=大厅；在场=阿宁', event: 'f1',
      subtask: '确认后门是否仍能通行', owner: '路明非',
    })).toBe('父任务：找到后门的钥匙 状态：房间=大厅；在场=阿宁 事件：f1 提议：确认后门是否仍能通行 执行者：路明非');
  });

  it('drops a confident invalid proposal and keeps a valid one', async () => {
    const seen: string[] = [];
    const judged = createJudgedSubtasks(base, (input) => {
      seen.push(input.parentGoal);
      return input.subtask.includes('通行')
        ? { label: 'valid', confidence: 0.99 }
        : { label: 'restatement', confidence: 0.9 };
    });
    const proposal = await judged(request());
    expect(proposal?.subtasks.map((row) => row.goal)).toEqual(['确认后门是否仍能通行']);
    expect(seen[0]).toBe('找到后门的钥匙');
  });

  it('keeps proposals when the judge is unsure, null or fails', async () => {
    const low = createJudgedSubtasks(base, () => ({ label: 'parent_conflict', confidence: 0.3 }));
    expect((await low(request()))?.subtasks).toHaveLength(2);
    const abstain = createJudgedSubtasks(base, () => null);
    expect((await abstain(request()))?.subtasks).toHaveLength(2);
    const broken = createJudgedSubtasks(base, () => { throw new Error('model'); });
    expect((await broken(request()))?.subtasks).toHaveLength(2);
  });
});
