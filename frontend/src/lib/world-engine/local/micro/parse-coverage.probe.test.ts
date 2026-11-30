import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { WorldState } from '../../types';
import { buildInitialState } from '../state';
import { buildScene } from '../semantics/actions';
import { buildActionStructure } from '../semantics/actions/structure';

const world = JSON.parse(readFileSync(resolve('public/worlds/dragon-raja-free-day.world.json'), 'utf8')) as {
  initial: Parameters<typeof buildInitialState>[0];
};
const state = buildInitialState(world.initial);
const scene = buildScene(state, state.protagonistId);
const corpus = resolve('../artifacts/goal/semantic-micro/real-inputs.v1.jsonl');

const NEGATION = /没有|没|不|未|别|无法|拒绝/u;
const CONDITION = /如果|若|要是|的话|在[^，。]{1,8}(?:前|后)|等[^，。]{1,6}(?:再|后)/u;
const CAUSE = /因为|由于|看到|发现|既然/u;
const REQUEST = /请|让|帮|替我|代我/u;
const INTENT_CHANGE = /本来|原打算|改为|于是|结果|只好|决定不|放弃|转而/u;

interface Row { id: string; text: string; frozen: boolean; sources: string[] }

/** W2 probe: field coverage of the current program parser over real inputs. */
describe('open parse schema coverage (W2 probe)', () => {
  it('reports which schema fields the program rules touch', () => {
    const rows = readFileSync(corpus, 'utf8').split('\n').filter(Boolean)
      .map((line) => JSON.parse(line) as Row);
    const fields = ['action', 'object', 'interactor', 'sequence', 'locationChange', 'negation', 'condition', 'cause', 'request', 'intentChange'];
    const hit: Record<string, number> = Object.fromEntries(fields.map((field) => [field, 0]));
    for (const row of rows) {
      const structure = buildActionStructure(row.text, scene, state as WorldState, 2);
      const destinations = structure.subActions.some((action) => action.destination);
      if (structure.category !== 'other') hit.action += 1;
      if (structure.itemIds.length) hit.object += 1;
      if (structure.targetIds.length) hit.interactor += 1;
      if (structure.subActions.length > 1) hit.sequence += 1;
      if (destinations) hit.locationChange += 1;
      if (NEGATION.test(row.text)) hit.negation += 1;
      if (CONDITION.test(row.text)) hit.condition += 1;
      if (CAUSE.test(row.text)) hit.cause += 1;
      if (REQUEST.test(row.text)) hit.request += 1;
      if (INTENT_CHANGE.test(row.text)) hit.intentChange += 1;
    }
    const total = rows.length;
    const report = Object.fromEntries(fields.map((field) => [field, `${Math.round((hit[field] / total) * 1000) / 10}%`]));
    console.log(`[w2] total=${total} frozen=${rows.filter((row) => row.frozen).length} ${JSON.stringify(report)}`);
    expect(total).toBeGreaterThan(100);
    expect(hit.action / total).toBeGreaterThan(0.5);
  });
});
