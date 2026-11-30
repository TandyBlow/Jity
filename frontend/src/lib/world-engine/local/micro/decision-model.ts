/** S48: browser scorer for the data Agent's decision-grid model.
 *
 * The weights are a char 1-3 gram TF-IDF vocabulary plus a multinomial
 * logistic regression (43k parameters), exported by
 * artifacts/goal/decision-model/train_export.py. Scoring mirrors sklearn:
 * lowercase, count known char n-grams, tf*idf, l2 norm, coef dot, argmax in
 * ascending feature order. The trained labels are assistant judgments, not
 * program outputs; the regex arm in protagonist.ts stays the control.
 */
import type {
  ProtagonistDecisionInput, ProtagonistDecisionModel, ProtagonistVerdict,
} from './protagonist';

export interface DecisionWeights {
  format: string;
  classes: string[];
  terms: string[];
  idf: number[];
  coef: number[][];
  intercept: number[];
  meta?: Record<string, unknown>;
}

export function runtimeDecisionText(input: ProtagonistDecisionInput): string {
  return `${input.text} ${(input.facts ?? input.knowledge).join(' ')}`.trim();
}

export function decisionModelText(input: ProtagonistDecisionInput): string {
  return `${input.text} personality=${input.personality.join('，') || '无'}`
    + ` sanity=理智 ${input.sanity}/100`
    + ` tasks=${input.tasks.join('；') || '无'}`
    + ` knowledge=${input.knowledge.join('；') || '无'}`
    + ` experience=${input.experience.join('；') || '无'}`;
}

function readWeights(value: unknown): DecisionWeights {
  if (!value || typeof value !== 'object') throw new Error('decision_model_invalid');
  const record = value as Partial<DecisionWeights>;
  if (record.format !== 'decision-grid-lr-v1') throw new Error('decision_model_format');
  if (!Array.isArray(record.classes) || !Array.isArray(record.terms) || !Array.isArray(record.idf)
    || !Array.isArray(record.coef) || !Array.isArray(record.intercept)) throw new Error('decision_model_shape');
  const size = record.terms.length;
  if (record.idf.length !== size || record.intercept.length !== record.classes.length
    || record.coef.length !== record.classes.length
    || record.coef.some((row) => !Array.isArray(row) || row.length !== size)) {
    throw new Error('decision_model_shape');
  }
  return record as DecisionWeights;
}

export function scoreDecision(weights: DecisionWeights, text: string): { decision: string; scores: number[] } {
  const index = new Map<string, number>();
  weights.terms.forEach((term, position) => index.set(term, position));
  const counts = new Map<number, number>();
  const lowered = text.toLowerCase();
  for (const n of [1, 2, 3]) {
    for (let i = 0; i + n <= lowered.length; i += 1) {
      const position = index.get(lowered.slice(i, i + n));
      if (position !== undefined) counts.set(position, (counts.get(position) ?? 0) + 1);
    }
  }
  let norm = 0;
  for (const [position, count] of counts) norm += (count * weights.idf[position]) ** 2;
  norm = Math.sqrt(norm);
  const scores = weights.intercept.slice();
  if (norm > 0) {
    for (const position of [...counts.keys()].sort((left, right) => left - right)) {
      const value = (counts.get(position) ?? 0) * weights.idf[position] / norm;
      for (let row = 0; row < scores.length; row += 1) scores[row] += value * weights.coef[row][position];
    }
  }
  let best = 0;
  for (let row = 1; row < scores.length; row += 1) if (scores[row] > scores[best]) best = row;
  return { decision: weights.classes[best], scores };
}

export function createDecisionModel(weights: DecisionWeights,
  textOf: (input: ProtagonistDecisionInput) => string = decisionModelText): (input: ProtagonistDecisionInput) => ProtagonistVerdict {
  return (input: ProtagonistDecisionInput): ProtagonistVerdict => {
    const { decision, scores } = scoreDecision(weights, textOf(input));
    console.info(`[world-local decision-model] decision=${decision}`
      + ` scores=${scores.map((score) => score.toFixed(2)).join(',')}`);
    return { decision: decision as ProtagonistVerdict['decision'], reason: '' };
  };
}

/** Load once per page; a failed fetch or malformed payload logs and returns
 * null so the arm keeps the program control instead of breaking startup. */
export async function loadDecisionModel(url: string,
  textOf: (input: ProtagonistDecisionInput) => string = decisionModelText): Promise<ProtagonistDecisionModel | null> {
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`decision_model_http_${response.status}`);
    return createDecisionModel(readWeights(await response.json()), textOf);
  } catch (error) {
    console.info(`[world-local decision-model] load failed ${error instanceof Error ? error.message : String(error)}`);
    return null;
  }
}
