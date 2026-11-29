/** Action-family semantics: one handler per controller model task.
 *
 *   action(key, input)   — should this character act on its own, and what?
 *   targets(key, input)  — which present characters does a confirmed action
 *                          directly touch?
 *   reaction(key, input) — what does one admitted target do in response?
 *
 * The scheduler, group freezing, dice admission, "already acted" bookkeeping
 * and commit stay with the controller. These handlers only turn the declared
 * call input into one codec-valid candidate plus evidence.
 *
 * Wiring (the main agent's game-model adapter, for reference):
 *
 *   const handlers = createActionHandlers({ engine, options: { recentEvents: () => resultsLog } });
 *   const model: WorldModelPort = {
 *     generate: async (task, key, input) => {
 *       if (task === 'action') return (await handlers.action(key, input)).value;
 *       if (task === 'targets') return (await handlers.targets(key, input)).value;
 *       if (task === 'reaction') return (await handlers.reaction(key, input)).value;
 *       return existingLocalGameModel.generate(task, key, input);   // results/updates/...
 *     },
 *   };
 *
 * or simply `createActionModelPort(engine, options)` and delegate the rest.
 */
import type { Json, WorldState } from '../../../types';
import type { InferenceEngine } from '../../../runtime/engine';
import { decodeTaskOutput } from '../../../runtime/structured-output';
import { taskOutputSchema } from '../../../runtime/output-schema';
import type { ModelTask } from '../../../schedule';
import { roomOf } from '../../prompt';
import { actionPrompt, reactionPrompt, targetsPrompt } from './prompts';
import { buildScene, characterView, type ActionScene, type SceneCharacter } from './scene';
import { buildActionStructure, type ActionStructure } from './structure';
import { behaviorCandidates } from './candidates';
import { judgeContext } from '../../micro/judges';
import { resolveRuleTargets } from '../../micro/targets';
import { structuredActionCandidates } from '../../micro/action-space';
import { rankStructuredActions } from '../../micro/action-policy';
import { decideProtagonistAction, buildProtagonistDecisionInput, readProtagonistVerdict } from '../../micro/protagonist';
import type { ProtagonistVerdict } from '../../micro/protagonist';
import { readActionStructure } from '../../micro/action-parse';
import { checkActionText, checkReactionText, checkTargets, type CheckOptions } from './checks';
import { longestSharedSpan } from './text';
import { readActionCall, readReactionCall, readTargetsCall } from './inputs';
import type {
  ActionCallEvidence, ActionHandlerOptions, ActionHandlers, ActionIssue, ActionTask, HandlerResult,
} from './types';

export type {
  ActionCallEvidence, ActionCallInput, ActionHandlerOptions, ActionHandlers, ActionIssue, ActionIssueCode,
  ActionTask, HandlerResult, MicroTargetsFn, MicroTargetsRequest, MicroTargetsResult, ReactionCallInput,
  TargetsCallInput,
} from './types';
export type { ActionScene, NameEntry, SceneCharacter, SceneItem, SceneTask } from './scene';
export { buildScene, findMentions, nameTable, positionLabel, roomChain, sceneMentions } from './scene';
export { actionPrompt, reactionPrompt, targetsPrompt } from './prompts';

const DEFAULT_TOKENS: Record<ActionTask, number> = { action: 96, targets: 96, reaction: 128 };

/** S48: the autonomy decision comes from the model port when it answers
 * validly; the regex arm is the recorded control and the fallback. */
async function decideProtagonist(input: {
  text: string; scene: ActionScene; state: WorldState; options: ActionHandlerOptions;
}): Promise<ProtagonistVerdict & { source: 'model' | 'program' }> {
  const { text, scene, state, options } = input;
  if (options.protagonistDecisionModel) {
    try {
      const answer = await options.protagonistDecisionModel(
        buildProtagonistDecisionInput({ text, scene, conditions: options.protagonistConditions }));
      const verdict = readProtagonistVerdict(answer);
      if (verdict) return { ...verdict, source: 'model' };
    } catch {
      // fall through to the program control
    }
    console.info('[world-local protagonist] source=program fallback model');
  }
  return {
    ...decideProtagonistAction({ text, scene, state, conditions: options.protagonistConditions }),
    source: 'program',
  };
}

const TARGETS_SCHEMA = {
  type: 'object', additionalProperties: false, required: ['targets'],
  properties: {
    targets: {
      type: 'array',
      items: { type: 'object', additionalProperties: false, required: ['targetId'], properties: { targetId: { type: 'string', minLength: 1 } } },
    },
  },
};

interface TargetsValue { targets: { targetId: string }[] }

interface Generated<T> {
  accepted: { value: T; raw: string; issues: ActionIssue[] } | null;
  calls: ActionCallEvidence[];
  lastRaw: string;
  lastIssues: ActionIssue[];
  /** The accepted value came from a program/micro fallback, not the model. */
  fallback?: boolean;
}

interface GenerateArgs<T> {
  task: ActionTask;
  key: string;
  prompt: string;
  /** Prompt for the retry after a rejection. A goal-copy rejection rebuilds it
   * without the task block so the copied sentence is not on the page again. */
  repairPrompt?: (issues: ActionIssue[]) => string | null;
  /** Accept a deterministic fallback instead of spending two repair calls on
   * an answer the model already failed (task-goal copies in real runs). */
  fallback?: (issues: ActionIssue[]) => T | null;
  maxTokens: number;
  schema?: unknown;
  decode: (raw: string) => T;
  check: (value: T) => { value: T; issues: ActionIssue[]; repairs: string[] };
}

