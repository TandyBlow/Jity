import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { buildInitialState } from '../state';
import { buildScene } from '../semantics/actions';
import { buildActionStructure } from '../semantics/actions/structure';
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
});
