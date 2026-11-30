/** Dev probe (GAP_PROBE=1): replay real evidence snapshots through the
 * constrained projection and dump SceneFact renderings for the E2
 * representation-gap measurement. Never runs in the normal suite. */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, it } from 'vitest';
import { applyPoint, buildInitialState, stateDigest } from '../../state';
import { planBeats } from './beats';
import { projectConstrainedScene } from './projection';
import type { SceneFact } from './types';
import { instructNarrationInput } from '../../prompt';
import type { CommittedRead } from '../../../runtime/committed-narration';
import type { TimelinePoint, WorldState } from '../../../types';

const SESSIONS = ['session-abnormal-20261130.json', 'session-ops-20261130.json', 'session-plan-20261130.json',
  'session-push-20261130.json', 'session-talk-20261130.json', 'smoke-20261130-1.json'];
const ROOT = resolve(process.cwd(), '..');
const SRC = resolve(ROOT, '.local/real-runs/raw');
const OUT = resolve(ROOT, '.local/e2-gap');

function renderFact(f: SceneFact, clock: string): string {
  switch (f.kind) {
    case 'time': return `时间到了${clock}，过去${f.advance.duration.amount}${f.advance.duration.unit === 'minute' ? '分钟' : f.advance.duration.unit === 'second' ? '秒' : f.advance.duration.unit}`;
    case 'move': return `${f.name}从${f.from}走到${f.to}`;
    case 'task_achieved': return `${f.name}完成${f.goal}`;
    case 'subtask_added': return `${f.name}新任务${f.goal}`;
    case 'personality_changed': return `${f.name}个性${f.removed ? '去掉' : '多出'}${f.text ?? f.supersededTexts.join('、')}`;
    case 'sanity_changed': return `${f.name}理智${f.from}到${f.to}`;
    case 'appearance_changed': return `${f.name}外貌${f.text ?? f.supersededTexts.join('、')}`;
    case 'at': return `${f.name}在${f.location}`;
    case 'item_present': return `${f.container}有${f.name}${f.note ? `，${f.note}` : ''}`;
    case 'item_discovered': return `看清了${f.name}：${f.note}`;
    case 'result': return f.text;
    default: return '';
  }
}

interface TransportLike {
  initial: unknown; rootPointId: string; points: Record<string, TimelinePoint>;
  pointStates: Record<string, { version: number; stateDigest: string }>;
  narrations?: Record<string, unknown>;
}

async function readsFor(transport: TransportLike): Promise<{
  reads: Map<string, CommittedRead>; errors: string[];
}> {
  const errors: string[] = [];
  let state: WorldState = buildInitialState(transport.initial as never);
  const reads = new Map<string, CommittedRead>();
  const rootRead: CommittedRead = {
    state, pointId: transport.rootPointId, version: transport.pointStates[transport.rootPointId]?.version ?? 0,
    stateDigest: transport.pointStates[transport.rootPointId]?.stateDigest ?? '',
    previousPointId: null, entityDeltas: {}, timeAdvance: null,
  };
  reads.set(transport.rootPointId, rootRead);
  const points = Object.values(transport.points).sort((a, b) => a.sequence - b.sequence);
  for (const point of points) {
    const before = reads.get(point.previousPointId);
    if (!before) { errors.push(`missing_before ${point.id}`); continue; }
    state = applyPoint(state, point);
    const digest = await stateDigest(state);
    const recorded = transport.pointStates[point.id];
    if (recorded && digest !== recorded.stateDigest) errors.push(`digest_mismatch ${point.id}`);
    reads.set(point.id, {
      state, pointId: point.id, version: recorded?.version ?? before.version + 1,
      stateDigest: digest, previousPointId: point.previousPointId,
      entityDeltas: point.entityDeltas, timeAdvance: point.timeAdvance,
    });
  }
  return { reads, errors };
}

describe.skipIf(!process.env.GAP_PROBE)('E2 representation gap probe', () => {
  it('dumps SceneFacts from real evidence transports', async () => {
    mkdirSync(OUT, { recursive: true });
    const settledByTurn: Record<string, string> = JSON.parse(
      readFileSync(resolve(OUT, 'settled.json'), 'utf-8'));
    const out: unknown[] = [];
    for (const file of SESSIONS) {
      const evidence = JSON.parse(readFileSync(resolve(SRC, file), 'utf-8'));
      let previousPointIds = new Set<string>();
      for (const turn of evidence.turns ?? []) {
        const transport = turn.snapshotAfterTurn?.transport as TransportLike | undefined;
        if (!transport) continue;
        const { reads, errors } = await readsFor(transport);
        const turnPointIds = Object.keys(transport.points);
        const newIds = turnPointIds.filter((id) => !previousPointIds.has(id));
        previousPointIds = new Set(turnPointIds);
        for (const pointId of newIds) {
          const after = reads.get(pointId);
          if (!after) continue;
          const before = after.previousPointId ? reads.get(after.previousPointId) ?? null : null;
          const input = (transport as unknown as { narrationInputs?: Record<string, { playerInput?: string; resultsText?: string }> })
            .narrationInputs?.[pointId];
          // Exact per-turn settlement text parsed from the recorded brief;
          // the runtime would pass the same string as resultsText.
          const settled = settledByTurn[turn.id] ?? null;
          try {
            const projected = projectConstrainedScene(after, before, {
              inputText: input?.playerInput ?? turn.input ?? null,
              resultsText: input?.resultsText ?? settled ?? null,
            });
            const scene = projected.scene;
            const plan = planBeats(scene, { combineSceneMaterial: true, seed: 0, maxBeats: 6, minChars: 18, maxChars: 380 });
            // Rebuild the page's legacy brief from the same committed point;
            // comparing it with the recorded prompt validates the replay.
            const rawPoint = transport.points[pointId] as TimelinePoint;
            const briefBuilt = instructNarrationInput(
              before ? before.state : null,
              { timeAdvance: rawPoint.timeAdvance, entityDeltas: after.entityDeltas },
              after.state, after.state.protagonistId, turn.input ?? '', input?.resultsText ?? settled ?? '',
            );
            out.push({
              session: file, turn: turn.id, pointId, input: turn.input ?? null,
              resultsText: input?.resultsText ?? settled ?? null,
              errors,
              // Not the page's per-point prompt: the page passes actionText/
              // resultsText only for the point that settled them. Use these
              // only for offline brief experiments, never as evidence parity.
              rebuiltBrief: briefBuilt.brief,
              rebuiltPrompt: briefBuilt.prompt,
              place: { name: scene.place.name, note: scene.place.note },
              present: scene.present.map((person) => ({ name: person.name, note: person.note })),
              objects: scene.objects.map((object) => ({ name: object.name, note: object.note })),
              licensed: scene.licensed,
              facts: scene.facts.map((fact) => ({ id: fact.id, kind: fact.kind, mandatory: fact.mandatory,
                visibility: fact.visibility, text: renderFact(fact, after.state.time.dateTime.slice(11, 16)) })),
              beats: plan.beats.map((beat) => ({ id: beat.id, kind: beat.kind, factIds: beat.factIds,
                details: beat.details })),
              hiddenFactIds: plan.hiddenFactIds,
            });
          } catch (error) {
            out.push({ session: file, turn: turn.id, pointId, error: String(error) });
          }
        }
      }
    }
    writeFileSync(resolve(OUT, 'scene-facts.json'), JSON.stringify(out, null, 1));
    console.log('wrote', out.length, 'points to', resolve(OUT, 'scene-facts.json'));
  }, 120_000);
});
