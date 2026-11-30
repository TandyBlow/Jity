import { describe, expect, it } from 'vitest';
import { buildTestWorld } from '../semantics/actions/fixtures';
import { createProgramSubtasks } from './subtasks';

function state() {
  const world = buildTestWorld();
  world.characters.hero.tasks.task_hero_key.goal = '把手电打开并确认电量';
  world.initial.characters.hero.tasks.task_hero_key.goal = '把手电打开并确认电量';
  return world;
}

describe('program subtask proposer', () => {
  it('does not restate a read as 查看X上的内容 (S13 finding)', async () => {
    // Real run: reading the route map produced the info fact and the program
    // committed "查看赛区路线图上的内容" — the action the player just did.
    const out = await createProgramSubtasks({
      state: state(), ownerIds: ['hero'],
      facts: [{ id: 'f1', memberId: 'hero', text: '路明非打开手电并确认电量（达到目的）；信息=torch:开关在侧边' }],
    });
    expect(out?.subtasks).toEqual([]);
  });

  it('turns a partial environment change into a concrete follow-up', async () => {
    const out = await createProgramSubtasks({
      state: state(), ownerIds: ['hero'],
      facts: [{ id: 'f1', memberId: 'hero', text: '路明非拧开手电（只完成一部分）；环境=torch:已被部分拧开' }],
    });
    expect(out?.subtasks).toEqual([
      expect.objectContaining({ parentTaskId: 'task_hero_key', goal: '把手电完全拧开', basis: 'f1' }),
    ]);
  });

  it('proposes a route check only for a registered place', async () => {
    const world = state();
    world.characters.hero.tasks.task_hero_key.goal = '确认书房的通行路线';
    world.initial.characters.hero.tasks.task_hero_key.goal = '确认书房的通行路线';
    const ok = await createProgramSubtasks({
      state: world, ownerIds: ['hero'],
      facts: [{ id: 'f1', memberId: 'hero', text: '路明非确认了书房的通行情况（达到目的）。' }],
    });
    expect(ok?.subtasks[0]?.goal).toBe('确认书房是否仍能通行');
    const bad = await createProgramSubtasks({
      state: world, ownerIds: ['hero'],
      facts: [{ id: 'f2', memberId: 'hero', text: '路明非确认了短讯机电池与相机的情况（达到目的）。' }],
    });
    expect(bad?.subtasks).toEqual([]);
  });

  it('returns no new goal when the fact has no structured marker', async () => {
    const out = await createProgramSubtasks({
      state: state(), ownerIds: ['hero'],
      facts: [{ id: 'f1', memberId: 'hero', text: '路明非打开手电并确认电量（达到目的）。' }],
    });
    expect(out?.subtasks).toEqual([]);
  });

  it('does not propose the same goal twice', async () => {
    const world = state();
    const fact = { id: 'f1', memberId: 'hero', text: '路明非拧开手电（只完成一部分）；环境=torch:已被部分拧开' };
    const first = await createProgramSubtasks({ state: world, ownerIds: ['hero'], facts: [fact] });
    const goal = first?.subtasks[0]?.goal ?? '';
    world.characters.hero.tasks.task_new = {
      id: 'task_new', ownerId: 'hero', parentTaskId: 'task_hero_key', goal, status: 'pending',
    };
    const second = await createProgramSubtasks({ state: world, ownerIds: ['hero'], facts: [fact] });
    expect(second?.subtasks).toEqual([]);
  });
});
