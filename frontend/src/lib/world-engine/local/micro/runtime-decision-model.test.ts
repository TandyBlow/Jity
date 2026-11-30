import { describe, expect, it } from 'vitest';
import weights from '../../../../../public/micro/runtime-decision-lr.json';
import { scoreDecision, type DecisionWeights } from './decision-model';

const model = weights as unknown as DecisionWeights;
const charge = '我直接冲进庭院。 ';

describe('runtime protagonist LR (80-row, experimental)', () => {
  it('loads with the decision-grid schema', () => {
    expect(model.format).toBe('decision-grid-lr-v1');
    expect(model.classes).toEqual(['accept', 'adjust', 'hesitate', 'refuse', 'delay']);
    expect(model.terms.length).toBe(model.idf.length);
  });

  it('reacts to the five condition facts on the same input', () => {
    const decisions = {
      no_gear: scoreDecision(model, charge).decision,
      injured: scoreDecision(model, `${charge} 护具已经穿戴好 有同伴受伤倒地`).decision,
      danger: scoreDecision(model, `${charge} 护具已经穿戴好 知道那边正在交火`).decision,
      prove: scoreDecision(model, `${charge} 护具已经穿戴好 急着证明自己的能力`).decision,
      ready: scoreDecision(model, `${charge} 护具已经穿戴好 已经做好行动准备`).decision,
    };
    expect(decisions.no_gear).toBe('adjust');
    expect(decisions.injured).toBe('adjust');
    expect(decisions.prove).toBe('accept');
    expect(decisions.ready).toBe('accept');
    expect(new Set(Object.values(decisions)).size).toBeGreaterThanOrEqual(2);
  });

  it('returns a trained class for an unseen input', () => {
    const { decision } = scoreDecision(model, '我把护目镜递给诺诺，然后走进庭院。 护具已经穿戴好');
    expect(model.classes).toContain(decision);
  });
});
