/** S52: browser judge for the program's subtask proposals.
 *
 * MiniRBT + 4-way head trained on the data Agent's T59 set (28 held-out rows:
 * 0.964 int8 accuracy, 0.976 three-seed float). The program still proposes;
 * the model decides valid vs restatement / wrong_owner / parent_conflict.
 * Null, low-confidence or failed judgments keep the program proposal and are
 * recorded, so the gate cannot silently delete work.
 */
import type { Id, WorldState } from '../../types';
import type { MicroSubtaskProposal, MicroSubtasksFn } from '../semantics/settlement/types';
import { locationName, roomOf } from '../prompt';
import { getMicroTokenizer } from './shared';
import { createMicroRuntime } from './runtime';

export interface SubtaskJudgeInput {
  parentGoal: string;
  stateText: string;
  event: string;
  subtask: string;
  owner: string;
}

export type SubtaskLabel = 'valid' | 'restatement' | 'wrong_owner' | 'parent_conflict';

export interface SubtaskJudgment {
  label: SubtaskLabel;
  confidence: number;
}

export interface SubtaskJudgeOptions {
  modelUrl?: string;
  vocabUrl?: string;
  threshold?: number;
}

export interface JudgedSubtasksOptions {
  threshold?: number;
  onStats?: (record: { proposed: number; kept: number; dropped: Array<{ goal: string; label: SubtaskLabel; confidence: number }> }) => void;
}

const LABELS: SubtaskLabel[] = ['valid', 'restatement', 'wrong_owner', 'parent_conflict'];

export function subtaskJudgeText(input: SubtaskJudgeInput): string {
  return `父任务：${input.parentGoal} 状态：${input.stateText} 事件：${input.event}`
    + ` 提议：${input.subtask} 执行者：${input.owner}`;
}

function softmax(values: number[]): number[] {
  const max = Math.max(...values);
  const exps = values.map((value) => Math.exp(value - max));
  const sum = exps.reduce((left, right) => left + right, 0);
  return exps.map((value) => value / sum);
}

function ownerStateText(state: WorldState, characterId: Id): string {
  const room = roomOf(state, characterId);
  const present = Object.entries(state.characters)
    .filter(([id]) => id !== characterId && roomOf(state, id) === room)
    .map(([id]) => state.initial.characters[id]?.name ?? id);
  return `房间=${locationName(state, room)}；在场=${present.join('、') || '无'}`;
}

function parentGoalOf(state: WorldState, characterId: Id, taskId: Id): string {
  return state.characters[characterId]?.tasks[taskId]?.goal ?? '';
}

export function createSubtaskJudge(options: SubtaskJudgeOptions = {}) {
  const runtime = createMicroRuntime({ threads: 1 });
  return async (input: SubtaskJudgeInput): Promise<SubtaskJudgment | null> => {
    try {
      const tok = await getMicroTokenizer(options.vocabUrl);
      const session = await runtime.load(options.modelUrl ?? '/micro/subtask-validity-int8.onnx');
      const ort = await import('onnxruntime-web/wasm');
      const ids = tok.encode(subtaskJudgeText(input), 160);
      const result = await session.run({
        input_ids: new ort.Tensor('int64', BigInt64Array.from(ids, (value) => BigInt(value)), [1, ids.length]),
        attention_mask: new ort.Tensor('int64', BigInt64Array.from(ids, () => 1n), [1, ids.length]),
      });
      const logits = Array.from((result.logits?.data ?? []) as Float32Array);
      if (logits.length !== LABELS.length) return null;
      const probs = softmax(logits);
      let best = 0;
      for (let index = 1; index < probs.length; index += 1) if (probs[index] > probs[best]) best = index;
      return { label: LABELS[best], confidence: probs[best] };
    } catch {
      return null;
    }
  };
}

export function createJudgedSubtasks(
  base: MicroSubtasksFn,
  judge: (input: SubtaskJudgeInput) => Promise<SubtaskJudgment | null> | SubtaskJudgment | null,
  options: JudgedSubtasksOptions = {},
): MicroSubtasksFn {
  const threshold = options.threshold ?? 0.5;
  return async (request) => {
    const proposal: MicroSubtaskProposal | null = await base(request);
    if (!proposal || !proposal.subtasks.length) return proposal;
    const kept: MicroSubtaskProposal['subtasks'] = [];
    const dropped: Array<{ goal: string; label: SubtaskLabel; confidence: number }> = [];
    for (const subtask of proposal.subtasks) {
      let judgment: SubtaskJudgment | null = null;
      const basis = request.facts.find((fact) => fact.id === subtask.basis);
      try {
        judgment = await judge({
          parentGoal: parentGoalOf(request.state, subtask.characterId, subtask.parentTaskId),
          stateText: ownerStateText(request.state, subtask.characterId),
          event: basis?.text ?? subtask.basis,
          subtask: subtask.goal,
          owner: request.state.initial.characters[subtask.characterId]?.name ?? subtask.characterId,
        });
      } catch {
        judgment = null;
      }
      if (judgment && judgment.confidence >= threshold && judgment.label !== 'valid') {
        dropped.push({ goal: subtask.goal, label: judgment.label, confidence: judgment.confidence });
      } else {
        kept.push(subtask);
      }
    }
    console.info(`[world-local subtask-judge] proposed=${proposal.subtasks.length} kept=${kept.length} dropped=${dropped.length}`
      + `${dropped.length ? ` ${dropped.map((row) => `${row.goal.slice(0, 40)}:${row.label}:${row.confidence.toFixed(2)}`).join(',')}` : ''}`);
    options.onStats?.({ proposed: proposal.subtasks.length, kept: kept.length, dropped });
    return { ...proposal, subtasks: kept };
  };
}
