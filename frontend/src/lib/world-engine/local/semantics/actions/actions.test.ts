/** Structural and rule-level tests for the action handlers.
 *
 * The engine is scripted on purpose: these tests prove that inputs reach the
 * model, that the declared call shapes and the codec stay intact, and that
 * the program guards accept/reject/repair the cases they claim to. They are
 * NOT semantic evidence — a scripted reply says nothing about what a real
 * model does with these prompts. Real-model evidence lives in
 * frontend/scripts/parallel-actions/ and its archive.
 */
import { describe, expect, it } from 'vitest';
import type { InferenceEngine } from '../../../runtime/engine';
import { decodeTaskOutput } from '../../../runtime/structured-output';
import type { Json, WorldState } from '../../../types';
import { createActionHandlers, createActionModelPort, buildScene, actionPrompt as actionPromptForTest, targetsPrompt as targetsPromptForTest, type HandlerResult } from './index';
import { buildTestWorld, withPosition } from './fixtures';
import type { ActionParser } from '../../micro/action-parse';

type Reply = string | Error | ((prompt: string, call: number) => string);

class ScriptedEngine implements InferenceEngine {
  readonly info = { backend: 'scripted', modelId: 'scripted-test' };
  readonly prompts: string[] = [];
  private readonly replies: Reply[];
  constructor(replies: Reply[]) { this.replies = replies; }
  async load(): Promise<void> { /* nothing to load */ }
  async complete(prompt: string): Promise<string> {
    this.prompts.push(prompt);
    const reply = this.replies.shift();
    if (reply === undefined) throw new Error('scripted engine ran out of replies');
    if (reply instanceof Error) throw reply;
    return typeof reply === 'function' ? reply(prompt, this.prompts.length) : reply;
  }
  async dispose(): Promise<void> { /* nothing to dispose */ }
}

function actInput(state: WorldState, actor: string, inputText: string | null, intentStatus = 'pending'): Json {
  return { actor, advance: { inputText, intentStatus }, workingState: state } as unknown as Json;
}
function targetsInput(state: WorldState, sourceId: string, actionText: string): Json {
  return { sourceId, actionText, workingState: state } as unknown as Json;
}
function reactionInput(state: WorldState, sourceId: string, memberId: string, sourceActionText: string): Json {
  return { sourceId, memberId, sourceActionText, rollId: 'roll_1', workingState: state } as unknown as Json;
}
function codes(result: HandlerResult): string[] {
  return result.issues.map((item) => item.code);
}
function codecAccepts(result: HandlerResult): void {
  const raw = typeof result.value === 'string' ? result.value : JSON.stringify(result.value);
  expect(() => decodeTaskOutput(result.task, raw)).not.toThrow();
}

describe('prompts do not offer a copyable fake id', () => {
  it('shows a registered target id in the targets example', () => {
    const state = buildTestWorld();
    const scene = buildScene(state, 'hero');
    const prompt = targetsPromptForTest(scene, '阿宁把木箱推到门边。', 2);
    // A literal "角色id"/"id" in the example is what small models copy; the
    // 13:21Z run produced the literal `id` in the updates output.
    expect(prompt).toContain('"targetId":"ally"');
    expect(prompt).not.toContain('角色id');
    expect(prompt).not.toMatch(/"targetId":"id"/);
  });
});

describe('micro targets port', () => {
  it('accepts a micro port result without calling the model', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({
      engine, options: { microTargets: () => ({ targets: ['ally'] }) },
    });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我把水壶递给阿宁。'));
    expect(result.source).toBe('micro');
    expect(result.value).toEqual({ targets: [{ targetId: 'ally' }] });
    expect(result.attempts).toBe(0);
    expect(engine.prompts.length).toBe(0);
    codecAccepts(result);
  });

  it('falls back to the model when the port abstains', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"targets":[{"targetId":"ally"}]}']);
    const handlers = createActionHandlers({
      engine, options: { microTargets: () => null },
    });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我把水壶递给阿宁。'));
    expect(result.source).toBe('model');
    expect(codes(result)).toContain('micro_abstained');
    expect(engine.prompts.length).toBe(1);
  });
});

describe('scene derivation', () => {
  it('separates present, nested-location, absent and carried entities', () => {
    const state = buildTestWorld();
    const scene = buildScene(state, 'hero');
    expect(scene.visible.map((character) => character.id)).toEqual(['ally']);
    // 小满 is inside cage (a child location of hall), so not in the same room.
    expect(scene.absent.map((character) => character.id)).toEqual(['rival', 'servant']);
    expect(scene.items.map((item) => item.id)).toEqual(['crate', 'knife', 'torch']);
    expect(scene.items.find((item) => item.id === 'knife')?.position).toContain('木箱');
    expect(scene.items.find((item) => item.id === 'knife')?.position).toContain('大厅');
    expect(scene.items.find((item) => item.id === 'torch')?.position).toContain('路明非');
    expect(scene.actor.tasks[0]).toMatchObject({ id: 'task_hero_key', status: 'pending' });
    expect(scene.roomChain).toEqual(['大厅']);
  });

  it('reports an unregistered focus id instead of inventing a scene', () => {
    expect(() => buildScene(buildTestWorld(), 'nobody')).toThrow(/actor_unknown/);
  });
});

