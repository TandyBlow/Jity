import { describe, expect, it } from 'vitest';
import { SHORT_STATE } from '../runtime/b3-short-samples';
import type { InitialState } from '../types';
import { factVisibleToPov, instructNarrationInput } from './prompt';
import { buildInitialState } from './state';

describe('instruct narration input', () => {
  it('drops an action place the point never moved to', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    const { brief } = instructNarrationInput(
      null, {}, state, 'person_c',
      '我在门厅的长椅旁等一会儿，听走廊那边的声音。',
      '周宁：在门厅的长椅旁等一会儿。；林川：看了他一眼。',
    );
    // The committed position is 走廊; 门厅 was only the player's intent.
    // The corridor's background may mention the hall; the action and its
    // repeated result must not carry the unexecuted place.
    expect(brief).not.toMatch(/玩家这回合让周宁做的事：[^。]*门厅/u);
    expect(brief).not.toContain('周宁：在门厅');
    expect(brief).toContain('周宁现在在走廊');
    expect(brief).toContain('听走廊那边的声音');
    expect(brief).toContain('林川：看了他一眼');
    // The standard prompt states ownership: the short gun belongs to its
    // holder, never to the viewpoint by default.
    const { prompt } = instructNarrationInput(null, {}, state, 'person_c', '', '');
    expect(prompt).toContain('每个人物的伤势、衣物和物品只属于本人');
    expect(prompt).toContain('主角只拿自己持有的物品');
    expect(prompt).toContain('只有结算结果里实际发生的动作才算发生');
  });

  it('maps environment and involved-entity ids to names in the brief', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    const { brief } = instructNarrationInput(
      null, {}, state, 'person_c',
      '我把盒子打开。',
      '周宁：把盒子打开。（达到目的）；环境=box:盒盖已经被彻底打开；涉及=person_a',
    );
    expect(brief).not.toContain('环境=box');
    expect(brief).not.toContain('涉及=person_a');
    expect(brief).toContain('盒子：盒盖已经被彻底打开');
    expect(brief).toContain('涉及：林川');
  });

  it('carries settled location changes into the brief', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    const { brief } = instructNarrationInput(
      null, { entityDeltas: { corridor: { entityId: 'corridor', appearanceChanges: [
        { id: 'change_lights', text: '走廊的灯灭了。', supersedes: [] },
      ] } } }, state, 'person_c', '', '',
    );
    expect(brief).toContain('走廊：走廊的灯灭了');
  });

  it('keeps a long settled change inside the room-item description', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    const change = '盒盖已经被彻底翻开，里面的东西看得一清二楚，旁边的封条也撕开了，盒底的编号还留在原处';
    state.items.box.appearanceChanges = [{
      id: 'change_box_open', text: change, supersedes: [],
      sourcePointId: 'point_x', sourceSequence: 1, active: true,
    }];
    const { brief } = instructNarrationInput(null, {}, state, 'person_c', '我把盒子打开。', '');
    expect(brief).toContain(change);
  });

  it('drops settlement bookkeeping ids from the brief', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    const { brief } = instructNarrationInput(
      null, {}, state, 'person_c',
      '我把弹匣塞进背心的胸袋。',
      '周宁：把弹匣塞进背心的胸袋。（达到目的）；去向=spare_mag2:jacket_c/slot_chest',
    );
    // Internal ids are engine bookkeeping; the writer must not copy them.
    expect(brief).not.toContain('去向=');
    expect(brief).not.toContain('spare_mag2');
    expect(brief).toContain('把弹匣塞进背心的胸袋');
  });

  it('keeps looking toward another place but drops standing there', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    const { brief } = instructNarrationInput(
      null, {}, state, 'person_c',
      '我在门厅的长椅旁等一会儿，再抬头打量走廊方向。',
    );
    // 走廊 is where the point actually is; 门厅 is only the player's claim.
    expect(brief).not.toMatch(/玩家这回合让[^。]*门厅/u);
    expect(brief).toContain('玩家这回合让周宁做的事：再抬头打量走廊方向。');
    // No dangling comma from the dropped clause.
    expect(brief).not.toMatch(/[，,]。。/u);
  });

  it('carries the protagonist decision into the brief (S32)', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    const { brief } = instructNarrationInput(
      null, {}, state, 'person_c', '我直接冲进书房。', '', '', 'scene', false,
      { decision: 'hesitate', reason: '没有护具', preservesIntent: false },
    );
    expect(brief).toContain('主角本回合的决定：hesitate');
    expect(brief).toContain('本回合没有行动');
    expect(brief).toContain('改变了行动意图');
  });

  it('hides a settled fact whose actor is in another room (S38)', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    expect(factVisibleToPov(state, { actorId: 'person_a' }, 'person_c')).toBe(true);
    const moved = {
      ...state,
      characters: { ...state.characters, person_a: { ...state.characters.person_a, position: { containerId: 'hall' } } },
    };
    expect(factVisibleToPov(moved, { actorId: 'person_a' }, 'person_c')).toBe(false);
    expect(factVisibleToPov(moved, { actorId: 'person_a', targetId: 'person_c' }, 'person_c')).toBe(true);
    expect(factVisibleToPov(moved, { actorId: 'person_c' }, 'person_c')).toBe(true);
  });
});

