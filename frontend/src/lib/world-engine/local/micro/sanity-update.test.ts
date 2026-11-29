import { describe, expect, it } from 'vitest';
import { sanityUpdateText } from './sanity-update';

describe('sanity update projection (S49)', () => {
  it('matches the T56 training text shape', () => {
    expect(sanityUpdateText({
      currentSanity: 40,
      personality: '谨慎，遇事先退半步',
      facts: ['甲冲进交火区（没有成功）。', '甲退到墙后。'],
    })).toBe('人格：谨慎，遇事先退半步 理智：40 关系： 事件：甲冲进交火区（没有成功）。；甲退到墙后。');
  });
});