describe('action: autonomous, named and failed judgement', () => {
  it('asks the model for an unnamed same-room NPC and accepts an autonomous action', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"kind":"act","text":"阿宁退回门边，把门闩压紧。"}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '我靠在墙边喘口气。'));

    expect(result.source).toBe('model');
    expect(result.value).toEqual({ kind: 'act', text: '阿宁退回门边，把门闩压紧。' });
    expect(result.attempts).toBe(1);
    expect(codes(result)).not.toContain('actor_out_of_scene');
    expect(codes(result)).not.toContain('model_skip');
    // The task and the scene are in the prompt: no name/interaction gate ran.
    expect(engine.prompts[0]).toContain('task_ally_watch');
    // The player's sentence is not quoted to an NPC (the 16:46 product run
    // copied it as nono's action); the same-room line points at the events.
    expect(engine.prompts[0]).not.toContain('我靠在墙边喘口气。');
    expect(engine.prompts[0]).toContain('主角也在同一地点');
    expect(engine.prompts[0]).toContain('守住大厅木门');
    expect(engine.prompts[0]).toContain('老周');
    codecAccepts(result);
  });

  it('lets a named NPC legitimately do nothing', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"kind":"skip"}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '阿宁，你看见钥匙了吗？'));

    expect(result.source).toBe('model');
    expect(result.value).toEqual({ kind: 'skip' });
    expect(codes(result)).toContain('model_skip');
    expect(result.fallback).toBe(false);
    codecAccepts(result);
  });

  it('repairs an NPC action that copies the player words verbatim', async () => {
    const state = buildTestWorld();
    const player = '我把木箱推到门边挡住门。';
    const engine = new ScriptedEngine([
      JSON.stringify({ kind: 'act', text: player }),
      '{"kind":"act","text":"阿宁抬手抵住箱沿，把箱子挪正。"}',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', player));

    expect(result.attempts).toBe(2);
    expect(result.value).toEqual({ kind: 'act', text: '阿宁抬手抵住箱沿，把箱子挪正。' });
    expect(codes(result)).toContain('npc_repeats_player');
    expect(codes(result)).toContain('repair_requested');
    expect(engine.prompts[1]).toContain('上一次输出不能采用');
    codecAccepts(result);
  });

  it('falls back to inaction when the model keeps impersonating the player', async () => {
    const state = buildTestWorld();
    const player = '我把木箱推到门边挡住门。';
    const engine = new ScriptedEngine([JSON.stringify({ kind: 'act', text: player }), JSON.stringify({ kind: 'act', text: player })]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', player));

    expect(result.value).toEqual({ kind: 'skip' });
    expect(result.source).toBe('fallback');
    expect(result.fallback).toBe(true);
    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('repair_failed');
    codecAccepts(result);
  });

  it('keeps the explicit skip arm at zero calls for a character in another room', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine, options: { offscreenPolicy: 'skip' } });
    const result = await handlers.action('rival', actInput(state, 'rival', '我靠在墙边喘口气。'));

    expect(result.value).toEqual({ kind: 'skip' });
    expect(result.source).toBe('program');
    expect(codes(result)).toContain('actor_out_of_scene');
    expect(engine.prompts).toHaveLength(0);
    codecAccepts(result);
  });

  it('judges a character in another room from its own scene by default', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"kind":"act","text":"老周把字条塞进袖口，转身把书房门锁上。"}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('rival', actInput(state, 'rival', '我在大厅喊老周的名字。'));

    expect(result.source).toBe('model');
    expect(engine.prompts).toHaveLength(1);
    expect(codes(result)).not.toContain('actor_out_of_scene');
    expect(result.value).toEqual({ kind: 'act', text: '老周把字条塞进袖口，转身把书房门锁上。' });
    codecAccepts(result);
  });

  it('gives an off-screen actor its own room but not the protagonist room, input or absent rooms', () => {
    const state = buildTestWorld();
    const scene = buildScene(state, 'rival', { playerInput: '我在大厅喊老周的名字。' });
    expect(scene.offscreen).toBe(true);
    const prompt = actionPromptForTest(scene);
    // Own room and its own tasks stay: the judgement is local.
    expect(prompt).toContain('书房');
    expect(prompt).toContain('task_rival_guard');
    expect(prompt).toContain('这个角色不在主角所在的地点');
    // The player's room name, its description, the player's sentence and the
    // other-room list are all remote knowledge the actor does not have.
    expect(prompt).not.toContain('大厅');
    expect(prompt).not.toContain('木门半掩');
    expect(prompt).not.toContain('我在大厅喊老周的名字。');
    expect(prompt).not.toContain('不在场角色');
    expect(prompt).not.toContain('门口');
  });

  it('keeps the player pending command as the frozen action', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('hero', actInput(state, 'hero', '我推开木箱。'));

    expect(result.value).toEqual({ kind: 'act', text: '我推开木箱。' });
    expect(result.source).toBe('program');
    expect(codes(result)).toContain('protagonist_command');
    expect(engine.prompts).toHaveLength(0);
    codecAccepts(result);
  });

  it('lets the decision model answer the autonomy arm (S48)', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const seen: import('../../micro/protagonist').ProtagonistDecisionInput[] = [];
    const handlers = createActionHandlers({
      engine,
      options: {
        protagonistAutonomy: true,
        protagonistDecisionModel: (input) => {
          seen.push(input);
          return { decision: 'refuse', reason: '' };
        },
      },
    });
    const result = await handlers.action('hero', actInput(state, 'hero', '我直接冲进书房。'));
    expect(seen).toHaveLength(1);
    expect(seen[0].text).toBe('我直接冲进书房。');
    expect(seen[0].personality.length).toBeGreaterThan(0);
    expect(seen[0].sanity).toBe(state.characters.hero.sanity);
    expect(result.value).toEqual({ kind: 'skip' });
    expect(result.issues.some((issue) => issue.message.includes('主角自主决定：refuse'))).toBe(true);
    expect(engine.prompts).toHaveLength(0);
  });

  it('falls back to the program arm when the decision model cannot realize an adjust', async () => {
    const state = buildTestWorld();
    const handlers = createActionHandlers({
      engine: new ScriptedEngine([]),
      options: {
        protagonistAutonomy: true,
        protagonistDecisionModel: () => ({ decision: 'adjust', reason: '先看看' }),
      },
    });
    const result = await handlers.action('hero', actInput(state, 'hero', '我直接冲进书房。'));
    // adjust without a realized action is rejected; the control arm hesitates.
    expect(result.value).toEqual({ kind: 'skip' });
    expect(result.issues.some((issue) => issue.message.includes('主角自主决定：hesitate'))).toBe(true);
  });

  it('lets a model ranker choose among the legal template actions (S50)', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    let candidates: Array<{ id: string; text: string }> = [];
    const handlers = createActionHandlers({
      engine,
      options: {
        behaviorRanker: (input) => {
          candidates = input.candidates;
          return { order: [...input.candidates].reverse().map((row) => row.id) };
        },
      },
    });
    const result = await handlers.action('ally', actInput(state, 'ally', null));
    expect(candidates.length).toBeGreaterThan(1);
    expect(result.value).toEqual({ kind: 'act', text: candidates[candidates.length - 1].text });
    expect(result.source).toBe('micro');
    expect(engine.prompts).toHaveLength(0);
  });

  it('lets the ranker order structured space candidates (S56)', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const captured: { candidates?: Array<{ id: string; text: string }> } = {};
    const handlers = createActionHandlers({
      engine,
      options: {
        actionSpace: true,
        behaviorRanker: (input) => {
          captured.candidates = input.candidates;
          return { order: [...input.candidates].reverse().map((row) => row.id) };
        },
      },
    });
    const result = await handlers.action('ally', actInput(state, 'ally', null));
    expect(captured.candidates?.length ?? 0).toBeGreaterThan(1);
    const last = captured.candidates![captured.candidates!.length - 1];
    expect(result.value).toEqual({ kind: 'act', text: last.text });
    expect(engine.prompts).toHaveLength(0);
  });

  it('never lets the model write the protagonist after the command was consumed', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"kind":"act","text":"路明非顺着箱盖的缝隙又顶了一下。"}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('hero', actInput(state, 'hero', '我推开木箱。', 'consumed'));

    // A consumed opportunity means the input was already handled (or this is
    // an automatic round). Replaying it would re-execute the player's command,
    // and generating a new protagonist action would take the decision away
    // from the player, so the program answers skip and spends no model call.
    expect(result.source).toBe('program');
    expect(result.value).toEqual({ kind: 'skip' });
    expect(result.attempts).toBe(0);
    expect(engine.prompts).toHaveLength(0);
    expect(codes(result)).toContain('protagonist_command_consumed');
    codecAccepts(result);
  });

  it('drops a leading answer label from an action and a reaction', async () => {
    const state = buildTestWorld();
    const actionEngine = new ScriptedEngine([JSON.stringify({ kind: 'act', text: '行动：阿宁把木门拉上，横过门栓。' })]);
    const actionResult = await createActionHandlers({ engine: actionEngine }).action('ally', actInput(state, 'ally', '我盯着门口。'));
    expect(actionResult.value).toEqual({ kind: 'act', text: '阿宁把木门拉上，横过门栓。' });

    const reactionEngine = new ScriptedEngine(['反应：阿宁按住门板，让路明非退到柜台后。']);
    const reactionResult = await createActionHandlers({ engine: reactionEngine }).reaction('hero', reactionInput(state, 'hero', 'ally', '路明非把木门推开，问阿宁还能不能走。'));
    expect(String(reactionResult.value)).toBe('阿宁按住门板，让路明非退到柜台后。');
  });

  it('rewrites a clause-initial first person in a reaction too', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['我按住门板，让路明非退到柜台后。']);
    const result = await createActionHandlers({ engine }).reaction('hero', reactionInput(state, 'hero', 'ally', '路明非把木门推开，问阿宁还能不能走。'));

    expect(result.attempts).toBe(1);
    expect(String(result.value)).toBe('阿宁按住门板，让路明非退到柜台后。');
    expect(codes(result)).toContain('first_person_rewritten');
    expect(codes(result)).not.toContain('reaction_first_person');
  });

  it('rewrites a clause-initial first person instead of burning a repair', async () => {
    const state = buildTestWorld();
    // The 13:21Z run answered twice in first person and fell back to a skip.
    // The actor is known, so the subject is a deterministic reference: rewrite
    // it and keep the model's action, with the original recorded in the issue.
    const engine = new ScriptedEngine(['{"kind":"act","text":"我退回门边，把门闩压紧。"}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '我靠在墙边喘口气。'));

    expect(result.attempts).toBe(1);
    expect(codes(result)).not.toContain('action_first_person');
    expect(codes(result)).toContain('first_person_rewritten');
    expect(result.value).toEqual({ kind: 'act', text: '阿宁退回门边，把门闩压紧。' });
    const rewritten = result.issues.find((item) => item.code === 'first_person_rewritten');
    expect(rewritten?.detail).toContain('我退回门边');
    codecAccepts(result);
  });

  it('still rejects a mid-clause first person that means the player', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([
      '{"kind":"act","text":"老周把我推到门边，自己退开。"}',
      '{"kind":"act","text":"阿宁把门闩压紧，退到门边。"}',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '我靠在墙边喘口气。'));

    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('action_first_person');
    expect(result.value).toEqual({ kind: 'act', text: '阿宁把门闩压紧，退到门边。' });
  });

  it('rejects an action that puts an absent character in the scene', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([
      '{"kind":"act","text":"阿宁把钥匙交给老周。"}',
      '{"kind":"act","text":"阿宁把钥匙收进自己的口袋。"}',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '我靠在墙边喘口气。'));

    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('absent_character_in_action');
    expect(result.value).toEqual({ kind: 'act', text: '阿宁把钥匙收进自己的口袋。' });
    codecAccepts(result);
  });

  it('keeps an incidental mention of someone elsewhere as a warning', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"kind":"act","text":"阿宁把老周的名字写在门框上，退开半步。"}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '我靠在墙边喘口气。'));

    expect(result.source).toBe('model');
    expect(result.attempts).toBe(1);
    expect(result.issues.find((item) => item.code === 'absent_character_in_action')?.severity).toBe('warn');
    codecAccepts(result);
  });

  it('rejects a task goal copied as the action', async () => {
    const state = buildTestWorld();
    const goal = state.characters.ally!.tasks.task_ally_watch.goal;
    const engine = new ScriptedEngine([
      JSON.stringify({ kind: 'act', text: goal }),
      '{"kind":"act","text":"阿宁走到门后，把门闩扣上。"}',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '我靠在墙边喘口气。'));

    // A goal copy is rejected, but a checked template candidate replaces it
    // instead of paying a repair call for the same sentence.
    expect(result.attempts).toBe(1);
    expect(result.source).toBe('micro');
    expect(codes(result)).toContain('template_action');
    expect(codes(result)).not.toContain('action_is_task_goal');
    expect(result.value).not.toEqual({ kind: 'act', text: goal });
    codecAccepts(result);
  });

  it('uses the judge-ranked candidate, not the first legal one, as the fallback', async () => {
    const state = buildTestWorld();
    const goal = state.characters.ally!.tasks.task_ally_watch.goal;
    const engine = new ScriptedEngine([JSON.stringify({ kind: 'act', text: goal })]);
    let candidates: string[] = [];
    const handlers = createActionHandlers({
      engine,
      options: {
        judge: (pairs) => {
          candidates = pairs.map((pair) => pair.text);
          // Below the direct micro gate (task/scene < 0.5) but enough to rank.
          return pairs.map((_, index) => (index === pairs.length - 1
            ? { task: 0.4, personality: 0.4, scene: 0.4 }
            : { task: 0.1, personality: 0.1, scene: 0.1 }));
        },
      },
    });
    const result = await handlers.action('ally', actInput(state, 'ally', '我靠在墙边喘口气。'));
    expect(result.source).toBe('micro');
    expect(result.attempts).toBe(1);
    expect(result.value).toEqual({ kind: 'act', text: candidates.at(-1) });
  });

  it('rejects a paraphrase of the player action, not only a verbatim copy', async () => {
    const state = buildTestWorld();
    // No 8-character contiguous span with the player line: only the
    // in-order coverage check can catch this dropped-subject restatement.
    const engine = new ScriptedEngine([
      '{"kind":"act","text":"把护目镜推上去，看巷口的动静。"}',
      '{"kind":"act","text":"阿宁把对讲机从腰间取下来，换了一块电池。"}',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '我把护目镜推上去，先看巷口的动静。'));

    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('npc_repeats_player');
    expect(result.value).toEqual({ kind: 'act', text: '阿宁把对讲机从腰间取下来，换了一块电池。' });
    codecAccepts(result);
  });

  it('recovers from an unparsable answer with the paid evidence kept', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['不是 JSON', '{"kind":"skip"}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('ally', actInput(state, 'ally', '我靠在墙边喘口气。'));

    expect(result.attempts).toBe(2);
    expect(result.calls[0]).toMatchObject({ decoded: false, attempt: 1, raw: '不是 JSON' });
    expect(result.calls[0].error).toMatch(/structured output rejected/);
    expect(codes(result)).toContain('decode_failure');
    expect(result.value).toEqual({ kind: 'skip' });
    codecAccepts(result);
  });
});