export interface ActionHandlerDeps {
  engine: InferenceEngine;
  options?: ActionHandlerOptions;
}

function asJson(value: unknown): Json {
  return value as Json;
}

function describeFailure(issues: ActionIssue[]): string {
  const errors = issues.filter((item) => item.severity === 'error').map((item) => item.message);
  return errors.length ? errors.join('；') : '输出不符合任务要求';
}

export function createActionHandlers(deps: ActionHandlerDeps): ActionHandlers {
  const { engine } = deps;
  const options = deps.options ?? {};
  const now = options.now ?? (() => (typeof performance !== 'undefined' ? performance.now() : Date.now()));
  const attempts = Math.max(1, options.attempts ?? 2);
  const checkOptions: CheckOptions = {
    maxActionChars: options.maxActionChars ?? 80,
    maxReactionChars: options.maxReactionChars ?? 120,
    maxTargets: options.maxTargets ?? 2,
  };
  const schemaEnabled = (options.jsonSchema ?? 'on') !== 'off';
  const tokens = (task: ActionTask): number => options.maxTokens?.[task] ?? DEFAULT_TOKENS[task];

  async function generate<T>(args: GenerateArgs<T>): Promise<Generated<T>> {
    const calls: ActionCallEvidence[] = [];
    // Rejected attempts stay in the evidence: a repair that worked is still a
    // first-attempt failure the reviewer must be able to see.
    const history: ActionIssue[] = [];
    let prompt = args.prompt;
    let lastRaw = '';
    let lastIssues: ActionIssue[] = [];
    for (let attempt = 1; attempt <= attempts; attempt += 1) {
      const started = now();
      let raw = '';
      let decoded = false;
      let error: string | undefined;
      try {
        raw = await engine.complete(prompt, {
          maxTokens: args.maxTokens,
          temperature: attempt === 1 ? options.temperature ?? 0 : options.repairTemperature ?? 0.2,
          seed: options.seed,
          timeoutMs: options.timeoutMs ?? 60_000,
          ...(schemaEnabled && args.schema !== undefined ? { jsonSchema: args.schema } : {}),
        });
        const value = args.decode(raw);
        decoded = true;
        const checked = args.check(value);
        const record: ActionCallEvidence = {
          task: args.task, key: args.key, attempt, promptChars: prompt.length, raw,
          elapsedMs: Math.round(now() - started), decoded,
          ...(options.capturePrompts ? { prompt } : {}),
        };
        calls.push(record);
        options.onCall?.(record);
        lastRaw = raw;
        lastIssues = checked.issues;
        if (!checked.issues.some((item) => item.severity === 'error')) {
          return { accepted: { value: checked.value, raw, issues: [...history, ...checked.issues] }, calls, lastRaw, lastIssues };
        }
        const replacement = args.fallback?.(checked.issues);
        if (replacement) {
          return {
            accepted: { value: replacement, raw: '', issues: [...history, ...checked.issues] },
            calls, lastRaw, lastIssues, fallback: true,
          };
        }
        history.push(...checked.issues, {
          code: 'repair_requested', severity: 'warn',
          message: `第 ${attempt} 次输出被拒：${describeFailure(checked.issues)}`,
        });
        if (attempt < attempts) {
          const base = args.repairPrompt?.(checked.issues) ?? args.prompt;
          prompt = `${base}

【上一次输出不能采用】${checked.repairs.join('；')}。请重新判断，只输出规定格式。`;
        }
      } catch (caught) {
        const incomplete = caught as { completion?: { raw?: string } };
        raw = incomplete.completion?.raw ?? raw;
        error = caught instanceof Error ? caught.message : String(caught);
        const record: ActionCallEvidence = {
          task: args.task, key: args.key, attempt, promptChars: prompt.length, raw,
          elapsedMs: Math.round(now() - started), decoded, error,
          ...(options.capturePrompts ? { prompt } : {}),
        };
        calls.push(record);
        options.onCall?.(record);
        lastRaw = raw;
        lastIssues = [{ code: 'decode_failure', severity: 'error', message: `第 ${attempt} 次输出无法解析：${error}` }];
        history.push(...lastIssues);
        if (attempt < attempts) {
          prompt = `${args.prompt}\n\n【上一次输出无法解析】${error}。请只输出规定格式，不要解释。`;
        }
      }
    }
    return { accepted: null, calls, lastRaw, lastIssues: [...history, ...lastIssues] };
  }

  function evidence(task: ActionTask, key: string, value: Json, source: HandlerResult['source'],
    started: number, issues: ActionIssue[], calls: ActionCallEvidence[], raw: string): HandlerResult {
    return {
      task, key, value, source, fallback: source === 'fallback',
      elapsedMs: Math.round(now() - started), attempts: calls.length, raw, issues, calls,
    };
  }

  async function action(key: string, rawInput: Json): Promise<HandlerResult> {
    const started = now();
    const call = readActionCall(key, rawInput);
    const issues: ActionIssue[] = [];
    if (!call.state.characters[call.actor]) throw new Error(`actor_unknown:${call.actor}`);
    // Off-screen means outside the player's scene, not outside the world: the
    // actor is judged from its own room, but it must not see or answer the
    // protagonist's move. 'judge' is the product default: the small model
    // decides whether this actor acts, from its own tasks and its own room.
    // 'skip' is the explicit comparison arm that keeps every off-screen actor
    // out of the model budget (zero-call program skip); it is not the default.
    const offscreen = call.actor !== call.state.protagonistId
      && roomOf(call.state, call.actor) !== roomOf(call.state, call.state.protagonistId);
    const judgeOffscreen = offscreen && (options.offscreenPolicy ?? 'judge') === 'judge';
    // A same-room NPC may see that the protagonist acted, but not the
    // player's sentence: when a program/narration line repeats the command,
    // the small model copied that line as its own action (16:46 run: nono
    // repeated the player's walk/read on all three attempts). Events that
    // share an 8-char span with the command are dropped for NPCs; the
    // protagonist's own deferred action still receives every event.
    const isNpc = call.actor !== call.state.protagonistId;
    const events = judgeOffscreen
      ? []
      : (options.recentEvents?.() ?? []).filter((event) => !isNpc || !call.inputText || longestSharedSpan(event, call.inputText).length < 8);
    // Delegations are addressed to a specific actor; deliver them even when the
    // actor is off-screen for the player's scene.
    const targeted = options.eventsFor?.(call.actor) ?? [];
    const scene = buildScene(call.state, call.actor, {
      playerInput: judgeOffscreen ? null : call.inputText,
      intentStatus: call.intentStatus,
      events: [...events, ...targeted],
      aliases: options.aliases,
    });

    // S43: the open parser is a model port; the program structure is the
    // control arm. A model answer is validated against world ids before use.
    const structureFor = async (text: string): Promise<ActionStructure> => {
      const parser = options.actionParser;
      if (parser) {
        try {
          const parsed = await parser({ text, state: call.state, actorId: scene.actorId });
          const checked = parsed ? readActionStructure(parsed, call.state, scene.actorId) : null;
          if (checked) {
            console.info(`[world-local parse] source=model subActions=${checked.subActions.length}`);
            return checked;
          }
          console.info('[world-local parse] source=model invalid');
        } catch {
          console.info('[world-local parse] source=model error');
        }
        console.info('[world-local parse] source=program fallback');
      }
      return buildActionStructure(text, scene, call.state, checkOptions.maxTargets);
    };

    // The player's own pending command is the frozen action: no model may
    // rewrite it, and no name/interaction keyword decides whether it counts.
    if (scene.isProtagonist && call.intentStatus === 'pending') {
      if (!call.inputText) {
        issues.push({ code: 'protagonist_no_input', severity: 'info', message: '主角没有待处理输入，本回合不行动' });
        return evidence('action', key, { kind: 'skip' }, 'program', started, issues, [], '');
      }
      if (options.protagonistAutonomy) {
        const override = options.protagonistPersonalityOverride || options.protagonistSanityOverride !== undefined;
        const decisionScene = override
          ? {
            ...scene,
            actor: {
              ...scene.actor,
              personality: options.protagonistPersonalityOverride ? [options.protagonistPersonalityOverride] : scene.actor.personality,
              sanity: options.protagonistSanityOverride ?? scene.actor.sanity,
            },
          }
          : scene;
        const verdict = await decideProtagonist({ text: call.inputText, scene: decisionScene, state: call.state, options });
        options.onProtagonistDecision?.(verdict);
        console.info(`[world-local protagonist] source=${verdict.source} decision=${verdict.decision} reason=${verdict.reason}`
          + `${verdict.preservesIntent === undefined ? '' : ` preservesIntent=${verdict.preservesIntent}`}`);
        issues.push({
          code: 'protagonist_autonomy', severity: 'info',
          message: `主角自主决定：${verdict.decision}${verdict.reason ? `（${verdict.reason}）` : ''}`
            + `${verdict.preservesIntent === false ? '；意图被转向' : ''}`,
        });
        if (verdict.decision === 'adjust' && verdict.text) {
          return evidence('action', key, {
            kind: 'act', text: verdict.text,
            ...(options.structuredActions
              ? { structured: asJson(await structureFor(verdict.text)) }
              : {}),
          }, 'program', started, issues, [], '');
        }
        if (verdict.decision !== 'accept') {
          return evidence('action', key, { kind: 'skip' }, 'program', started, issues, [], '');
        }
      }
      issues.push({ code: 'protagonist_command', severity: 'info', message: '主角的待处理命令原样作为冻结行动' });
      return evidence('action', key, {
        kind: 'act', text: call.inputText,
        ...(options.structuredActions
          ? { structured: asJson(await structureFor(call.inputText)) }
          : {}),
      }, 'program', started, issues, [], '');
    }

    // Scene scope: a character in another room is not visible to the player's
    // scene. The default 'judge' sends it to the model with its own room as the
    // only place: no protagonist input, no protagonist room name/details, no
    // events from elsewhere and no other-room list. 'skip' is the explicit
    // zero-call comparison arm.
    if (offscreen && !judgeOffscreen) {
      issues.push({
        code: 'actor_out_of_scene', severity: 'info',
        message: `${scene.actorName}在${scene.roomName}，不在主角所在的${scene.protagonistRoomName}，本场景不判断`,
        entityId: scene.actorId,
      });
      return evidence('action', key, { kind: 'skip' }, 'program', started, issues, [], '');
    }

    // The protagonist is the player's character: no model call may write their
    // action, not even a "continuation". A consumed input means an earlier
    // opportunity (or an automatic round) already handled it, so the correct
    // answer is skip, never a generated second action. Replaying the frozen
    // text here would also re-execute the player's command.
    if (scene.isProtagonist) {
      issues.push({
        code: 'protagonist_command_consumed', severity: 'info',
        message: call.inputText
          ? '主角这条输入已经被处理过；本机会不再重复执行，也不由模型代写后续动作'
          : '主角没有新的输入；本机会不行动',
      });
      return evidence('action', key, { kind: 'skip' }, 'program', started, issues, [], '');
    }

    // W1 experiment arm: enumerate structured NPC candidates over the scene
    // and pick the best legal one by task relevance + recent-action novelty.
    if (options.actionSpace) {
      const history = options.actionHistory;
      const recentRows = history?.get(scene.actorId) ?? [];
      const rows = structuredActionCandidates(scene, call.state, recentRows.map((row) => row.text));
      const nameOf = (id: string): string => call.state.initial.characters[id]?.name
        ?? call.state.initial.items[id]?.name ?? call.state.initial.locations[id]?.name ?? id;
      let ranked = rankStructuredActions(rows, recentRows, nameOf, scene.actor.personality, scene.recentEvents);
      // S47: when a model proposer is present its ordered proposals replace the
      // template candidates; templates remain the recorded control fallback.
      if (options.behaviorGenerator) {
        const generated = await options.behaviorGenerator({
          actorId: scene.actorId, actorName: scene.actorName,
          personality: scene.actor.personality, sanity: scene.actor.sanity,
          tasks: scene.actor.tasks.map((task) => ({ id: task.id, goal: task.goal, status: task.status })),
          visible: scene.visible.map((row) => ({ id: row.id, name: row.name })),
          items: scene.items.map((row) => ({ id: row.id, name: row.name })),
          held: scene.actor.held.map((row) => ({ id: row.id, name: row.name })),
          recentEvents: [...scene.recentEvents], history: recentRows.map((row) => row.text),
        });
        const valid = (generated ?? []).slice(0, 6).filter((proposal) => {
          if (!proposal.text.trim()) return false;
          if (proposal.targetId && !scene.visible.some((row) => row.id === proposal.targetId)
            && !scene.absent.some((row) => row.id === proposal.targetId)) return false;
          if (proposal.objectId && !call.state.items[proposal.objectId]
            && !scene.actor.held.some((row) => row.id === proposal.objectId)
            && !scene.items.some((row) => row.id === proposal.objectId)) return false;
          if (proposal.locationId && !call.state.locations[proposal.locationId]) return false;
          return true;
        });
        if (valid.length) {
          ranked = valid.map((proposal, index) => {
            const task = proposal.taskId ? scene.actor.tasks.find((row) => row.id === proposal.taskId) : undefined;
            const row: import('../../micro/action-space').StructuredAction = {
              id: `gen${index + 1}`, text: proposal.text.trim(), verb: proposal.verb ?? '行动',
              category: proposal.category ?? 'other', taskId: task?.id ?? null, taskGoal: task?.goal ?? null,
              ...(proposal.targetId ? { targetId: proposal.targetId } : {}),
              ...(proposal.objectId ? { objectId: proposal.objectId } : {}),
              ...(proposal.locationId ? { locationId: proposal.locationId } : {}),
              ...(proposal.planStage ? { planStage: proposal.planStage } : {}),
            };
            return { row, score: 100 - index, reasons: ['model'] };
          });
          console.info(`[world-local behavior-model] ${scene.actorId} n=${valid.length}`);
        } else {
          console.info('[world-local behavior-model] fallback to templates');
        }
      }
      // S56: without a model proposer, the S50 candidate ranker orders the
      // program's legal structured candidates — including delegated ones.
      if (!options.behaviorGenerator && options.behaviorRanker && ranked.length > 1) {
        try {
          const answer = await options.behaviorRanker({
            actorId: scene.actorId, actorName: scene.actorName,
            personality: scene.actor.personality, sanity: scene.actor.sanity,
            tasks: scene.actor.tasks.map((task) => ({ id: task.id, goal: task.goal, status: task.status })),
            visible: scene.visible.map((row) => ({ id: row.id, name: row.name })),
            items: scene.items.map((row) => ({ id: row.id, name: row.name })),
            held: scene.actor.held.map((row) => ({ id: row.id, name: row.name })),
            recentEvents: [...scene.recentEvents],
            worldId: call.state.worldId, roomName: scene.roomName,
            candidates: ranked.map(({ row }) => ({
              id: row.id, text: row.text, category: row.category, taskGoal: row.taskGoal,
            })),
          });
          const order = answer?.order ?? [];
          if (order.length) {
            const rank = new Map(order.map((id, index) => [id, index]));
            ranked = [...ranked].sort((left, right) =>
              (rank.get(left.row.id) ?? Number.MAX_SAFE_INTEGER) - (rank.get(right.row.id) ?? Number.MAX_SAFE_INTEGER));
            console.info(`[world-local space-ranker] ${scene.actorId} n=${ranked.length} top=${ranked[0]?.row.id ?? '-'} model=${order[0] ?? '-'}`);
          }
        } catch {
          console.info('[world-local space-ranker] error fallback');
        }
      }
      // S30b follow-up: keep the unselected candidates and their scores so the
      // action-value data is not limited to the chosen action. Compact format:
      // verb/task/stage/location/object/target/delegated/score per row.
      if (ranked.length) {
        const summary = ranked.slice(0, 5).map(({ row, score }) => [
          row.verb, row.taskId ?? '-', row.planStage ?? '-', row.locationId ?? '-',
          row.objectId ?? '-', row.targetId ?? '-', row.delegated ? 'D' : '-', Math.round(score * 100) / 100,
        ].join('/')).join('|');
        console.info(`[world-local space-candidates] ${scene.actorId} n=${Math.min(5, ranked.length)} ${summary}`);
      }
      // S30b exploration arm: with probability epsilon pick a non-top legal
      // candidate so unselected actions get real settlement outcomes.
      const epsilon = options.exploreEpsilon ?? 0;
      let ordered = ranked;
      let exploredEntry: (typeof ranked)[number] | null = null;
      if (epsilon > 0 && ranked.length > 1) {
        const roll = (options.exploreRandom ?? Math.random)();
        if (roll < epsilon) {
          const pick = 1 + Math.floor((options.exploreRandom ?? Math.random)() * (ranked.length - 1));
          exploredEntry = ranked[Math.min(pick, ranked.length - 1)];
          ordered = [exploredEntry, ...ranked.filter((entry) => entry !== exploredEntry)];
          console.info(`[world-local space-explore] ${scene.actorId} epsilon=${epsilon} pick=${pick} verb=${exploredEntry.row.verb}`);
        }
      }
      for (const entry of ordered) {
        const checked = checkActionText(entry.row.text, scene, call.state, checkOptions);
        if (checked.issues.some((issue) => issue.severity === 'error')) continue;
        history?.push(scene.actorId, entry.row);
        options.onActionChosen?.({
          actorId: scene.actorId, text: checked.value, verb: entry.row.verb,
          ...(entry.row.targetId ? { targetId: entry.row.targetId } : {}),
          ...(entry.row.locationId ? { locationId: entry.row.locationId } : {}),
          ...(entry.row.delegated ? { delegated: true } : {}),
        });
        console.info(`[world-local space] ${scene.actorId} task=${entry.row.taskId ?? '-'}`
          + ` verb=${entry.row.verb}${entry.row.objectId ? ` object=${entry.row.objectId}` : ''}`
          + `${entry.row.targetId ? ` target=${entry.row.targetId}` : ''}`
          + `${entry.row.locationId ? ` location=${entry.row.locationId}` : ''}`
          + ` explored=${entry === exploredEntry ? '1' : '0'}`
          + ` reasons=${entry.reasons.join('+') || 'base'}`);
        issues.push({
          code: 'space_action', severity: 'info',
          message: `${scene.actorName}由结构化候选打分器选中（${entry.reasons.join('+') || 'base'}）；`
            + `task=${entry.row.taskId ?? '-'}；verb=${entry.row.verb}`
            + `${entry.row.objectId ? `；object=${entry.row.objectId}` : ''}`
            + `${entry.row.targetId ? `；target=${entry.row.targetId}` : ''}`
            + `${entry.row.locationId ? `；location=${entry.row.locationId}` : ''}`,
        });
        return evidence('action', key, {
          kind: 'act', text: checked.value,
          ...(options.structuredActions
            ? { structured: asJson(await structureFor(checked.value)) }
            : {}),
        }, 'program', started, issues, [], '');
      }
    }

    // Reuse the judge's ranked candidates as the task-goal fallback: the first
    // legal template is not necessarily the best one.
    let judgedFallback: { kind: 'act'; text: string; structured?: ActionStructure } | null = null;
    if (options.judge) {
      try {
        const recent = options.recentEvents?.() ?? [];
        const total = (score: { task: number; personality: number; scene: number }) => score.task + score.personality + score.scene;
        const candidates = behaviorCandidates(scene, call.state)
          .filter((row) => !checkActionText(row.text, scene, call.state, checkOptions).issues.some((issue) => issue.severity === 'error'))
          .filter((row) => !recent.some((event) => event.includes(row.text.slice(1, 6))));
        if (candidates.length) {
          const scores = await options.judge(candidates.map((row) => ({
            context: judgeContext({
              item: row.itemIds.every((id) => scene.items.some((item) => item.id === id) || scene.actor.held.some((held) => held.id === id)),
              target: row.targetIds.every((id) => scene.visible.some((character) => character.id === id)),
              blocked: false,
              repeated: false,
              task: row.taskGoal,
              personality: scene.actor.personality.join('，'),
              actor: scene.actorName,
              room: scene.roomName,
            }),
            text: row.text,
          })));
          if (scores && scores.length === candidates.length) {
            const ranked = candidates.map((row, index) => ({ row, score: scores[index] }))
              .sort((left, right) => total(right.score) - total(left.score));
            const fallback = ranked
              .map(({ row }) => ({ row, checked: checkActionText(row.text, scene, call.state, checkOptions) }))
              .find(({ checked }) => !checked.issues.some((issue) => issue.severity === 'error'));
            if (fallback) {
              judgedFallback = {
                kind: 'act', text: fallback.checked.value,
                ...(options.structuredActions
                  ? { structured: await structureFor(fallback.checked.value) }
                  : {}),
              };
            }
            const best = ranked[0];
            const second = ranked[1];
            if (best.score.task >= 0.5 && best.score.scene >= 0.5
              && (!second || total(best.score) - total(second.score) >= 0.2)) {
              const checked = checkActionText(best.row.text, scene, call.state, checkOptions);
              issues.push({ code: 'template_action', severity: 'info', message: `${scene.actorName}由三个评分头选中候选行动` });
              return evidence('action', key, {
                kind: 'act', text: checked.value,
                ...(options.structuredActions
                  ? { structured: asJson(await structureFor(checked.value)) }
                  : {}),
              }, 'micro', started, issues, [], '');
            }
          }
        }
      } catch {
        // A judge failure falls through to the next arm.
      }
    }
    // S50: a model orders the legal template candidates; the template order is
    // the control fallback when the port abstains or fails.
    if (options.behaviorRanker) {
      try {
        const rows = behaviorCandidates(scene, call.state)
          .filter((row) => !checkActionText(row.text, scene, call.state, checkOptions).issues
            .some((issue) => issue.severity === 'error'));
        if (rows.length) {
          const answer = await options.behaviorRanker({
            actorId: scene.actorId, actorName: scene.actorName,
            personality: scene.actor.personality, sanity: scene.actor.sanity,
            tasks: scene.actor.tasks.map((task) => ({ id: task.id, goal: task.goal, status: task.status })),
            visible: scene.visible.map((row) => ({ id: row.id, name: row.name })),
            items: scene.items.map((row) => ({ id: row.id, name: row.name })),
            held: scene.actor.held.map((row) => ({ id: row.id, name: row.name })),
            recentEvents: [...scene.recentEvents],
            worldId: call.state.worldId, roomName: scene.roomName,
            candidates: rows.map((row) => ({ id: row.id, text: row.text, category: row.category, taskGoal: row.taskGoal })),
          });
          const order = answer?.order ?? [];
          if (order.length) {
            const rank = new Map(order.map((id, index) => [id, index]));
            const sorted = [...rows].sort((left, right) =>
              (rank.get(left.id) ?? Number.MAX_SAFE_INTEGER) - (rank.get(right.id) ?? Number.MAX_SAFE_INTEGER));
            const chosen = checkActionText(sorted[0].text, scene, call.state, checkOptions);
            console.info(`[world-local behavior-ranker] ${scene.actorId} top=${sorted[0].id} model=${order[0] ?? '-'}`);
            issues.push({ code: 'template_action', severity: 'info', message: `${scene.actorName}由候选排序模型选中行动` });
            return evidence('action', key, {
              kind: 'act', text: chosen.value,
              ...(options.structuredActions
                ? { structured: asJson(await structureFor(chosen.value)) }
                : {}),
            }, 'micro', started, issues, [], '');
          }
          console.info('[world-local behavior-ranker] abstain');
        }
      } catch {
        console.info('[world-local behavior-ranker] error fallback');
      }
    }
    if (options.behavior) {
      try {
        const pending = scene.actor.tasks.filter((task) => task.status === 'pending');
        const category = await options.behavior({
          input: `角色：${scene.actorName}；位置：${scene.roomName}；个性：${scene.actor.personality.join('，').slice(0, 40)}；待办：${pending.map((task) => `${task.id}=${task.goal}`).join('；').slice(0, 120)}`,
        });
        const candidate = category ? behaviorCandidates(scene, call.state).find((row) => row.category === category) : null;
        const text = candidate?.text ?? null;
        if (text) {
          const checked = checkActionText(text, scene, call.state, checkOptions);
          if (!checked.issues.some((issue) => issue.severity === 'error')) {
            issues.push({ code: 'template_action', severity: 'info', message: `${scene.actorName}按${category}模板行动` });
            return evidence('action', key, {
              kind: 'act', text: checked.value,
              ...(options.structuredActions
                ? { structured: asJson(await structureFor(checked.value)) }
                : {}),
            }, 'micro', started, issues, [], '');
          }
          issues.push({ code: 'template_failed', severity: 'info', message: `模板行动被拒：${checked.issues.map((issue) => issue.code).join(',')}` });
        }
      } catch {
        // A failed behavior head is evidence, not a reason to fail the turn.
      }
    }
    // A task-goal copy is the model's most common action failure. The scene
    // already has checked template candidates; use one instead of paying two
    // repair calls for a sentence the model cannot make concrete.
    const templateFallback = options.templateFallback === false ? null : (judgedFallback ?? (() => {
      for (const row of behaviorCandidates(scene, call.state)) {
        const checked = checkActionText(row.text, scene, call.state, checkOptions);
        if (checked.issues.some((item) => item.severity === 'error')) continue;
        return {
          kind: 'act' as const, text: checked.value,
          ...(options.structuredActions
            ? { structured: buildActionStructure(checked.value, scene, call.state, checkOptions.maxTargets) }
            : {}),
        };
      }
      return null;
    })());
    if (options.templateOnly) {
      if (templateFallback) {
        issues.push({ code: 'template_action', severity: 'info', message: `${scene.actorName}由已校验模板行动（template-only 臂）` });
        return evidence('action', key, asJson(templateFallback), 'micro', started, issues, [], '');
      }
      issues.push({ code: 'action_abstained', severity: 'info', message: '模板臂没有可用行动，按不行动' });
      return evidence('action', key, { kind: 'skip' }, 'fallback', started, issues, [], '');
    }
    const generated = await generate<{ kind: 'act'; text?: string; structured?: ActionStructure } | { kind: 'skip' }>({
      task: 'action', key, prompt: actionPrompt(scene), maxTokens: tokens('action'),
      repairPrompt: (attemptIssues) => (attemptIssues.some((issue) => issue.code === 'action_is_task_goal')
        ? actionPrompt(scene, { omitTasks: true })
        : null),
      fallback: (attemptIssues) => (attemptIssues.some((issue) => issue.code === 'action_is_task_goal') ? templateFallback : null),
      schema: taskOutputSchema('action', asJson({})),
      decode: (raw) => decodeTaskOutput('action', raw) as unknown as { kind: 'act'; text?: string } | { kind: 'skip' },
      check: (value) => {
        if (value.kind === 'skip') return { value, issues: [{ code: 'model_skip', severity: 'info', message: `${scene.actorName}此刻不行动` }], repairs: [] };
        const checked = checkActionText(String(value.text ?? ''), scene, call.state, checkOptions);
        return {
          value: {
            kind: 'act', text: checked.value,
            ...(options.structuredActions
              ? { structured: buildActionStructure(checked.value, scene, call.state, checkOptions.maxTargets) }
              : {}),
          },
          issues: checked.issues, repairs: checked.repairs,
        };
      },
    });

    if (generated.accepted) {
      const acceptedIssues = generated.fallback
        ? [...generated.accepted.issues.filter((issue) => issue.code !== 'action_is_task_goal'),
          { code: 'template_action' as const, severity: 'info' as const, message: `${scene.actorName}的任务目标句被拒，改用已校验的模板行动` }]
        : generated.accepted.issues;
      return evidence('action', key, asJson(generated.accepted.value), generated.fallback ? 'micro' : 'model', started,
        [...issues, ...acceptedIssues], generated.calls, generated.accepted.raw);
    }
    issues.push(...generated.lastIssues, { code: 'repair_failed', severity: 'error', message: '行动判断没有可用输出，按不行动回退' });
    return evidence('action', key, { kind: 'skip' }, 'fallback', started, issues, generated.calls, generated.lastRaw);
  }

  async function targets(key: string, rawInput: Json): Promise<HandlerResult> {
    const started = now();
    const call = readTargetsCall(key, rawInput);
    const issues: ActionIssue[] = [];
    const scene = buildScene(call.state, call.sourceId, { aliases: options.aliases });
    if (!scene.visible.length) {
      issues.push({ code: 'no_visible_candidates', severity: 'info', message: '本地点没有其他角色，行动不可能牵连到场人物' });
      issues.push({ code: 'empty_targets', severity: 'info', message: '没有需要立即反应的在场人物' });
      return evidence('targets', key, { targets: [] }, 'program', started, issues, [], '');
    }

    const micro = options.microTargets;
    if (micro) {
      try {
        const out = await micro({
          state: call.state, sourceId: call.sourceId,
          actionText: call.actionText, maxTargets: checkOptions.maxTargets,
        });
        if (out) {
          const value: TargetsValue = {
            targets: out.targets.slice(0, checkOptions.maxTargets).map((id) => ({ targetId: id })),
          };
          const checked = checkTargets(value, scene, call.state, call.actionText, checkOptions);
          if (!checked.issues.some((item) => item.severity === 'error')) {
            const rules = out.source === 'rules';
            issues.push({
              code: 'micro_targets', severity: 'info',
              message: rules ? '规则命中目标' : '微型打分器命中目标',
            });
            return evidence('targets', key, asJson(checked.value), rules ? 'program' : 'micro', started,
              [...issues, ...checked.issues], [], '');
          }
          issues.push({
            code: 'micro_rejected', severity: 'warn',
            message: `微型目标被校验拒绝：${describeFailure(checked.issues)}`,
          });
        } else {
          issues.push({ code: 'micro_abstained', severity: 'info', message: '微型目标无结果，回退 LLM' });
        }
      } catch (caught) {
        issues.push({
          code: 'micro_failed', severity: 'warn',
          message: `微型目标失败：${caught instanceof Error ? caught.message : String(caught)}`,
        });
      }
    }

    if (options.targetsNoLlm) {
      const rule = resolveRuleTargets(call.actionText, scene, checkOptions.maxTargets);
      if (rule && rule.length) {
        const kept: TargetsValue = { targets: rule.map((id) => ({ targetId: id })) };
        const checked = checkTargets(kept, scene, call.state, call.actionText, checkOptions);
        if (!checked.issues.some((item) => item.severity === 'error')) {
          issues.push({ code: 'rule_targets_kept', severity: 'info', message: '微型打分器未确认，规则臂保留点名的在场目标' });
          return evidence('targets', key, asJson(checked.value), 'program', started, [...issues, ...checked.issues], [], '');
        }
      }
      issues.push({ code: 'targets_capped', severity: 'info', message: '规则臂弃权，按无目标继续（不调用 LLM）' });
      return evidence('targets', key, { targets: [] }, 'fallback', started, issues, [], '');
    }
    const generated = await generate<TargetsValue>({
      task: 'targets', key, prompt: targetsPrompt(scene, call.actionText, checkOptions.maxTargets),
      maxTokens: tokens('targets'), schema: TARGETS_SCHEMA,
      decode: (raw) => decodeTaskOutput('targets', raw) as unknown as TargetsValue,
      check: (value) => checkTargets(value, scene, call.state, call.actionText, checkOptions),
    });

    if (generated.accepted) {
      return evidence('targets', key, asJson(generated.accepted.value), 'model', started,
        [...issues, ...generated.accepted.issues], generated.calls, generated.accepted.raw);
    }
    issues.push(...generated.lastIssues, { code: 'repair_failed', severity: 'error', message: '牵连判断没有可用输出，按无目标回退' });
    issues.push({ code: 'empty_targets', severity: 'info', message: '没有需要立即反应的在场人物' });
    return evidence('targets', key, { targets: [] }, 'fallback', started, issues, generated.calls, generated.lastRaw);
  }

  async function reaction(key: string, rawInput: Json): Promise<HandlerResult> {
    const started = now();
    const call = readReactionCall(key, rawInput);
    const issues: ActionIssue[] = [];
    const state = call.state;
    if (!state.characters[call.sourceId]) throw new Error(`reaction_source_unknown:${call.sourceId}`);
    if (!state.characters[call.memberId]) throw new Error(`reaction_member_unknown:${call.memberId}`);
    const scene = buildScene(state, call.memberId, { aliases: options.aliases });
    const source: SceneCharacter = characterView(state, call.sourceId,
      state.characters[call.sourceId] && scene.visible.some((character) => character.id === call.sourceId) ? 'visible' : 'absent');

    // The player's character is never written by the model. The admitted
    // reaction slot still needs a legal action text, so the program returns
    // an explicit non-action: the player keeps the next decision.
    if (scene.isProtagonist && options.protagonistReaction !== 'model') {
      issues.push({
        code: 'protagonist_reaction_minimal', severity: 'info',
        message: '被牵连的是主角，模型不代写玩家角色的反应；本段记为未反应，决定权留在玩家',
      });
      return evidence('reaction', key, asJson(`${scene.actorName}没有作出反应。`), 'program', started, issues, [], '');
    }

    if (options.microReaction) {
      try {
        const text = await options.microReaction({
          scene, source, sourceActionText: call.sourceActionText, state,
        });
        if (text) {
          const checked = checkReactionText(text, { scene, state, source, sourceActionText: call.sourceActionText }, checkOptions);
          if (!checked.issues.some((issue) => issue.severity === 'error')) {
            issues.push({ code: 'micro_reaction', severity: 'info', message: `${scene.actorName}的反应由触发事件与三个评分头选出` });
            return evidence('reaction', key, asJson(checked.value), 'micro', started, issues, [], '');
          }
          issues.push({ code: 'micro_reaction_rejected', severity: 'info', message: '反应微型工作流的候选未通过反应检查，改由模型生成' });
        }
      } catch {
        // A micro reaction failure is an abstain, not a task failure.
      }
    }

    if (options.microOnly) {
      const text = `${scene.actorName}没有立刻作出反应。`;
      issues.push({ code: 'micro_reaction', severity: 'info', message: 'micro-only 中性反应模板' });
      return evidence('reaction', key, asJson(text), 'program', started, issues, [], '');
    }
    const generated = await generate<string>({
      task: 'reaction', key, prompt: reactionPrompt(scene, source, call.sourceActionText), maxTokens: tokens('reaction'),
      decode: (raw) => decodeTaskOutput('reaction', raw) as string,
      check: (value) => checkReactionText(value, { scene, state, source, sourceActionText: call.sourceActionText }, checkOptions),
    });

    if (generated.accepted) {
      return evidence('reaction', key, asJson(generated.accepted.value), 'model', started,
        [...issues, ...generated.accepted.issues], generated.calls, generated.accepted.raw);
    }
    issues.push(...generated.lastIssues, { code: 'repair_failed', severity: 'error', message: '反应生成没有可用输出，按最小反应回退' });
    return evidence('reaction', key, asJson(`${scene.actorName}的反应慢了半拍。`), 'fallback', started, issues, generated.calls, generated.lastRaw);
  }

  return { action, targets, reaction };
}

