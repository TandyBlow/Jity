/** S49: browser gate for whether a settled fact changes a character's sanity.
 *
 * MiniRBT encoder + update head trained on the data Agent's T56 set (170 rows,
 * character-held-out 0.75 accuracy vs 0.67 majority). Output 'no' keeps the
 * value; 'yes' leaves the number to the program policy arm, because the
 * magnitude head was not defensible (5-way macro-F1 ~0.52). Null on load or
 * inference failure so the settlement stage falls back and records it.
 */
import type { SanityModel, SanityModelInput } from '../semantics/settlement/types';
import { getMicroTokenizer } from './shared';
import { createMicroRuntime } from './runtime';

export interface SanityUpdateOptions {
  modelUrl?: string;
  vocabUrl?: string;
  threshold?: number;
  onStats?: (record: { decision: 'yes' | 'no'; pYes: number; ms: number }) => void;
}

export function sanityUpdateText(input: SanityModelInput): string {
  return `人格：${input.personality || '无'} 理智：${input.currentSanity}`
    + ` 关系： 事件：${input.facts.join('；')}`;
}

function softmax(values: number[]): number[] {
  const max = Math.max(...values);
  const exps = values.map((value) => Math.exp(value - max));
  const sum = exps.reduce((left, right) => left + right, 0);
  return exps.map((value) => value / sum);
}

export function createSanityUpdate(options: SanityUpdateOptions = {}): SanityModel {
  const runtime = createMicroRuntime({ threads: 1 });
  return async (input) => {
    const started = performance.now();
    try {
      const tok = await getMicroTokenizer(options.vocabUrl);
      const session = await runtime.load(options.modelUrl ?? '/micro/sanity-update-int8.onnx');
      const ort = await import('onnxruntime-web/wasm');
      const ids = tok.encode(sanityUpdateText(input), 128);
      const result = await session.run({
        input_ids: new ort.Tensor('int64', BigInt64Array.from(ids, (value) => BigInt(value)), [1, ids.length]),
        attention_mask: new ort.Tensor('int64', BigInt64Array.from(ids, () => 1n), [1, ids.length]),
      });
      const logits = Array.from((result.logits?.data ?? []) as Float32Array);
      if (logits.length !== 2) return null;
      const pYes = softmax(logits)[0];
      const decision = pYes >= (options.threshold ?? 0.5) ? 'yes' : 'no';
      options.onStats?.({ decision, pYes, ms: Math.round(performance.now() - started) });
      console.info(`[world-local sanity-update] decision=${decision} pYes=${pYes.toFixed(3)}`);
      return { update: decision, reason: `model:${decision}` };
    } catch {
      return null;
    }
  };
}
