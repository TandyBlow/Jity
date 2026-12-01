/** D-149 S3 stage acceptance (scripted, real controller+transport): the same
 * settlement with text markers and a structured action destination must land
 * the same position with events off (text path) and on (event path), without
 * extra updates model calls. Writes measurements to .local for evidence. */
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ControllerDriver, initialMemory, type WorldModelPort } from '../controller';
import type { ModelTask } from '../schedule';
import type { InitialState, InitialTemplate, Json } from '../types';
import { SHORT_STATE } from '../runtime/b3-short-samples';
import { createUpdatesRunner } from './semantics/settlement/updates';
import { buildInitialState } from './state';
import { LocalWorldTransport } from './transport';

function template(): InitialTemplate {
  const initial = structuredClone(SHORT_STATE.initial) as InitialTemplate & { worldId?: string };
  delete initial.worldId;
  return initial;
}

function scriptedModel(log: string[], lengths: number[], marker: string): WorldModelPort {
  return {
    async generate(task: ModelTask, key: string, input: Json): Promise<Json> {
      log.push(`${task}:${key}`);
      if (task === 'pointPlan') {
        return [{ pointId: 'p1', kind: 'normal', timeAdvance: { boundary: 'elapsed', duration: { amount: 1, unit: 'minute' } }, actorIds: ['person_a', 'person_c'] }];
      }
      if (task === 'action') {
        const data = input as { actor: string; workingState: { protagonistId: string } };
        return data.actor === data.workingState.protagonistId
          ? { kind: 'act', text: '我走到门厅。', structured: {
            category: 'move', actorId: 'person_c', targetIds: [], itemIds: [], conditions: [], subActions: [],
            destination: { entityId: 'person_c', containerId: 'hall', slotId: null },
          } }
          : { kind: 'skip' };
      }
      if (task === 'targets') return { targets: [] };
      if (task === 'results') return { person_c: `周宁从走廊走进门厅。（达到目的）；去向=person_c:${marker}` };
      if (task === 'updates') {
        lengths.push(JSON.stringify(input).length);
        const changes = { person_c: { entityId: 'person_c', positionSet: { containerId: 'hall', slotId: null, relativeTo: null } } };
        const stage = (input as { stage?: string }).stage;
        return stage ? { stage, changes: stage === 'position' ? changes : {} } : [{ stage: 'position', changes }];
      }
      if (task === 'continuation') return { kind: 'handback', closedBy: 'model', cancelReason: null };
      if (task === 'narration') return '门厅里安静下来。';
      throw new Error(`unexpected task ${task}`);
    },
  };
}

async function runRound(events: boolean, marker = 'hall'): Promise<{ position: string; updates: number; inputLen: number; log: string[] }> {
  const initial = template();
  const order = Object.keys(initial.characters).sort();
  const transport = await LocalWorldTransport.create(initial, { roll: () => 13 });
  const log: string[] = [];
  const lengths: number[] = [];
  const memory = initialMemory('events_accept', 'holder_events');
  memory.initialTemplate = initial;
  memory.playerInput = { text: '我走到门厅。', order };
  memory.allocPlan = {
    allocationKey: 'events_command',
    slots: [
      { slotKey: 'advance', kind: 'advance' }, { slotKey: 'input', kind: 'input' },
      { slotKey: 'round', kind: 'round' }, { slotKey: 'point', kind: 'point' },
      ...order.map((actor) => ({ slotKey: `group:${actor}`, kind: 'group' as const })),
    ],
  };
  const driver = new ControllerDriver({ transport, model: scriptedModel(log, lengths, marker) }, memory, undefined, { events });
  const status = await driver.run();
  const snapshot = transport.snapshot();
  return {
    position: snapshot.state.characters.person_c.position.containerId,
    updates: log.filter((entry) => entry.startsWith('updates:')).length,
    inputLen: lengths.length ? Math.max(...lengths) : 0,
    log,
  };
}

describe('D-149 S3 acceptance (scripted)', () => {
  it('event path matches the text path and adds no updates calls', async () => {
    const off = await runRound(false);
    const on = await runRound(true);
    expect(off.position).toBe('hall');
    expect(on.position).toBe('hall');
    expect(off.updates).toBe(on.updates);
    mkdirSync(resolve('..', '.local'), { recursive: true });
    writeFileSync(resolve('..', '.local/events-acceptance.json'), JSON.stringify({ off, on }, null, 1));
    console.log(JSON.stringify({ offUpdates: off.updates, onUpdates: on.updates, offInputLen: off.inputLen, onInputLen: on.inputLen }));
  });

});

describe('D-149 S3 acceptance (updates runner, programScene)', () => {
  const stubEngine = {
    info: { backend: 'stub', modelId: null },
    load: async () => {},
    complete: async () => { throw new Error('model must not be called on the program scene path'); },
    dispose: async () => {},
  } as never;

  const workingState = () => {
    const initial = structuredClone(SHORT_STATE.initial) as InitialState;
    return JSON.parse(JSON.stringify(buildInitialState(initial)));
  };

  const event = (destinationContainer: string) => ({
    id: 'ev1', pointId: 'p', groupId: 'g', sequence: 0, memberId: 'person_c', actorId: 'person_c',
    action: { kind: 'move', text: '周宁走到门厅。', objectIds: [], targetIds: [],
      destination: { entityId: 'person_c', containerId: destinationContainer, slotId: null } },
    occurred: 'yes', goalOutcome: 'achieved',
  });

  it('text markers still drive positions when no events are present', async () => {
    const runner = createUpdatesRunner(stubEngine, { programScene: true });
    const outcome = await runner.run('accept_text', {
      groupId: 'g', mode: 'group', stage: 'position', workingState: workingState(),
      results: { person_c: '周宁走到门厅。（达到目的）；去向=person_c:hall' },
    });
    const call = (Array.isArray(outcome.value) ? outcome.value[0] : outcome.value) as
      { stage: string; changes: Record<string, { positionSet?: { containerId: string } }> } | null;
    expect(call?.changes.person_c.positionSet?.containerId).toBe('hall');
  });

  it('structured event destinations take precedence over a conflicting marker', async () => {
    const runner = createUpdatesRunner(stubEngine, { programScene: true });
    const outcome = await runner.run('accept_event', {
      groupId: 'g', mode: 'group', stage: 'position', workingState: workingState(),
      results: { person_c: '周宁走到门厅。（达到目的）；去向=person_c:corridor' },
      events: [event('hall')],
    });
    const call = (Array.isArray(outcome.value) ? outcome.value[0] : outcome.value) as
      { stage: string; changes: Record<string, { positionSet?: { containerId: string } }> } | null;
    expect(call?.changes.person_c.positionSet?.containerId).toBe('hall');
  });
});