export interface ActionModelPort {
  generate(task: ModelTask, key: string, input: Json): Promise<Json>;
  readonly handlers: ActionHandlers;
  readonly evidence: HandlerResult[];
}

/** Thin WorldModelPort adapter for the three tasks. Any other task throws:
 * results/updates/narration keep their existing owner and must be delegated
 * by the caller instead of silently collapsing to a fallback here. */
export function createActionModelPort(engine: InferenceEngine, options: ActionHandlerOptions = {}): ActionModelPort {
  const handlers = createActionHandlers({ engine, options });
  const evidence: HandlerResult[] = [];
  const record = (result: HandlerResult): Json => {
    evidence.push(result);
    return result.value;
  };
  return {
    handlers,
    evidence,
    async generate(task: ModelTask, key: string, input: Json): Promise<Json> {
      if (task === 'action') return record(await handlers.action(key, input));
      if (task === 'targets') return record(await handlers.targets(key, input));
      if (task === 'reaction') return record(await handlers.reaction(key, input));
      throw new Error(`unsupported_action_port_task:${task}`);
    },
  };
}

/** The scene a handler would see. Exported for probes and tests that need to
 * assert on the exact visible/absent split without calling the model. */
export function sceneFor(state: WorldState, focusId: string, input: { playerInput?: string | null; intentStatus?: string } = {}): ActionScene {
  return buildScene(state, focusId, { playerInput: input.playerInput ?? null, intentStatus: input.intentStatus ?? 'pending' });
}
