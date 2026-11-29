import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { WorldState } from '../../types';
import { behaviorCandidates } from '../semantics/actions/candidates';
import { buildScene } from '../semantics/actions';
import { structuredActionCandidates } from './action-space';

const evidence = resolve('../results/product/evidence/smoke-micro-only-final-turns20-20261129.json');

interface TurnRow {
  id?: string;
  snapshotAfterTurn?: { transport?: { state?: WorldState } };
  product?: { semanticCalls?: Array<{ task?: string; key?: string; value?: { text?: string } | null }> };
}

/** W1 probe: how many distinct NPC action candidates exist across the frozen
 * 20-input run, and how many distinct actions were actually emitted? */
describe.skipIf(!existsSync(evidence))('NPC action candidate space (W1 probe)', () => {
  it('reports candidate and observed distinct actions per NPC', () => {
    const data = JSON.parse(readFileSync(evidence, 'utf8')) as { turns?: TurnRow[] };
    const candidates = new Map<string, Set<string>>();
    const structured = new Map<string, Set<string>>();
    const observed = new Map<string, Set<string>>();
    const recentByActor = new Map<string, string[]>();
    for (const turn of data.turns ?? []) {
      const state = turn.snapshotAfterTurn?.transport?.state;
      if (!state) continue;
      for (const actorId of Object.keys(state.characters)) {
        const scene = buildScene(state, actorId);
        for (const row of behaviorCandidates(scene, state)) {
          if (!candidates.has(actorId)) candidates.set(actorId, new Set());
          candidates.get(actorId)!.add(row.text);
        }
        const recent = (recentByActor.get(actorId) ?? []).slice(-3);
        for (const row of structuredActionCandidates(scene, state, recent)) {
          if (!structured.has(actorId)) structured.set(actorId, new Set());
          structured.get(actorId)!.add(row.text);
        }
      }
      for (const call of turn.product?.semanticCalls ?? []) {
        if (call.task !== 'action' || !call.key || !call.value?.text) continue;
        if (!observed.has(call.key)) observed.set(call.key, new Set());
        observed.get(call.key)!.add(call.value.text);
        const list = recentByActor.get(call.key) ?? [];
        list.push(call.value.text);
        recentByActor.set(call.key, list);
      }
    }
    const rows = [...candidates.keys()].sort().map((actorId) => ({
      actorId,
      candidates: candidates.get(actorId)!.size,
      structured: structured.get(actorId)?.size ?? 0,
      observed: observed.get(actorId)?.size ?? 0,
    }));
    console.log(`[w1] ${JSON.stringify(rows)}`);
    expect(rows.length).toBeGreaterThan(0);
  });
});