describe('targets: anaphora, names, absence and containers', () => {
  it('resolves a pronoun to the only present character through the model', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"targets":[{"targetId":"ally"}]}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我把水壶递给他。'));

    expect(result.source).toBe('model');
    expect(result.value).toEqual({ targets: [{ targetId: 'ally' }] });
    expect(codes(result)).toContain('anaphora_present');
    expect(engine.prompts[0]).toContain('我把水壶递给他。');
    expect(engine.prompts[0]).toContain('指代');
    codecAccepts(result);
  });

  it('maps a target returned by name back to its id', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"targets":[{"targetId":"阿宁"}]}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我抬手拦住阿宁。'));

    expect(result.value).toEqual({ targets: [{ targetId: 'ally' }] });
    expect(result.source).toBe('model');
    codecAccepts(result);
  });

  it('drops an absent target and asks for a repair', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"targets":[{"targetId":"rival"}]}', '{"targets":[]}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我朝书架喊了一声。'));

    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('target_absent');
    expect(result.value).toEqual({ targets: [] });
    expect(engine.prompts[1]).toContain('不在本地点');
    codecAccepts(result);
  });

  it('rejects an item named as a target (container, not a person)', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"targets":[{"targetId":"木箱"}]}', '{"targets":[]}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我把木箱推开。'));

    expect(codes(result)).toContain('target_not_character');
    expect(result.value).toEqual({ targets: [] });
    codecAccepts(result);
  });

  it('returns empty targets without a model call when nobody is present', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.targets('rival', targetsInput(state, 'rival', '我把字条收进袖子里。'));

    expect(result.value).toEqual({ targets: [] });
    expect(result.source).toBe('program');
    expect(codes(result)).toContain('no_visible_candidates');
    expect(engine.prompts).toHaveLength(0);
    codecAccepts(result);
  });

  it('accepts a legal empty target set as a model answer', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"targets":[]}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我走到窗边看了一眼。'));

    expect(result.source).toBe('model');
    expect(result.value).toEqual({ targets: [] });
    expect(codes(result)).toContain('empty_targets');
    expect(result.fallback).toBe(false);
    codecAccepts(result);
  });

  it('treats a named absent character as background, not as a target', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"targets":[]}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我去书房找老周。'));

    expect(result.value).toEqual({ targets: [] });
    expect(codes(result)).toContain('absent_character_named');
    codecAccepts(result);
  });

  it('caps the declared targets and reports the cap', async () => {
    const state = withPosition(buildTestWorld(), 'servant', { containerId: 'hall', slotId: null, relativeTo: null });
    const engine = new ScriptedEngine(['{"targets":[{"targetId":"ally"},{"targetId":"servant"}]}']);
    const handlers = createActionHandlers({ engine, options: { maxTargets: 1 } });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我朝阿宁和小满喊了一声。'));

    expect(result.value).toEqual({ targets: [{ targetId: 'ally' }] });
    expect(codes(result)).toContain('targets_capped');
    codecAccepts(result);
  });

  it('keeps a visible target the action does not name: naming is the model call', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"targets":[{"targetId":"ally"}]}']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.targets('hero', targetsInput(state, 'hero', '我走向巷子尽头的检修口。'));

    expect(result.attempts).toBe(1);
    expect(result.value).toEqual({ targets: [{ targetId: 'ally' }] });
    expect(result.source).toBe('model');
    expect(result.issues.some((issue) => issue.severity === 'error')).toBe(false);
    codecAccepts(result);
  });
});

