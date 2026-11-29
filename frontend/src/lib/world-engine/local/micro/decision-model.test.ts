import { describe, expect, it } from 'vitest';
import weights from '../../../../../public/micro/decision-grid-lr.json';
import fixture from './decision-grid-test-fixture.json';
import {
  createDecisionModel, decisionModelText, scoreDecision, type DecisionWeights,
} from './decision-model';

const model = weights as unknown as DecisionWeights;

describe('decision-grid linear model (S48)', () => {
  it('reproduces the exported predictions on the 25 scenario-held-out rows', () => {
    let correct = 0;
    for (const row of fixture) {
      const { decision } = scoreDecision(model, row.text);
      expect(decision, row.id).toBe(row.expected);
      if (decision === row.decision) correct += 1;
    }
    expect(correct / fixture.length).toBeCloseTo(0.8, 5);
  });

  it('projects runtime fields into the training text shape', () => {
    expect(decisionModelText({
      text: '我直接冲进庭院', personality: ['谨慎', '遇事先退半步'], sanity: 40,
      tasks: ['把药送到药铺'], knowledge: ['知道那边正在交火'], experience: [],
    })).toBe('我直接冲进庭院 personality=谨慎，遇事先退半步 sanity=理智 40/100'
      + ' tasks=把药送到药铺 knowledge=知道那边正在交火 experience=无');
  });

  it('returns a verdict with the trained class', () => {
    const verdict = createDecisionModel(model)({
      text: '我直接冲进庭院', personality: ['谨慎'], sanity: 60,
      tasks: ['把药送到药铺'], knowledge: [], experience: [],
    });
    expect(['accept', 'adjust', 'hesitate', 'refuse', 'delay']).toContain(verdict.decision);
    expect(verdict.reason).toBe('');
  });
});
