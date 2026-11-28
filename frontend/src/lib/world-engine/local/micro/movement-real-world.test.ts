import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { buildInitialState } from '../state';
import { buildScene } from '../semantics/actions';
import { buildActionStructure } from '../semantics/actions/structure';
import { informationHint } from '../semantics/settlement/fact-informations';
import { decomposeTask, strictConditionHits } from './task-progress';
import { createProgramSubtasks } from './subtasks';
import { resolveRuleTargets } from './targets';
import { destinationHint, programMoveAllowed } from './results';

const raw = JSON.parse(readFileSync(resolve('public/worlds/dragon-raja-free-day.world.json'), 'utf8')) as {
  initial: Parameters<typeof buildInitialState>[0];
};
const state = buildInitialState(raw.initial);
const scene = buildScene(state, state.protagonistId);

function moveGate(text: string) {
  const structure = buildActionStructure(text, scene, state, 2);
  const sa = structure.subActions[0];
  return programMoveAllowed({
    text: sa.text, category: sa.category, destination: sa.destination,
    memberId: state.protagonistId, protagonistId: state.protagonistId,
    currentContainer: state.characters[state.protagonistId].position.containerId,
    isLocation: Boolean(sa.destination && state.initial.locations[sa.destination.containerId]),
  });
}

describe('program movement on the real world (S10 pre-flight)', () => {
  it('turns the real shed input into a confirmed program move', () => {
    const structure = buildActionStructure('我贴着服务巷的低墙往器材棚走，进门后先看领用台后面有没有人，再找林亦舟。', scene, state, 2);
    expect(structure.subActions[0].category).toBe('move');
    expect(structure.subActions[0].destination?.containerId).toBe('shed');
    expect(moveGate('我贴着服务巷的低墙往器材棚走，进门后先看领用台后面有没有人，再找林亦舟。')).toBe(true);
    expect(destinationHint('路明非贴着服务巷的低墙往器材棚走', state, 'lu')).toBe('lu:shed');
  });

  it('keeps 往…方向走 out of movement', () => {
    expect(buildActionStructure('我沿着服务巷的墙根往器材棚方向走，脚步放轻，注意前面的门口。', scene, state, 2).destination).toBeNull();
  });

  it('blocks a toward-walk that stops outside', () => {
    expect(buildActionStructure('我往器材棚走，停在门外听里面的动静。', scene, state, 2).destination?.containerId).toBe('shed');
    expect(moveGate('我往器材棚走，停在门外听里面的动静。')).toBe(false);
  });

  it('confirms the joint move to the west arcade even though it ends with 停住', () => {
    expect(buildActionStructure('我跟诺诺说一起走，两人沿着器材棚外侧低姿快走到西回廊，贴着廊柱停住。', scene, state, 2).destination?.containerId).toBe('west_arcade');
    expect(moveGate('我跟诺诺说一起走，两人沿着器材棚外侧低姿快走到西回廊，贴着廊柱停住。')).toBe(true);
  });

  it('extracts a route fact from the real map for the extra scenario', () => {
    const info = informationHint('我翻看赛区路线图，找出从服务巷到西回廊的替代路线，记下跨溪小桥的位置。', ['map'], state, 'achieved', 'lu', 'lane');
    expect(info?.entityId).toBe('map');
    expect(info?.text).toContain('跨溪小桥');
  });

  it('turns a real map info fact into a related program subgoal', async () => {
    const out = await createProgramSubtasks({
      state, ownerIds: ['lu'],
      facts: [{ id: 'f1', memberId: 'lu', text: '路明非翻看赛区路线图（达到目的）；信息=map:图上画出庭院、东西回廊、跨溪小桥、钟楼与白线撤离路。' }],
    });
    expect(out?.subtasks.length).toBeGreaterThan(0);
    expect(out?.subtasks[0]?.parentTaskId).toBe('task_lu_route');
  });

  it('resolves the present NPC named in the extra ask-for-help input', () => {
    expect(resolveRuleTargets('我请诺诺帮我找一条安全的器材路线，顺便问她器材棚里还有没有备用电池。', scene, 2)).toEqual(['nono']);
  });

  it('counts 戴上 as the 戴好 goal action, but not 摘下', () => {
    const conditions = decomposeTask('把胸前护目镜戴好并确认镜片没有裂纹', state, '路明非');
    expect(strictConditionHits(conditions, '路明非把护目镜戴上，确认镜片没有裂纹（达到目的）'))
      .toEqual(expect.arrayContaining(['动作=戴好', '确认=确认']));
    expect(strictConditionHits(conditions, '路明非把护目镜摘下来（达到目的）')).not.toContain('动作=戴好');
  });

  it('does not move for the hesitate-outside input', () => {
    const text = '我朝器材棚方向走，但停在门外听里面的动静，不进器材棚。';
    expect(buildActionStructure(text, scene, state, 2).destination).toBeNull();
    expect(moveGate(text)).toBe(false);
  });

  it('moves for the joint-enter input', () => {
    const text = '我和诺诺一起走进器材棚，分头查看领用台和器材笼。';
    expect(buildActionStructure(text, scene, state, 2).destination?.containerId).toBe('shed');
    expect(moveGate(text)).toBe(true);
  });
});