describe('reaction: causal link, attribution and player agency', () => {
  it('accepts a reaction of the admitted member toward the specific threat', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['阿宁伸手扶住箱角，没让箱盖砸到地上。']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.reaction('hero', reactionInput(state, 'hero', 'ally', '我把木箱推到门边。'));

    expect(result.source).toBe('model');
    expect(result.value).toBe('阿宁伸手扶住箱角，没让箱盖砸到地上。');
    expect(result.attempts).toBe(1);
    expect(engine.prompts[0]).toContain('我把木箱推到门边。');
    expect(engine.prompts[0]).toContain('发起者的行动');
    codecAccepts(result);
  });

  it('uses the reaction micro port without a language-model call', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({
      engine,
      options: { microReaction: () => '阿宁向后退半步，抬手护住要害。' },
    });
    const result = await handlers.reaction('hero', reactionInput(state, 'hero', 'ally', '我把木箱推到门边挡住门口。'));
    expect(result.source).toBe('micro');
    expect(result.value).toBe('阿宁向后退半步，抬手护住要害。');
    expect(engine.prompts).toHaveLength(0);
    expect(codes(result)).toContain('micro_reaction');
    expect(codes(result)).not.toContain('reaction_echoes_source');
    codecAccepts(result);
  });

  it('repairs a reaction that echoes the source action', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([
      '我把木箱推到门边，挡住门口。',
      '阿宁侧身让开，伸手把箱沿往里一送。',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.reaction('hero', reactionInput(state, 'hero', 'ally', '我把木箱推到门边挡住门口。'));

    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('reaction_echoes_source');
    expect(result.value).toBe('阿宁侧身让开，伸手把箱沿往里一送。');
    codecAccepts(result);
  });

  it('rejects a reaction written as the source acting', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([
      '路明非把木箱推开了，阿宁看着。',
      '阿宁看着木箱滑到自己面前。',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.reaction('hero', reactionInput(state, 'hero', 'ally', '我把木箱推到门边。'));

    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('reaction_acts_for_source');
    expect(result.value).toBe('阿宁看着木箱滑到自己面前。');
    codecAccepts(result);
  });

  it('rejects a reaction that invents a character outside the scene', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([
      '阿宁冲老周喊了一声。',
      '阿宁抿住嘴，往门边挪了半步。',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.reaction('hero', reactionInput(state, 'hero', 'ally', '我把木箱推到门边。'));

    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('reaction_invents_character');
    expect(result.value).toBe('阿宁抿住嘴，往门边挪了半步。');
    codecAccepts(result);
  });

  it('keeps a reaction that names nobody: relevance is the model call', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['窗外的雨声停了。']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.reaction('hero', reactionInput(state, 'hero', 'ally', '我把木箱推到门边。'));

    expect(result.attempts).toBe(1);
    expect(result.value).toBe('窗外的雨声停了。');
    const errors = result.issues.filter((issue) => issue.severity === 'error');
    expect(errors).toEqual([]);
    codecAccepts(result);
  });

  it('never writes the player character as a reaction', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.reaction('ally', reactionInput(state, 'ally', 'hero', '阿宁把门闩压紧，回头看了路明非一眼。'));

    expect(result.source).toBe('program');
    expect(result.value).toBe('路明非没有作出反应。');
    expect(codes(result)).toContain('protagonist_reaction_minimal');
    expect(engine.prompts).toHaveLength(0);
    codecAccepts(result);
  });

  it('rejects a reaction that copies the member task goal', async () => {
    const state = buildTestWorld();
    const goal = state.characters.ally!.tasks.task_ally_watch.goal;
    const engine = new ScriptedEngine([
      goal,
      '阿宁把肩膀抵在门板上，侧耳听外头的脚步。',
    ]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.reaction('hero', reactionInput(state, 'hero', 'ally', '我把木箱推到门边。'));

    expect(result.attempts).toBe(2);
    expect(codes(result)).toContain('reaction_goal_copy');
    expect(result.value).toBe('阿宁把肩膀抵在门板上，侧耳听外头的脚步。');
    codecAccepts(result);
  });

  it('falls back to a minimal line after repeated bad reactions', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['我把木箱推到门边挡住门口。', '我把木箱推到门边挡住门口。']);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.reaction('hero', reactionInput(state, 'hero', 'ally', '我把木箱推到门边挡住门口。'));

    expect(result.source).toBe('fallback');
    expect(result.fallback).toBe(true);
    expect(result.value).toBe('阿宁的反应慢了半拍。');
    expect(codes(result)).toContain('repair_failed');
    codecAccepts(result);
  });
});

