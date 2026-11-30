/** S50: browser ranker for legal NPC template candidates.
 *
 * Weights come from artifacts/goal/npc-value/train_ranker.py (char 1-3 gram
 * TF-IDF + logistic regression, 15/21 held-out sets). The program still
 * enumerates legal candidates; the model chooses the order. The first template
 * order stays the control arm.
 */
import type { BehaviorRanker, BehaviorRankerInput } from '../semantics/actions/types';

export interface NpcRankerWeights {
  format: string;
  terms: string[];
  idf: number[];
  coef: number[];
  intercept: number;
  meta?: Record<string, unknown>;
}

export function npcRankerContext(input: BehaviorRankerInput): string {
  const people = input.visible.map((row) => row.name).join('、') || '无';
  const items = input.items.map((row) => row.name).join('、') || '无';
  const events = input.recentEvents.slice(-2).join('；') || '无';
  const goals = input.tasks.filter((task) => task.status === 'pending').map((task) => task.goal).join('；') || '无';
  return `世界：${input.worldId} 状态：房间=${input.roomName}；人物=${people}；物品=${items}；事件=${events}`
    + ` 角色=${input.actorName} 目标=${goals}`;
}

function readWeights(value: unknown): NpcRankerWeights {
  if (!value || typeof value !== 'object') throw new Error('npc_ranker_invalid');
  const record = value as Partial<NpcRankerWeights>;
  if (record.format !== 'npc-ranker-lr-v1') throw new Error('npc_ranker_format');
  if (!Array.isArray(record.terms) || !Array.isArray(record.idf) || !Array.isArray(record.coef)) {
    throw new Error('npc_ranker_shape');
  }
  if (record.terms.length !== record.idf.length || record.terms.length !== record.coef.length) {
    throw new Error('npc_ranker_shape');
  }
  return record as NpcRankerWeights;
}

export function scoreNpcText(weights: NpcRankerWeights, text: string): number {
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
  let score = weights.intercept;
  if (norm > 0) {
    for (const position of [...counts.keys()].sort((left, right) => left - right)) {
      score += (counts.get(position) ?? 0) * weights.idf[position] / norm * weights.coef[position];
    }
  }
  return score;
}

export function createNpcRanker(weights: NpcRankerWeights): (input: BehaviorRankerInput) => { order: string[] } {
  return (input: BehaviorRankerInput) => {
    const context = npcRankerContext(input);
    const scored = input.candidates.map((candidate, index) => ({
      id: candidate.id,
      index,
      score: scoreNpcText(weights, `${context} 候选：${candidate.text}`),
    }));
    scored.sort((left, right) => (right.score - left.score) || (left.index - right.index));
    console.info(`[world-local npc-ranker] ${input.actorId} order=${scored.map((row) => row.id).join(',')}`
      + ` scores=${scored.map((row) => row.score.toFixed(2)).join(',')}`);
    return { order: scored.map((row) => row.id) };
  };
}

export async function loadNpcRanker(url: string): Promise<BehaviorRanker | null> {
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`npc_ranker_http_${response.status}`);
    return createNpcRanker(readWeights(await response.json()));
  } catch (error) {
    console.info(`[world-local npc-ranker] load failed ${error instanceof Error ? error.message : String(error)}`);
    return null;
  }
}
