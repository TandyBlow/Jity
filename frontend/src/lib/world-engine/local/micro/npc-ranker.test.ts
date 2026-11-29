import { describe, expect, it } from 'vitest';
import weights from '../../../../../public/micro/npc-ranker-lr.json';
import fixture from './npc-ranker-test-fixture.json';
import {
  createNpcRanker, npcRankerContext, scoreNpcText, type NpcRankerWeights,
} from './npc-ranker';

const model = weights as unknown as NpcRankerWeights;

function trainingText(set: (typeof fixture)[number], text: string): string {
  return `世界：${set.world} 状态：${set.state} 角色：${set.actor} 目标：${set.goal} 候选：${text}`;
}

describe('npc candidate ranker (S50)', () => {
  it('reproduces the exported logistic scores and the 15/21 held-out choices', () => {
    let correct = 0;
    for (const set of fixture) {
      const scores = set.candidates.map((candidate) => scoreNpcText(model, trainingText(set, candidate.text)));
      const predicted = set.candidates[scores.indexOf(Math.max(...scores))].text;
      const expected = set.candidates[set.candidates.map((row) => row.score).indexOf(Math.max(...set.candidates.map((row) => row.score)))].text;
      expect(predicted, set.id).toBe(expected);
      if (predicted === set.choice) correct += 1;
    }
    expect(correct / fixture.length).toBeCloseTo(0.714, 3);
  });

  it('projects a scene into the trained context shape', () => {
    expect(npcRankerContext({
      actorId: 'ally', actorName: '阿宁', personality: ['谨慎'], sanity: 60,
      tasks: [{ id: 't1', goal: '守住大厅', status: 'pending' }],
      visible: [{ id: 'hero', name: '路明非' }], items: [{ id: 'knife', name: '短刀' }], held: [],
      recentEvents: ['门被推开。', '灯灭了。', '有人在走廊。'],
      worldId: 'world_test', roomName: '大厅',
      candidates: [],
    })).toBe('世界：world_test 状态：房间=大厅；人物=路明非；物品=短刀；事件=灯灭了。；有人在走廊。'
      + ' 角色=阿宁 目标=守住大厅');
  });

  it('returns the model order for the given candidates', () => {
    const ranker = createNpcRanker(model);
    const result = ranker({
      actorId: 'ally', actorName: '阿宁', personality: [], sanity: 60, tasks: [],
      visible: [], items: [], held: [], recentEvents: [], worldId: 'w', roomName: '大厅',
      candidates: [{ id: 'c1', text: '阿宁留在原地等待。', category: 'wait', taskGoal: null }],
    });
    expect(result?.order).toEqual(['c1']);
  });
});