describe('model-port adapter', () => {
  it('serves the three action tasks and refuses to impersonate other tasks', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine(['{"kind":"skip"}']);
    const port = createActionModelPort(engine);
    const value = await port.generate('action', 'ally', actInput(state, 'ally', '我靠在墙边喘口气。'));

    expect(value).toEqual({ kind: 'skip' });
    expect(port.evidence).toHaveLength(1);
    expect(port.evidence[0].task).toBe('action');
    await expect(port.generate('results', 'g1', { workingState: state } as unknown as Json))
      .rejects.toThrow(/unsupported_action_port_task:results/);
  });
});

describe('structured action arm', () => {
  it('attaches a rule-derived structure to an accepted act', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([JSON.stringify({ kind: 'act', text: '阿宁走进书房。' })]);
    const result = await createActionHandlers({ engine, options: { structuredActions: true } })
      .action('ally', actInput(state, 'ally', null));
    const value = result.value as {
      kind: string;
      structured?: { category: string; actorId: string; destination: { containerId: string } | null };
    };
    expect(value.kind).toBe('act');
    expect(value.structured?.actorId).toBe('ally');
    expect(value.structured?.category).toBe('move');
    expect(value.structured?.destination?.containerId).toBe('study');
  });
  it('keeps the plain value shape when the arm is off', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([JSON.stringify({ kind: 'act', text: '阿宁走进书房。' })]);
    const result = await createActionHandlers({ engine, options: {} }).action('ally', actInput(state, 'ally', null));
    expect(result.value).toEqual({ kind: 'act', text: '阿宁走进书房。' });
  });
});

