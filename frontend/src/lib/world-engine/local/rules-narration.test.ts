import { describe, expect, it } from 'vitest';
import { SHORT_STATE } from '../runtime/b3-short-samples';
import type { InitialState } from '../types';
import { instructNarrationInput } from './prompt';
import { rulesNarration } from './rules-narration';
import { buildInitialState } from './state';

function narrate() {
  const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
  const resultsText = '周宁：把枪放在桌上。（没有成功）；林川：看了他一眼。（达到目的）';
  const { sentences } = instructNarrationInput(null, {}, state, 'person_c', '我把枪放在桌上', resultsText);
  const text = rulesNarration({
    sentences, resultsText,
    names: Object.values(state.initial.characters).map((entry) => String(entry.name ?? '')),
    protagonist: '周宁',
  });
  return { sentences, text };
}

describe('rules narration candidate', () => {
  it('writes every settlement result with its outcome label', () => {
    const { text } = narrate();
    expect(text).toContain('周宁把枪放在桌上，却没有成功');
    expect(text).toContain('林川看了他一眼');
    expect(text).not.toContain('（没有成功）');
    expect(text).toContain('现在在走廊');
  });

  it('keeps a separator when a settlement splits one action into two lines', () => {
    const text = rulesNarration({
      sentences: [],
      resultsText: '路明非：停在服务巷的墙边，先把规则牌看清楚（达到目的）抬头打量巷口和器材棚方向。（达到目的）',
      names: ['路明非'], protagonist: '路明非',
    });
    expect(text).toContain('路明非停在服务巷的墙边，先把规则牌看清楚，抬头打量巷口和器材棚方向');
  });

  it('turns a mid-sentence first person into the protagonist name', () => {
    const text = rulesNarration({
      sentences: ['玩家这回合让路明非做的事：等这一轮结束后，我再往前走一步。'],
      resultsText: '', names: ['路明非'], protagonist: '路明非',
    });
    expect(text).toContain('路明非等这一轮结束后，路明非再往前走一步');
    expect(text).not.toContain('我');
  });

  it('keeps first person inside a quoted line', () => {
    const text = rulesNarration({
      sentences: ['玩家这回合让路明非做的事：对诺诺说“我会等你”。'],
      resultsText: '', names: ['路明非', '诺诺'], protagonist: '路明非',
    });
    expect(text).toContain('路明非对诺诺说“我会等你”');
  });

  it('writes state sentences and identical result lines once per turn', () => {
    const state = buildInitialState(structuredClone(SHORT_STATE.initial) as unknown as InitialState);
    const resultsText = '周宁：把枪放在桌上。（没有成功）';
    const { sentences } = instructNarrationInput(null, {}, state, 'person_c', '我把枪放在桌上', resultsText);
    const skip = new Set<string>();
    const skipResults = new Set<string>();
    const input = {
      sentences, resultsText, skipFacts: skip, skipResults,
      names: ['周宁', '林川'], protagonist: '周宁',
    };
    const first = rulesNarration(input);
    const second = rulesNarration(input);
    expect(first).toContain('现在在走廊');
    expect(first).toContain('却没有成功');
    // The scene is not repeated; an identical result line is not repeated either.
    expect(second).not.toContain('现在在走廊');
    expect(second).not.toContain('屋里有');
    expect(second).not.toContain('却没有成功');
  });
});
