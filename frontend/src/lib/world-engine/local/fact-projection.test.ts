import { describe, expect, it } from 'vitest';
import fixture from './projection-fixture.json';
import { projectFact } from './fact-projection';
import { rulesNarration } from './rules-narration';

const NAMES = ['路明非', '诺诺', '芬格尔', '秦越', '林亦舟', '楚子航', '凯撒', '顾岚', '唐骁', '夏弥', '绘梨衣',
  '曼施坦因', '苏茜', '沈澄', '周映', '富山雅史', '阿豹', '对方'];

describe('fact projection (N27 edit layer)', () => {
  it('matches the Python rule on every fixture', () => {
    const rows = fixture as Array<{ input: string; output: string | null }>;
    expect(rows.map((row) => projectFact(row.input, NAMES))).toEqual(rows.map((row) => row.output));
  });

  it('rewrites existential facts inside the rules renderer', () => {
    const text = rulesNarration({
      sentences: [
        '玩家这回合让路明非做的事：沿着墙根走。',
        '屋里有路明非的护目镜，镜片无裂纹，镜带松着，现挂在胸前而非戴在眼前。',
      ],
      resultsText: '',
      names: NAMES,
      protagonist: '路明非',
    });
    expect(text).toContain('路明非的护目镜挂在胸前，而不是戴在眼前，镜片没有裂纹，镜带松着。');
    expect(text).not.toContain('屋里有');
    // 同主语的“的”字短语不能被并进上一句
    expect(text).toContain('走。路明非的护目镜');
  });

  it('keeps facts that are not existential sentences verbatim', () => {
    const text = rulesNarration({
      sentences: ['场上照明弹亮起。'],
      resultsText: '',
      names: NAMES,
      protagonist: '路明非',
    });
    expect(text).toContain('场上照明弹亮起');
  });
});