describe('structured protagonist command', () => {
  it('attaches a destination to the frozen player command', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const result = await createActionHandlers({ engine, options: { structuredActions: true } })
      .action('hero', actInput(state, 'hero', '我走进书房。'));
    const value = result.value as { structured?: { subActions?: Array<{ destination?: { containerId: string } | null }> } };
    expect(value.structured?.subActions?.[0]?.destination?.containerId).toBe('study');
    expect(engine.prompts).toEqual([]);
  });
  it('uses the model parser structure and keeps its dependencies', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const parser = () => ({
      category: 'use' as const, actorId: 'hero', targetIds: [], itemIds: ['torch'], destination: null, conditions: [],
      subActions: [
        { id: 'p1', text: '戴上护目镜', category: 'use' as const, targetIds: [], itemIds: ['torch'], destination: null, order: 1, dependsOn: [] },
        { id: 'p2', text: '推开门走进书房', category: 'move' as const, targetIds: [], itemIds: [], destination: { entityId: 'hero', containerId: 'study', slotId: null }, order: 2, dependsOn: ['p1'] },
      ],
    });
    const result = await createActionHandlers({ engine, options: { structuredActions: true, actionParser: parser } })
      .action('hero', actInput(state, 'hero', '我先戴上护目镜，再推开门走进书房。'));
    const value = result.value as { structured?: { subActions?: Array<{ id: string; dependsOn: string[] }> } };
    expect(value.structured?.subActions?.map((sub) => sub.id)).toEqual(['p1', 'p2']);
    expect(value.structured?.subActions?.[1]?.dependsOn).toEqual(['p1']);
    expect(engine.prompts).toEqual([]);
  });
  it('falls back to the program structure when the model shape is invalid', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const parser: ActionParser = () => ({ subActions: [] }) as never;
    const result = await createActionHandlers({ engine, options: { structuredActions: true, actionParser: parser } })
      .action('hero', actInput(state, 'hero', '我走进书房。'));
    const value = result.value as { structured?: { subActions?: Array<{ destination?: { containerId: string } | null }> } };
    expect(value.structured?.subActions?.[0]?.destination?.containerId).toBe('study');
  });
});

