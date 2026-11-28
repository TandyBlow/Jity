import { describe, expect, it } from 'vitest';
import fixture from './grouping-model-fixture.json';
import { groupingScore, sameClause } from './grouping-model';

const NAMES = ['路明非', '诺诺', '芬格尔', '秦越', '林亦舟', '楚子航', '凯撒', '顾岚', '唐骁', '夏弥', '绘梨衣',
  '曼施坦因', '苏茜', '沈澄', '周映', '富山雅史', '阿豹', '对方'];

describe('grouping model parity', () => {
  it('reproduces the exported scores on real fragment pairs', () => {
    for (const row of fixture as Array<{ textA: string; kindA: string; textB: string; kindB: string; prev: string; next: string; score: number; pred: number }>) {
      const pair = { textA: row.textA, kindA: row.kindA, textB: row.textB, kindB: row.kindB, prev: row.prev, next: row.next };
      expect(groupingScore(pair, NAMES)).toBeCloseTo(row.score, 3);
      expect(sameClause(pair, NAMES)).toBe(row.pred === 1);
    }
  });
});
