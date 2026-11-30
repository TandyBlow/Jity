/** S55 item-position pair model: MiniRBT CLS over 事实/物品/容器 for every
 * (scanned item, container) pair. A move is emitted only above the threshold
 * and only when the container differs from the item's current one; the
 * settlement reader still validates ids and slots. Slot prediction is not in
 * this head (container only), so slotId stays null. */
import type { Id } from '../../types';
import type { ItemEffectInput, ItemEffectModel } from '../semantics/settlement/types';
import { getMicroTokenizer } from './shared';
import { createMicroRuntime } from './runtime';

const MAXLEN = 192;

export interface ItemPairOptions {
  vocabUrl?: string;
  modelUrl?: string;
  threshold?: number;
  onStats?: (record: { pairs: number; moved: number; ms: number; loadMs: number; source: 'micro' | 'abstain' }) => void;
}

function kindOf(kind: 'location' | 'item' | 'character'): string {
  return kind === 'location' ? '地点' : kind === 'character' ? '人物' : '物品';
}

function softmax2(logits: ArrayLike<number>): number {
  const a = Number(logits[0] ?? 0);
  const b = Number(logits[1] ?? 0);
  const max = Math.max(a, b);
  const ea = Math.exp(a - max);
  const eb = Math.exp(b - max);
  return eb / (ea + eb);
}

export function createItemPairModel(options: ItemPairOptions = {}): ItemEffectModel {
  const runtime = createMicroRuntime({ threads: 1 });
  return async (input: ItemEffectInput) => {
    const started = performance.now();
    const tok = await getMicroTokenizer(options.vocabUrl);
    const session = await runtime.load(options.modelUrl ?? '/micro/item-pair-int8.onnx');
    const ort = await import('onnxruntime-web/wasm');
    const threshold = options.threshold ?? 0.5;
    const positions: Array<{ entityId: Id; containerId: Id; slotId?: Id | null }> = [];
    let pairs = 0;
    for (const item of input.items) {
      const clause = input.facts.find((text) => text.includes(item.name) || text.includes(item.id))
        ?? input.facts.join('；');
      const fact = clause.slice(0, 400);
      let bestId: Id | null = null;
      let bestScore = 0;
      for (const container of input.containers) {
        const ids = tok.encode(`事实：${fact}\n物品：${item.name}\n容器：${container.name}（${kindOf(container.kind)}）`, MAXLEN);
        const data = BigInt64Array.from(ids, (value) => BigInt(value));
        const result = await session.run({
          input_ids: new ort.Tensor('int64', data, [1, ids.length]),
          attention_mask: new ort.Tensor('int64', BigInt64Array.from(ids, () => 1n), [1, ids.length]),
        });
        pairs += 1;
        const score = softmax2((result.logits?.data ?? []) as Float32Array);
        if (score > bestScore) {
          bestScore = score;
          bestId = container.id;
        }
      }
      if (bestId && bestScore >= threshold && bestId !== item.position?.containerId) {
        positions.push({ entityId: item.id, containerId: bestId, slotId: null });
      }
    }
    if (positions.length) console.info(`[world-local item-pair] moved=${JSON.stringify(positions).slice(0, 240)}`);
    options.onStats?.({
      pairs, moved: positions.length, ms: Math.round(performance.now() - started),
      loadMs: Math.round(runtime.stats().loadMs), source: 'micro',
    });
    return { positions };
  };
}