describe('behavior head', () => {
  it('takes a template action without calling the model', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine, options: { behavior: () => 'guard' } });
    const result = await handlers.action('ally', actInput(state, 'ally', null));
    expect(engine.prompts).toEqual([]);
    expect(result.source).toBe('micro');
    expect(String((result.value as { text?: string }).text)).toContain('守住');
  });
  it('falls back to the model when the head abstains', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([JSON.stringify({ kind: 'act', text: '阿宁走进书房。' })]);
    const handlers = createActionHandlers({ engine, options: { behavior: () => 'other' } });
    const result = await handlers.action('ally', actInput(state, 'ally', null));
    expect(engine.prompts).toHaveLength(1);
    expect(result.source).toBe('model');
  });
});

describe('three-judge behavior arm', () => {
  it('selects a candidate without calling the model', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({
      engine,
      options: { judge: (pairs) => pairs.map((_, index) => ({ task: index === 0 ? 0.9 : 0.1, personality: 0.8, scene: index === 0 ? 0.9 : 0.1 })) },
    });
    const result = await handlers.action('ally', actInput(state, 'ally', null));
    expect(engine.prompts).toEqual([]);
    expect(result.source).toBe('micro');
  });
  it('falls back when every candidate scores low', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([JSON.stringify({ kind: 'act', text: '阿宁走进书房。' })]);
    const handlers = createActionHandlers({
      engine,
      options: { judge: (pairs) => pairs.map(() => ({ task: 0.1, personality: 0.1, scene: 0.1 })) },
    });
    const result = await handlers.action('ally', actInput(state, 'ally', null));
    expect(engine.prompts).toHaveLength(1);
    expect(result.source).toBe('model');
  });
});

describe('template-only arms (S05)', () => {
  it('never calls the LLM for an action', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine, options: { templateOnly: true } });
    const result = await handlers.action('rival', actInput(state, 'rival', '老周守住书房里的字条。'));
    expect(engine.prompts).toEqual([]);
    expect(['micro', 'fallback']).toContain(result.source);
    if (result.source === 'fallback') expect(codes(result)).toContain('action_abstained');
  });

  it('never calls the LLM for targets', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine, options: { targetsNoLlm: true } });
    const result = await handlers.targets('t1', targetsInput(state, 'hero', '阿宁把木箱推到门边。'));
    expect(engine.prompts).toEqual([]);
    expect(result.value).toEqual({ targets: [{ targetId: 'ally' }] });
    expect(result.source).toBe('program');
    expect(codes(result)).toContain('rule_targets_kept');
    const empty = await handlers.targets('t2', targetsInput(state, 'hero', '我环顾四周。'));
    expect(empty.value).toEqual({ targets: [] });
    expect(empty.source).toBe('fallback');
    const negated = await handlers.targets('t3', targetsInput(state, 'hero', '别告诉阿宁钥匙在哪。'));
    expect(negated.value).toEqual({ targets: [] });
    expect(negated.source).toBe('fallback');
  });
});

describe('structured action-space arm (W1)', () => {
  const entry = (text: string, verb: string) => ({ text, verb });
  it('picks a program candidate without the model and varies the next choice', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const rows = new Map<string, ReturnType<typeof entry>[]>();
    const actionHistory = {
      get: (id: string) => rows.get(id) ?? [],
      push: (id: string, row: ReturnType<typeof entry>) => {
        const list = rows.get(id) ?? [];
        list.push(row);
        rows.set(id, list.slice(-3));
      },
    };
    const handlers = createActionHandlers({ engine, options: { actionSpace: true, actionHistory } });
    const first = await handlers.action('ally', actInput(state, 'ally', null));
    expect(first.source).toBe('program');
    expect(codes(first)).toContain('space_action');
    const second = await handlers.action('ally', actInput(state, 'ally', null));
    expect(second.source).toBe('program');
    expect((second.value as { text: string }).text).not.toBe((first.value as { text: string }).text);
    expect(engine.prompts).toEqual([]);
  });

  it('reports the chosen structured action to the model', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const chosen: Array<{ verb: string; text: string }> = [];
    const handlers = createActionHandlers({
      engine,
      options: { actionSpace: true, onActionChosen: (entry) => chosen.push({ verb: entry.verb, text: entry.text }) },
    });
    await handlers.action('ally', actInput(state, 'ally', null));
    expect(chosen).toHaveLength(1);
    expect(chosen[0]?.verb).toBeTruthy();
    expect(chosen[0]?.text).toBeTruthy();
  });

  it('uses the model behavior proposals before templates', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const chosen: string[] = [];
    await createActionHandlers({
      engine,
      options: {
        actionSpace: true,
        behaviorGenerator: () => [
          { text: '阿宁查看木箱。', verb: '查看', category: 'observe', objectId: 'crate' },
          { text: '阿宁走向书房。', verb: '走向', category: 'move', locationId: 'study' },
        ],
        onActionChosen: (entry) => chosen.push(entry.text),
      },
    }).action('ally', actInput(state, 'ally', null));
    expect(chosen[0]).toBe('阿宁查看木箱。');
  });

  it('drops a proposal with an unknown object id and takes the next valid one', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const chosen: string[] = [];
    await createActionHandlers({
      engine,
      options: {
        actionSpace: true,
        behaviorGenerator: () => [
          { text: '阿宁查看幽灵。', verb: '查看', category: 'observe', objectId: 'ghost' },
          { text: '阿宁查看木箱。', verb: '查看', category: 'observe', objectId: 'crate' },
        ],
        onActionChosen: (entry) => chosen.push(entry.text),
      },
    }).action('ally', actInput(state, 'ally', null));
    expect(chosen[0]).toBe('阿宁查看木箱。');
  });

  it('explores a non-top candidate when the epsilon arm is on', async () => {
    const state = buildTestWorld();
    const engine = new ScriptedEngine([]);
    const baseChosen: string[] = [];
    await createActionHandlers({
      engine, options: { actionSpace: true, onActionChosen: (entry) => baseChosen.push(entry.text) },
    }).action('ally', actInput(state, 'ally', null));
    const exploreChosen: string[] = [];
    await createActionHandlers({
      engine,
      options: { actionSpace: true, exploreEpsilon: 0.1, exploreRandom: () => 0, onActionChosen: (entry) => exploreChosen.push(entry.text) },
    }).action('ally', actInput(state, 'ally', null));
    expect(exploreChosen[0]).not.toBe(baseChosen[0]);
  });

  it('acts on a delegation delivered through eventsFor', async () => {
    const state = buildTestWorld();
    state.characters.ally.tasks = {};
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({
      engine,
      options: { actionSpace: true, eventsFor: (actorId) => (actorId === 'ally' ? ['楚子航让阿宁去书房查看情况'] : []) },
    });
    const result = await handlers.action('ally', actInput(state, 'ally', null));
    expect(result.source).toBe('program');
    expect((result.value as { text: string }).text).toContain('被委派');
    expect(engine.prompts).toEqual([]);
  });
});

describe('protagonist autonomy arm (S30)', () => {
  it('adjusts a risky locked-door input for a cautious protagonist', async () => {
    const state = buildTestWorld();
    state.initial.characters.hero.initialPersonality = '遇事先退半步，谨慎';
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine, options: { protagonistAutonomy: true } });
    const result = await handlers.action('hero', actInput(state, 'hero', '我踹开锁着的木门'));
    expect(result.source).toBe('program');
    expect((result.value as { text: string }).text).toContain('先检查门锁');
    expect(codes(result)).toContain('protagonist_autonomy');
  });

  it('keeps the frozen command when the autonomy arm is off', async () => {
    const state = buildTestWorld();
    state.initial.characters.hero.initialPersonality = '遇事先退半步，谨慎';
    const engine = new ScriptedEngine([]);
    const handlers = createActionHandlers({ engine });
    const result = await handlers.action('hero', actInput(state, 'hero', '我踹开锁着的木门'));
    expect((result.value as { text: string }).text).toBe('我踹开锁着的木门');
    expect(codes(result)).toContain('protagonist_command');
  });
});
