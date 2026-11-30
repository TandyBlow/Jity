import { describe, expect, it } from 'vitest';
import { IncompleteGenerationError } from '../../../runtime/engine';
import type { InferenceEngine } from '../../../runtime/engine';
import type { InitialState, Json, WorldState } from '../../../types';
import type { UpdatesCall, UpdatesStage } from '../../../schedule';
import { buildInitialState } from '../../state';
import { projectStage, unwrapIdBrackets } from './support';
import type { RoundProgressEvidence } from './support';
import { createContinuationPolicy, createSettlementHandlers, continuationPolicy } from './index';
import { createItemPositionModel } from './updates';
import { isExampleFactText } from './results';

class ScriptedEngine implements InferenceEngine {
  readonly info = { backend: 'scripted', modelId: 'scripted' };
  readonly prompts: string[] = [];
  private index = 0;

  constructor(private readonly outputs: (string | Error)[]) {}

  async load(): Promise<void> {}

  async complete(prompt: string): Promise<string> {
    this.prompts.push(prompt);
    // Abort tests need every retry attempt to answer: repeat the last scripted
    // output once the list is exhausted instead of throwing a helper error.
    const output = this.outputs[Math.min(this.index++, this.outputs.length - 1)];
    if (output instanceof Error) throw output;
    if (output == null) throw new Error('scripted engine has no output');
    return output;
  }

  async dispose(): Promise<void> {}
}

function world(options: { a1Achieved?: boolean; farOnly?: boolean } = {}): WorldState {
  const initial: InitialState = {
    engineVersion: 'world-engine-v1',
    schemaVersion: 1,
    worldId: 'w_settlement',
    protagonistId: 'a',
    initialTime: { calendar: 'gregorian', dateTime: '2026-11-09T12:00:00', instantOrdinal: 0 },
    locations: {
      room: { id: 'room', name: '房间', parentLocationId: null, initialAppearance: '一间普通的房间。' },
      far: { id: 'far', name: '远处', parentLocationId: null, initialAppearance: '远处的走廊。' },
    },
    items: {
      tool: { id: 'tool', name: '工具', initialPosition: { containerId: 'room' }, initialAppearance: '一把旧工具。' },
      box: { id: 'box', name: '盒子', initialPosition: { containerId: 'room' }, initialAppearance: '一个木盒。' },
    },
    characters: {
      a: {
        id: 'a', name: '甲', initialPosition: { containerId: 'room' },
        initialAppearance: '穿着外套。', initialPersonality: '谨慎。', initialSanity: 60,
        tasks: {
          a1: { id: 'a1', ownerId: 'a', parentTaskId: null, goal: '拿到工具', status: options.a1Achieved ? 'achieved' : 'pending' },
          a2: { id: 'a2', ownerId: 'a', parentTaskId: null, goal: '已经完成的事', status: 'achieved' },
        },
      },
      b: {
        id: 'b', name: '乙', initialPosition: { containerId: options.farOnly ? 'far' : 'room' },
        initialAppearance: '站在门边。', initialPersonality: '直率。', initialSanity: 55,
        tasks: { b1: { id: 'b1', ownerId: 'b', parentTaskId: null, goal: '协助甲', status: 'pending' } },
      },
      c: {
        id: 'c', name: '丁', initialPosition: { containerId: 'room' },
        initialAppearance: '沉默地坐着。', initialPersonality: '安静。', initialSanity: 70,
        tasks: {},
      },
      off: {
        id: 'off', name: '丙', initialPosition: { containerId: 'far' },
        initialAppearance: '在远处张望。', initialPersonality: '多疑。', initialSanity: 50,
        tasks: { off1: { id: 'off1', ownerId: 'off', parentTaskId: null, goal: '在远处等待', status: 'pending' } },
      },
    },
  };
  return buildInitialState(initial);
}

function resultsInput(state = world()) {
  return {
    groupId: 'g1',
    members: [
      { memberId: 'a', actionText: '甲把工具推向乙。', rollRefs: [{ targetId: 'b', rollId: 'r1', result: 15, eligible: true, admitted: true }] },
      { memberId: 'b', actionText: '乙伸手接住工具。', rollRefs: [] },
    ],
    workingState: state,
  } as unknown as Json;
}

function updatesInput(state = world(), stage?: UpdatesStage, mode: 'group' | 'time_scan' = 'group') {
  return {
    groupId: mode === 'group' ? 'g1' : undefined,
    mode,
    stage,
    results: mode === 'group' ? { a: '甲把工具放进盒子，站在房间门口。', b: '乙留在房间。', off: '丙在远处张望。' } : undefined,
    workingState: state,
  } as unknown as Json;
}

function continuationInput(roundChanges: Json[], roundId = 'r1', headPointId = 'p1') {
  return {
    round: { roundId, trigger: 'automatic', conclusion: null },
    head: { pointId: headPointId },
    workingState: world(),
    roundChanges,
    // The handler no longer infers progress from filled fields; this fixture
    // provides the actual before/after evidence the port would compute.
    roundProgress: roundChanges.length
      ? progressEvidence(true, 'state_changed')
      : progressEvidence(false, 'no_change'),
  } as unknown as Json;
}

function progressEvidence(
  progress: boolean,
  reason: RoundProgressEvidence['reason'] = progress ? 'new_action' : 'no_change',
): RoundProgressEvidence {
  return {
    progress,
    reason,
    stateChanged: reason === 'state_changed',
    timeAdvanced: reason === 'time_advanced',
    newActionCount: reason === 'new_action' ? 1 : 0,
    newSettledFactCount: reason === 'new_settled_fact' ? 1 : 0,
  };
}

// Automatic rounds may only carry a same-scene character other than the
// protagonist: the player owns the protagonist's next action.
const continueProposal = (text = '乙继续向前走。') => JSON.stringify({ candidates: [{ characterId: 'b', text }] });
const continueJudgment = (text = '乙继续向前走。') => JSON.stringify({
  judgments: [{ characterId: 'b', text, likely: true, related: true, reason: '与主角眼前这件事直接相关。' }],
});

describe('common-group results', () => {
  it('treats the results fact placeholder as no result', () => {
    expect(isExampleFactText('〈这一步实际做了什么、谁回应了什么〉')).toBe(true);
    expect(isExampleFactText('唐骁（id=tang）在中央庭院的位置为中央庭院；精神为38。')).toBe(true);
    expect(isExampleFactText('甲把工具推给乙。')).toBe(false);
  });

  it('derives a partial outcome from a partial judgement instead of completed', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '只推进到盒边。' },
        { memberId: 'b', label: 'no_change', reason: '乙没有变化。' },
      ],
      facts: [
        { text: '甲把工具推到盒子边，没有放进去。', memberIds: ['a'] },
        { text: '乙看着甲推工具。', memberIds: ['b'] },
      ],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    const facts = (outcome.evidence.detail as { facts?: { memberIds?: string[]; outcome?: string }[] }).facts ?? [];
    const partial = facts.find((fact) => (fact.memberIds ?? []).includes('a'));
    expect(partial?.outcome).toBe('partial');
  });

  it('carries the structured action into the results prompt and the micro port', async () => {
    const structured = {
      category: 'assist', actorId: 'a', targetIds: ['b'], itemIds: ['tool'],
      destination: { entityId: 'tool', containerId: 'b', slotId: null }, conditions: [],
      subActions: [
        { id: 'sa1', text: '甲把工具递给乙。', category: 'assist', targetIds: ['b'], itemIds: ['tool'], destination: { entityId: 'tool', containerId: 'b', slotId: null }, order: 1, dependsOn: [] },
        { id: 'sa2', text: '甲退到远处。', category: 'move', targetIds: [], itemIds: [], destination: { entityId: 'a', containerId: 'far', slotId: null }, order: 2, dependsOn: ['sa1'] },
      ],
    };
    const requests: unknown[] = [];
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲把工具递给乙。' },
        { memberId: 'b', label: 'no_change', reason: '乙接住工具。' },
      ],
      facts: [
        { text: '甲把工具递给乙。', memberIds: ['a'], actorId: 'a', targetId: 'b', action: '递给', outcome: 'completed' },
        { text: '乙接住工具。', memberIds: ['b'] },
      ],
    })]);
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲把工具递给乙。', rollRefs: [], structured },
        { memberId: 'b', actionText: '乙接住工具。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({
      engine,
      options: { microResults: (request) => { requests.push(request); return null; } },
    }).results('g1', input);
    expect(engine.prompts[0]).toContain('结构：类别=assist');
    expect(engine.prompts[0]).toContain('子动作：sa1');
    const captured = requests[0] as { members: Array<{ memberId: string; structured?: { destination?: { containerId: string } } }> };
    expect(captured.members[0].structured?.destination?.containerId).toBe('b');
    expect(outcome.value).toBeTruthy();
  });

  it('drops an unknown-name success fact after the repairs', async () => {
    const answer = (fact: Record<string, unknown>) => JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲完成了递交。', effects: [] },
        { memberId: 'b', label: 'no_change', reason: '乙没有变化。', effects: [] },
      ],
      facts: [fact],
    });
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲把工具递给阿豹。', rollRefs: [] },
        { memberId: 'b', actionText: '乙在旁边看着。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json;

    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer({ text: '甲把工具递给阿豹。', memberIds: ['a'] })]) })
      .results('g1', input);
    expect(outcome.fallback).toBe(false);
    const detail = outcome.evidence.detail as {
      facts?: { text: string }[];
      droppedFacts?: { reason: string; original: string }[];
    };
    expect((detail.facts ?? []).some((fact) => String(fact.text).includes('阿豹'))).toBe(false);
    expect((detail.droppedFacts ?? []).some((fact) => fact.reason === 'unknown_entity_named')).toBe(true);

    const allowed = await createSettlementHandlers({ engine: new ScriptedEngine([answer({ text: '阿豹不在场，甲没能把工具递出去。', memberIds: ['a'], outcome: 'blocked' })]) })
      .results('g1', input);
    expect(String(allowed.error ?? '')).not.toContain('results_unknown_entity');
  });

  it('does not treat a determiner phrase as an introduced name', async () => {
    // 2026-11-30 unknown-object run: «转向另一件待办» matched the 向+name
    // pattern and aborted the group with results_unknown_entity:另一件.
    const answer = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'no_change', reason: '甲待着。', effects: [] },
        { memberId: 'b', label: 'achieved', reason: '乙转向另一件待办。', effects: [] },
      ],
      facts: [{ text: '乙转向另一件待办。', memberIds: ['b'] }],
    });
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲看着。', rollRefs: [] },
        { memberId: 'b', actionText: '乙先转向另一件待办。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer]) }).results('g1', input);
    expect(outcome.fallback).toBe(false);
    const detail = outcome.evidence.detail as { facts?: { text: string }[] };
    expect((detail.facts ?? []).some((fact) => fact.text.includes('另一件'))).toBe(true);
  });

  it('uses the model blocked judgment for an unknown-name fact instead of failing', async () => {
    const answer = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'blocked', reason: '阿豹不在场，甲未能把工具交出去。', effects: [] },
        { memberId: 'b', label: 'no_change', reason: '乙没有变化。', effects: [] },
      ],
      facts: [
        { text: '甲把工具递给阿豹。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙留在房间。', memberIds: ['b'], actorId: 'b', outcome: 'unaffected' },
      ],
    });
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲把工具递给阿豹。', rollRefs: [] },
        { memberId: 'b', actionText: '乙在旁边看着。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer]) }).results('g1', input);
    expect(String(outcome.error ?? '')).not.toContain('results_unknown_entity');
    const detail = outcome.evidence.detail as { facts?: { text: string; outcome?: string }[] };
    const rewritten = (detail.facts ?? []).find((fact) => String(fact.text).includes('阿豹不在场'));
    expect(rewritten?.outcome).toBe('blocked');
  });

  it('strips a fault adjective the state never had', async () => {
    const answer = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'achieved', reason: '甲收好工具。', effects: [] }],
      facts: [{ text: '甲把故障工具收进背包。', memberIds: ['a'], actorId: 'a', outcome: 'completed' }],
    });
    const input = {
      groupId: 'g1',
      members: [{ memberId: 'a', actionText: '甲把工具收好。', rollRefs: [] }],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer]) }).results('g1', input);
    const detail = outcome.evidence.detail as {
      facts?: { text: string }[];
      sanitizedFacts?: { removed: string[] }[];
    };
    expect((detail.facts ?? []).some((fact) => String(fact.text).includes('故障'))).toBe(false);
    expect((detail.sanitizedFacts ?? []).some((fact) => (fact.removed ?? []).includes('故障'))).toBe(true);
  });

  it('does not treat a verb complement after 跟 as an unknown name', async () => {
    const answer = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'achieved', reason: '甲等了一会儿。', effects: [] }],
      facts: [{ text: '甲等了一会儿，没有动。', memberIds: ['a'], actorId: 'a', outcome: 'completed' }],
    });
    const input = {
      groupId: 'g1',
      members: [{ memberId: 'a', actionText: '甲看看同行的人有没有跟上来。', rollRefs: [] }],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer]) }).results('g1', input);
    expect(outcome.fallback).toBe(false);
    const detail = outcome.evidence.detail as { facts?: { text: string }[] };
    expect((detail.facts ?? []).some((fact) => String(fact.text).includes('等了一会儿'))).toBe(true);
  });

  it('drops an unknown-entity fact when the blocked reason is generic', async () => {
    const answer = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'blocked', reason: '没有这个人/没有这件东西/不在场', effects: [] },
        { memberId: 'b', label: 'no_change', reason: '乙没有变化。', effects: [] },
      ],
      facts: [{ text: '甲把工具递给阿豹。', memberIds: ['a'], actorId: 'a', outcome: 'completed' }],
    });
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲把工具递给阿豹。', rollRefs: [] },
        { memberId: 'b', actionText: '乙在旁边看着。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer]) }).results('g1', input);
    const detail = outcome.evidence.detail as {
      facts?: { text: string }[];
      droppedFacts?: { reason: string }[];
    };
    expect((detail.facts ?? []).some((fact) => String(fact.text).includes('没有这个人'))).toBe(false);
    expect((detail.droppedFacts ?? []).some((fact) => fact.reason === 'unknown_entity_named')).toBe(true);
  });

  it('drops a success fact that drops the unknown name', async () => {
    const answer = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲完成了递交。', effects: [] },
        { memberId: 'b', label: 'no_change', reason: '乙没有变化。', effects: [] },
      ],
      facts: [
        { text: '甲递出了工具。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙留在房间。', memberIds: ['b'], actorId: 'b', outcome: 'unaffected' },
      ],
    });
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲把工具递给阿豹。', rollRefs: [] },
        { memberId: 'b', actionText: '乙在旁边看着。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer]) }).results('g1', input);
    expect(outcome.fallback).toBe(false);
    const detail = outcome.evidence.detail as {
      facts?: { text: string }[];
      droppedFacts?: { reason: string; original: string }[];
    };
    expect((detail.facts ?? []).some((fact) => String(fact.text).includes('递出了工具'))).toBe(false);
    expect((detail.droppedFacts ?? []).some((fact) => fact.reason === 'unknown_entity_no_name')).toBe(true);
  });

  it('uses the blocked judgment when the fact drops the unknown name', async () => {
    const answer = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'blocked', reason: '阿豹不在场，甲未能把工具交出去。', effects: [] },
        { memberId: 'b', label: 'no_change', reason: '乙没有变化。', effects: [] },
      ],
      facts: [
        { text: '甲递出了工具。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙留在房间。', memberIds: ['b'], actorId: 'b', outcome: 'unaffected' },
      ],
    });
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲把工具递给阿豹。', rollRefs: [] },
        { memberId: 'b', actionText: '乙在旁边看着。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer]) }).results('g1', input);
    expect(String(outcome.error ?? '')).not.toContain('results_unknown_entity');
    const detail = outcome.evidence.detail as { facts?: { text: string; outcome?: string }[] };
    const rewritten = (detail.facts ?? []).find((fact) => String(fact.text).includes('阿豹不在场'));
    expect(rewritten?.outcome).toBe('blocked');
  });

  it('drops a rules-reading fact the action never implied', async () => {
    const answer = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲记下了识别带颜色。', effects: [] },
        { memberId: 'b', label: 'no_change', reason: '乙没有变化。', effects: [] },
      ],
      facts: [
        { text: '甲记下了识别带颜色。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '甲看懂了规则牌。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙留在房间。', memberIds: ['b'], actorId: 'b', outcome: 'unaffected' },
      ],
    });
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲停下观察，记下识别带颜色。', rollRefs: [] },
        { memberId: 'b', actionText: '乙在旁边看着。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([answer]) }).results('g1', input);
    const detail = outcome.evidence.detail as {
      facts?: { text: string }[];
      droppedFacts?: { reason: string; original: string }[];
    };
    expect((detail.facts ?? []).some((fact) => String(fact.text).includes('规则'))).toBe(false);
    expect((detail.droppedFacts ?? []).some((fact) => fact.reason === 'unsupported_action')).toBe(true);
  });

  it('attributes shared facts to every member and keeps member facts separate', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '推到了但没交稳。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '接住了。', effects: [] },
      ],
      facts: [
        { text: '甲把工具推向乙，乙伸手接住。', memberIds: ['a', 'b'] },
        { text: '工具落在乙脚边。', memberIds: ['b'] },
      ],
    })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    expect(outcome.value!.a).toContain('乙伸手接住');
    expect(outcome.value!.b).toContain('乙伸手接住');
    expect(outcome.value!.b).toContain('工具落在乙脚边');
    expect(outcome.fallback).toBe(false);
    const detail = outcome.evidence.detail as { memberFactCoverage: { memberId: string; factCount: number }[] };
    expect(detail.memberFactCoverage).toEqual([
      { memberId: 'a', factCount: 1 },
      { memberId: 'b', factCount: 2 },
    ]);
  });

  it('reattributes a final-attempt fact to the member its sentence names', async () => {
    const answer = {
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲推了工具。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '乙站在原处。', effects: [] },
      ],
      facts: [{ text: '乙站在原地没有动。', memberIds: ['a'] }],
    };
    const engine = new ScriptedEngine([JSON.stringify(answer), JSON.stringify(answer), JSON.stringify(answer)]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    const detail = outcome.evidence.detail as { facts: { memberIds: string[]; text: string }[]; missingFactMembers: string[] };
    expect(detail.facts).toHaveLength(1);
    expect(detail.facts[0]).toMatchObject({ memberIds: ['b'], text: '乙站在原地没有动。' });
    expect(detail.missingFactMembers).toEqual(['a']);
  });

  it('narrows a shared fact to the single member its sentence names', async () => {
    const answer = {
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲推了工具。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '乙站着没动。', effects: [] },
      ],
      facts: [
        { text: '甲把工具推向乙。', memberIds: ['a'] },
        { text: '乙站在原地没有动。', memberIds: ['a', 'b'] },
      ],
    };
    const engine = new ScriptedEngine([JSON.stringify(answer)]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    const detail = outcome.evidence.detail as { facts: { memberIds: string[]; text: string }[] };
    const shared = detail.facts.find((fact) => fact.text.includes('站在原地'));
    expect(shared?.memberIds).toEqual(['b']);
  });

  it('drops a fact that puts a band on a character whose appearance says none', async () => {
    const state = world();
    state.initial.characters.a.initialAppearance = '右手还空着，身上没有红蓝识别带。';
    const answer = {
      judgments: [
        { memberId: 'a', label: 'partial', reason: '推到了门边。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '接住了。', effects: [] },
      ],
      facts: [
        { text: '甲的红色识别带微微发烫。', memberIds: ['a'] },
        { text: '乙伸手接住工具。', memberIds: ['b'] },
      ],
    };
    const engine = new ScriptedEngine([JSON.stringify(answer), JSON.stringify(answer), JSON.stringify(answer)]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput(state));
    expect(outcome.value).not.toBeNull();
    const detail = outcome.evidence.detail as { facts: { text: string }[]; droppedFacts: { reason: string }[] };
    expect(detail.facts.some((fact) => fact.text.includes('识别带'))).toBe(false);
    expect(detail.droppedFacts.some((row) => row.reason === 'contradicts_appearance')).toBe(true);
  });

  it('drops a fact that closes a door the location says is open', async () => {
    const state = world();
    state.initial.locations.room.initialAppearance = '房间的门敞开着，通向走廊。';
    const answer = {
      judgments: [
        { memberId: 'a', label: 'partial', reason: '推到了门边。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '接住了。', effects: [] },
      ],
      facts: [
        { text: '甲看了一眼紧闭的门。', memberIds: ['a'] },
        { text: '乙伸手接住工具。', memberIds: ['b'] },
      ],
    };
    const engine = new ScriptedEngine([JSON.stringify(answer), JSON.stringify(answer), JSON.stringify(answer)]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput(state));
    expect(outcome.value).not.toBeNull();
    const detail = outcome.evidence.detail as { facts: { text: string }[]; droppedFacts: { reason: string }[] };
    expect(detail.facts.some((fact) => fact.text.includes('紧闭'))).toBe(false);
    expect(detail.droppedFacts.some((row) => row.reason === 'contradicts_appearance')).toBe(true);
  });

  it('keeps the structured result fields of a committed fact', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲把工具推过去。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '乙接住。', effects: [] },
      ],
      facts: [
        { text: '甲把工具推向乙，乙伸手接住。', memberIds: ['a', 'b'], actorId: 'a', targetId: 'b', action: '把工具推向乙', outcome: 'completed' },
        { text: '工具落在乙脚边。', memberIds: ['b'], actorId: 'b', outcome: 'completed' },
      ],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    const facts = (outcome.evidence.detail as { facts: { actorId: string; targetId?: string; action?: string; outcome: string; actorSource: string; outcomeSource: string }[] }).facts;
    expect(facts[0]).toMatchObject({ actorId: 'a', targetId: 'b', action: '把工具推向乙', outcome: 'completed', actorSource: 'model', outcomeSource: 'model' });
    expect(facts[1]).toMatchObject({ actorId: 'b', outcome: 'completed' });
    expect(facts[1].targetId).toBeUndefined();
    // An actor whose judgement row the model omitted is marked implicit: its
    // derived outcome is not a direction claim, so 02/06 only trust the text.
    const implicitEngine = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'b', label: 'achieved', reason: '乙接住。', effects: [] }],
      facts: [
        { text: '甲把工具推向乙，乙伸手接住。', memberIds: ['a', 'b'] },
        { text: '工具落在乙脚边。', memberIds: ['b'] },
      ],
    })]);
    const implicitOutcome = await createSettlementHandlers({ engine: implicitEngine }).results('g1', resultsInput());
    const implicitFacts = (implicitOutcome.evidence.detail as { facts: { actorId: string; implicit?: true }[] }).facts;
    expect(implicitFacts.find((fact) => fact.actorId === 'a')?.implicit).toBe(true);
    expect(implicitFacts.find((fact) => fact.actorId === 'b')?.implicit).toBeUndefined();
    // The prompt teaches the fields so the model can answer them.
    expect(engine.prompts[0]).toContain('actorId=执行者（本组成员）');
    expect(engine.prompts[0]).toContain('"outcome":"completed"');
  });

  it('accepts an old answer without structured fields and derives them from the judgement', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'not_achieved', reason: '甲没推动。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '乙没动。', effects: [] },
      ],
      facts: [
        { text: '甲推了工具，工具没有离开原地。', memberIds: ['a'] },
        { text: '乙留在房间。', memberIds: ['b'] },
      ],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    const facts = (outcome.evidence.detail as { facts: { actorId: string; outcome: string; actorSource: string; outcomeSource: string }[] }).facts;
    expect(facts[0]).toMatchObject({ actorId: 'a', outcome: 'failed', actorSource: 'derived', outcomeSource: 'derived' });
    expect(facts[1]).toMatchObject({ actorId: 'b', outcome: 'unaffected' });
  });

  it('re-derives a contradictory outcome instead of killing the point, and still rejects protocol errors', async () => {
    // A direction word is repaired from the model's own judgement; the fact text
    // — what the six stages and next-turn knowledge read — is kept.
    const contradicting = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'not_achieved', reason: '甲没推动。', effects: [{ targetId: 'b', reacted: true }] }],
      facts: [
        { text: '甲推了工具。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙站在原地。', memberIds: ['b'], actorId: 'b', outcome: 'unaffected' },
      ],
    });
    const engine = new ScriptedEngine([contradicting]);
    const adjusted = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(adjusted.value).not.toBeNull();
    const adjustedDetail = adjusted.evidence.detail as {
      facts: { outcome: string; outcomeSource: string }[];
      outcomeAdjusted: { why: string; written: string; derived: string }[];
    };
    expect(adjustedDetail.facts[0]).toMatchObject({ outcome: 'failed', outcomeSource: 'derived' });
    expect(adjustedDetail.outcomeAdjusted[0]).toMatchObject({ why: 'judgement_direction', written: 'completed', derived: 'failed' });

    const achievedBlocked = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'achieved', reason: '甲推动。', effects: [{ targetId: 'b', reacted: true }] }],
      facts: [
        { text: '甲推了工具。', memberIds: ['a'], actorId: 'a', outcome: 'blocked' },
        { text: '乙站在原地。', memberIds: ['b'], actorId: 'b', outcome: 'unaffected' },
      ],
    });
    const achievedEngine = new ScriptedEngine([achievedBlocked]);
    const achievedOutcome = await createSettlementHandlers({ engine: achievedEngine }).results('g1', resultsInput());
    expect(achievedOutcome.value).not.toBeNull();
    expect((achievedOutcome.evidence.detail as { facts: { outcome: string }[] }).facts[0].outcome).toBe('completed');

    const foreign = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'achieved', reason: '甲推动。', effects: [{ targetId: 'b', reacted: true }] }],
      facts: [{ text: '甲推了工具。', memberIds: ['a'], actorId: 'off', outcome: 'completed' }],
    });
    const foreignEngine = new ScriptedEngine([foreign, foreign]);
    const foreignOutcome = await createSettlementHandlers({ engine: foreignEngine }).results('g1', resultsInput());
    expect(foreignOutcome.value).toBeNull();
    expect(foreignOutcome.error).toContain('is not a group member');

    const goalAction = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'achieved', reason: '甲推动。', effects: [{ targetId: 'b', reacted: true }] }],
      facts: [{ text: '甲推了工具。', memberIds: ['a'], actorId: 'a', action: '完成参赛选择任务', outcome: 'completed' }],
    });
    const goalEngine = new ScriptedEngine([goalAction, goalAction]);
    const goalOutcome = await createSettlementHandlers({ engine: goalEngine }).results('g1', resultsInput());
    expect(goalOutcome.value).toBeNull();
    expect(goalOutcome.error).toContain('not what the actor did');

    // A task word inside a real action is not a task claim.
    const taskWord = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲拿起任务单。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '乙接过单子。', effects: [] },
      ],
      facts: [
        { text: '甲拿起任务单，走到乙面前。', memberIds: ['a'], actorId: 'a', action: '拿起任务单', outcome: 'completed' },
        { text: '乙接过单子。', memberIds: ['b'], actorId: 'b', outcome: 'completed' },
      ],
    });
    const taskWordEngine = new ScriptedEngine([taskWord]);
    const taskWordOutcome = await createSettlementHandlers({ engine: taskWordEngine }).results('g1', resultsInput());
    expect(taskWordOutcome.value).not.toBeNull();
  });

  it('derives the declared target from the sentence when targetId is omitted', async () => {
    // bed9 turn 2: 路明非问诺诺… with a frozen lu→nono roll but no targetId.
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲问了乙。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '乙回答。', effects: [] },
      ],
      facts: [
        { text: '甲问乙红蓝两方现在在哪，乙摇头说不知道', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙摇头说不清楚局势', memberIds: ['b'], actorId: 'b', outcome: 'completed' },
      ],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '我问乙现在的局势。', rollRefs: [{ targetId: 'b', rollId: 'r1', result: 12, eligible: true, admitted: true }] },
        { memberId: 'b', actionText: '乙回答。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json);
    expect(outcome.value).not.toBeNull();
    const facts = (outcome.evidence.detail as { facts: { actorId: string; targetId?: string; targetSource?: string }[] }).facts;
    const asked = facts.find((fact) => fact.actorId === 'a');
    expect(asked?.targetId).toBe('b');
    expect(asked?.targetSource).toBe('derived');
    // The other member's sentence names no declared target -> no invented one.
    const answered = facts.find((fact) => fact.actorId === 'b');
    expect(answered?.targetId).toBeUndefined();
  });

  it('reattributes a target-response fact to the acting member', async () => {
    const answer = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'partial', reason: '甲问乙，乙没有回答。', effects: [] }],
      facts: [{ text: '乙没有回答。', memberIds: ['a'], actorId: 'a', outcome: 'partial' }],
    });
    const engine = new ScriptedEngine([answer, answer]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', {
      groupId: 'g1',
      members: [{ memberId: 'a', actionText: '我问乙现在的局势。', rollRefs: [] }],
      workingState: world(),
    } as unknown as Json);
    expect(outcome.error).toBeUndefined();
    expect(outcome.value).not.toBeNull();
    expect((outcome.value as Record<string, string>).a).toContain('没有回答');
    const facts = (outcome.evidence.detail as { facts: { actorId: string; targetId?: string }[] }).facts;
    expect(facts[0]).toMatchObject({ actorId: 'a', targetId: 'b' });
  });

  it('rejects the prompt example copied as a fact, then settles without inventing one', async () => {
    // 10turn turn 4 (2026-11-11T0928-94ef): the accepted group_72 answer was
    // «秦越做了什么/看到什么» — the example row from the results prompt.
    const placeholder = JSON.stringify({
      judgments: [{ memberId: 'b', label: 'partial', reason: '无判定。' }],
      facts: [{ text: '乙做了什么/看到什么', memberIds: ['b'], actorId: 'b', outcome: 'completed' }],
    });
    const real = JSON.stringify({
      judgments: [{ memberId: 'b', label: 'partial', reason: '乙接住了工具。' }],
      facts: [{ text: '乙接住了工具。', memberIds: ['b'], actorId: 'b', outcome: 'completed' }],
    });
    const repaired = new ScriptedEngine([placeholder, real]);
    const outcome = await createSettlementHandlers({ engine: repaired }).results('g1', {
      groupId: 'g1', members: [{ memberId: 'b', actionText: '乙接住工具。', rollRefs: [] }], workingState: world(),
    } as unknown as Json);
    expect(outcome.value!.b).toContain('乙接住了工具');
    expect(outcome.evidence.calls[0]?.error).toContain('format example');

    // On the last attempt the template is dropped, not settled and not fatal.
    const alwaysPlaceholder = new ScriptedEngine([placeholder, placeholder, placeholder]);
    const settled = await createSettlementHandlers({ engine: alwaysPlaceholder }).results('g1', {
      groupId: 'g1', members: [{ memberId: 'b', actionText: '乙接住工具。', rollRefs: [] }], workingState: world(),
    } as unknown as Json);
    expect(settled.value).not.toBeNull();
    const detail = settled.evidence.detail as { droppedFacts: { reason: string }[] };
    expect(detail.droppedFacts[0].reason).toBe('no_result_text');
  });

  it('stops an automatic action that was already accepted in an earlier turn', async () => {
    // 10turn: turns 8, 9 and 10 each proposed «在器材棚内寻找并确认可用的护目镜与
    // 演习装备» in a new submission. Every reset cleared the consumed set, so the
    // same beat ran again and again while the world did not move.
    const { ContinuationPolicy } = await import('./continuation');
    const policy = new ContinuationPolicy();
    const accepted = [{ characterId: 'b', text: '在器材棚内寻找并确认可用的护目镜。' }];
    const evidence = (digest: string) => ({
      progress: true, reason: 'new_settled_fact' as const, stateChanged: false, timeAdvanced: true,
      newActionCount: 1, newSettledFactCount: 1, worldDigest: digest,
    });
    expect(policy.observe([], accepted, evidence('digest-a'), 'automatic').allow).toBe(true);
    policy.reset();
    // Same world (clock aside): the proposal is a repeat.
    const repeat = policy.observe([], accepted, evidence('digest-a'), 'automatic');
    expect(repeat.allow).toBe(false);
    expect(repeat.reason).toBe('repeated_candidate');
    // The world moved: the same action is new again.
    policy.reset();
    expect(policy.observe([], accepted, evidence('digest-b'), 'automatic').allow).toBe(true);
  });

  it('asks for the walk to be recorded when the fact names a place, and only once', async () => {
    // Real 0.6B: "路明非…走进演习观察席" came back as {"changes":[]} (or with his
    // old container copied from the example), so the player's walk was dropped.
    // The first answer must record it; a second miss is kept and reported.
    const walk = JSON.stringify({ changes: [] });
    const moved = JSON.stringify({ changes: [{ entityId: 'a', containerId: 'far', slotId: null, relativeTo: null }] });
    const engine = new ScriptedEngine([
      walk,
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [], subtasks: [] }),
      JSON.stringify({ subtasks: [] }),
    ]);
    await createSettlementHandlers({ engine }).updates('g1', {
      groupId: 'g1', mode: 'group',
      results: { a: '甲退到远处，把门关上。', b: '乙留在房间。' },
      workingState: world(),
    } as unknown as Json);
    expect(engine.prompts[1]).toContain('甲退到远处');
    expect(engine.prompts[1]).toContain('far');

    const second = new ScriptedEngine([walk, walk, walk, JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [], subtasks: [] }), JSON.stringify({ subtasks: [] })]);
    const outcome = await createSettlementHandlers({ engine: second }).updates('g1', {
      groupId: 'g1', mode: 'group',
      results: { a: '甲退到远处，把门关上。', b: '乙留在房间。' },
      workingState: world(),
    } as unknown as Json);
    const stages = (outcome.evidence.detail as { stages?: { stage: string; missingMoves?: unknown[] }[] }).stages ?? [];
    expect(stages.find((row) => row.stage === 'position')?.missingMoves).toEqual([
      { factId: 'f1', entityId: 'a', locationId: 'far' },
    ]);

    // A fact that describes somebody else walking must not move its own member.
    const other = new ScriptedEngine([walk, JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [], subtasks: [] }), JSON.stringify({ subtasks: [] })]);
    await createSettlementHandlers({ engine: other }).updates('g1', {
      groupId: 'g1', mode: 'group',
      results: { a: '乙走进远处，甲留在原地。', b: '乙点头。' },
      workingState: world(),
    } as unknown as Json);
    expect(other.prompts.filter((prompt) => prompt.includes('位置结算器')).length).toBe(1);
  });

  it('does not print a visible character’s pending task goal in the proposal prompt', async () => {
    // Real 0.6B, both measured cases: the only concrete sentence on the page was
    // nono's pending goal ("让红方的旗台行动有可执行的掩护…"), the model copied it
    // as the follow-up, and the policy had to stop the chain as
    // abstract_task_goal — every turn ended after its first automatic round.
    const engine = new ScriptedEngine([JSON.stringify({ candidates: [] })]);
    await createSettlementHandlers({ engine }).continuation('round_1', continuationInput([]));
    const prompt = engine.prompts[0];
    expect(prompt).not.toContain('待办=');
    expect(prompt).not.toContain('任务=');
    expect(prompt).toMatch(/同地点人物：/u);
  });

  it('never shows a literal placeholder id in the continuation format example', async () => {
    // 35ad turn 3: nobody else in the room, the example said characterId
    // "人物id", the model copied it four times and the fatal placeholder check
    // ended the chain after two calls.
    const empty = new ScriptedEngine([JSON.stringify({ candidates: [] })]);
    // a is alone in the room: b, c and off are all elsewhere.
    const lonely = world({ farOnly: true });
    lonely.characters.c!.position = { containerId: 'far' } as typeof lonely.characters.c.position;
    await createSettlementHandlers({ engine: empty }).continuation('round_1', {
      round: { roundId: 'round_1', trigger: 'automatic', conclusion: null },
      head: { pointId: 'p1' },
      workingState: lonely,
      roundChanges: [],
      roundProgress: progressEvidence(false, 'no_change'),
    } as unknown as Json);
    const lonelyPrompt = empty.prompts[0];
    expect(lonelyPrompt).not.toContain('人物id');
    expect(lonelyPrompt).toContain('同地点没有其他人物');

    // With someone present the example uses that character's real id.
    const present = new ScriptedEngine([JSON.stringify({ candidates: [] })]);
    await createSettlementHandlers({ engine: present }).continuation('round_1', continuationInput([]));
    expect(present.prompts[0]).not.toContain('人物id');
    expect(present.prompts[0]).toMatch(/characterId":"(?:b|off)"/u);
  });

  it('re-derives an outcome that contradicts the model’s own reason', async () => {
    // bed9 turn 2 answered “…未被阻止” with outcome blocked.
    const raw = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'not_achieved', reason: '甲的行动未成功完成目标，因此未被阻止。', effects: [{ targetId: 'b', reacted: true }] }],
      facts: [
        { text: '甲问乙局势，乙摇头说不知道', memberIds: ['a'], actorId: 'a', outcome: 'blocked' },
        { text: '乙站在原地。', memberIds: ['b'], actorId: 'b', outcome: 'unaffected' },
      ],
    });
    const engine = new ScriptedEngine([raw]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    const detail = outcome.evidence.detail as { outcomeAdjusted: { why: string; derived: string }[]; facts: { outcome: string; outcomeSource: string }[] };
    expect(detail.facts[0]).toMatchObject({ outcome: 'failed', outcomeSource: 'derived' });
    expect(detail.outcomeAdjusted[0]).toMatchObject({ why: 'reason_says_not_blocked', derived: 'failed' });
  });

  it('keeps a negative action result instead of stripping the negation as a task claim', async () => {
    // The old list stripped the bare phrase 未能完成, turning “未能完成翻越，落回
    // 巷口” into “翻越，落回巷口” — a reversed result. Only task/goal wording may
    // be stripped now.
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'a', label: 'not_achieved', reason: '甲没翻过去。', effects: [] }],
      facts: [{ text: '甲未能完成翻越，落回巷口。', memberIds: ['a'], actorId: 'a', outcome: 'failed' }],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', {
      groupId: 'g1',
      members: [{ memberId: 'a', actionText: '我翻墙过去。', rollRefs: [] }],
      workingState: world(),
    } as unknown as Json);
    expect(outcome.value).not.toBeNull();
    expect(outcome.value!.a).toContain('未能完成翻越');
    expect(outcome.value!.a).toContain('落回巷口');
    // A task/goal claim is still not an action result.
    const taskEngine = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'a', label: 'not_achieved', reason: '甲没完成。', effects: [] }],
      facts: [{ text: '甲未能完成任务。', memberIds: ['a'], actorId: 'a', outcome: 'failed' }],
    })]);
    const taskOutcome = await createSettlementHandlers({ engine: taskEngine }).results('g1', {
      groupId: 'g1',
      members: [{ memberId: 'a', actionText: '我翻墙过去。', rollRefs: [] }],
      workingState: world(),
    } as unknown as Json);
    // Repaired twice, then accepted with the empty fact dropped and recorded:
    // the task claim never becomes a result, and the point still settles.
    expect(taskOutcome.value).not.toBeNull();
    expect((taskOutcome.evidence.detail as { droppedFacts: { reason: string }[] }).droppedFacts[0].reason).toBe('no_result_text');
  });

  it('drops the tail of a mechanics clause so a judgement explanation cannot become a fact', async () => {
    // 3turn aa30 turn 2's second answer: 路明非的骰点未被触发，因此未被接纳。
    // Removing only the dice clause left 因此未被接纳 as if it were a result.
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'a', label: 'not_achieved', reason: '甲没被接纳。', effects: [] }],
      facts: [{ text: '甲的骰点未被触发，因此未被接纳。', memberIds: ['a'], actorId: 'a', outcome: 'failed' }],
    }), JSON.stringify({
      judgments: [{ memberId: 'a', label: 'not_achieved', reason: '甲没翻过去。', effects: [] }],
      facts: [{ text: '甲被拦在墙下，没有翻过去。', memberIds: ['a'], actorId: 'a', outcome: 'failed' }],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', {
      groupId: 'g1',
      members: [{ memberId: 'a', actionText: '我翻墙过去。', rollRefs: [] }],
      workingState: world(),
    } as unknown as Json);
    // First answer is a pure mechanics tail and is rejected; the repair writes
    // an actual visible result and is accepted.
    expect(outcome.evidence.calls).toHaveLength(2);
    expect(outcome.evidence.calls[0]?.error).toContain('no action result left');
    expect(outcome.value!.a).toContain('没有翻过去');
  });

  it('keeps a negative blocked result instead of stripping it as a mechanic', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'a', label: 'blocked', reason: '甲被拦住。', effects: [] }],
      facts: [{ text: '甲被拦在巷口，没有走进服务巷。', memberIds: ['a'], actorId: 'a', outcome: 'blocked' }],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', {
      groupId: 'g1',
      members: [{ memberId: 'a', actionText: '我走进服务巷。', rollRefs: [] }],
      workingState: world(),
    } as unknown as Json);
    expect(outcome.value).not.toBeNull();
    expect(outcome.value!.a).toContain('没有走进服务巷');
    const facts = (outcome.evidence.detail as { facts: { outcome: string }[] }).facts;
    expect(facts[0].outcome).toBe('blocked');
  });

  it('builds the format example with one row per member and repairs the missing member by name', async () => {
    // 9623 turn 2 (lu+nono question group) wrote exactly one judgement row per
    // attempt, because the example showed exactly one row.
    const firstAttempt = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'partial', reason: '甲问了乙。', effects: [{ targetId: 'b', reacted: true }] }],
      facts: [{ text: '甲问乙红蓝两方现在在哪。', memberIds: ['a'] }],
    });
    const repaired = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲问了乙。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '乙回答不知道。', effects: [{ targetId: 'a', reacted: true }] },
      ],
      facts: [
        { text: '甲问乙红蓝两方现在在哪。', memberIds: ['a'] },
        { text: '乙摇头说不知道。', memberIds: ['b'] },
      ],
    });
    const engine = new ScriptedEngine([firstAttempt, repaired]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '我问乙现在的局势。', rollRefs: [{ targetId: 'b', rollId: 'r1', result: 12, eligible: true, admitted: true }] },
        { memberId: 'b', actionText: '乙回答。', rollRefs: [{ targetId: 'a', rollId: 'r2', result: 9, eligible: true, admitted: true }] },
      ],
      workingState: world(),
    } as unknown as Json);
    expect(outcome.value).not.toBeNull();
    expect(outcome.evidence.calls).toHaveLength(2);
    const prompt = engine.prompts[0];
    // Both members appear as rows and as facts in the format example.
    expect(prompt).toContain('"memberId":"a"');
    expect(prompt).toContain('"memberId":"b"');
    expect(prompt).toContain('judgments 和 facts 都要每人一条');
    const feedback = outcome.evidence.calls[1]?.prompt ?? '';
    expect(feedback).toContain('no fact attributed to b');
    expect(feedback).toContain('我问乙现在的局势。');
  });

  it('shows a dialogue-group example so a question is not answered with a judgement reason', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲问乙。', effects: [] },
        { memberId: 'b', label: 'achieved', reason: '乙回答。', effects: [] },
      ],
      facts: [
        { text: '甲问乙红蓝两方现在在哪，乙摇头说不知道。', memberIds: ['a', 'b'] },
      ],
    })]);
    await createSettlementHandlers({ engine }).results('g1', {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '我问乙现在的局势。', rollRefs: [] },
        { memberId: 'b', actionText: '乙回答问题。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json);
    const prompt = engine.prompts[0];
    // 3turn 9623 group_29 copied the judgement reason as its fact; a walk/read
    // example alone does not teach a question group what its result looks like.
    // The rule must still say what a question's result looks like, but as a
    // rule, not as a sentence: the 0.6B copied the worked example verbatim onto
    // unrelated actions (6042 turns 2-3), so no concrete fact sentence stays in
    // the prompt.
    expect(prompt).toContain('问话就写谁问了谁、对方答了什么或没答');
    // 73f3 kept the read but dropped the walk from the result.
    expect(prompt).toContain('行动里有走/进入就先写走到哪');
    expect(prompt).not.toContain('诺诺摇头说不知道');
    expect(prompt).not.toContain('走到服务巷');
    expect(prompt).not.toContain('待办=');
  });

  it('drops a fact that repeats the old worked example instead of settling it', async () => {
    // 6042 turn 3: the player said «我决定先不站队，就在你这儿…», and the fact
    // came back as the prompt's own example sentence about asking nono where
    // the two sides are — word for word. The six stages then moved qin on it.
    const raw = JSON.stringify({
      judgments: [{ memberId: 'a', label: 'achieved', reason: '甲回答。' }],
      facts: [{ text: '路明非问诺诺红蓝两方现在在哪，诺诺摇头说不知道。', memberIds: ['a'], actorId: 'a', outcome: 'completed' }],
    });
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([raw, raw, raw]) })
      .results('g1', {
        groupId: 'g1',
        members: [{ memberId: 'a', actionText: '我决定先不站队。', rollRefs: [] }],
        workingState: world(),
      } as unknown as Json);
    const detail = outcome.evidence.detail as { droppedFacts: { reason: string }[]; facts: unknown[] };
    expect(detail.droppedFacts[0]).toMatchObject({ reason: 'no_result_text' });
    expect(detail.facts).toEqual([]);
    expect(outcome.value?.a ?? '').toBe('');
  });

  it('keeps a member negative result whose subject a mechanics clause carried away', async () => {
    // 21c3 / 415c x2 / e9a5 (one-legal-turn): nono's reaction group answered
    // «诺诺未成功触发骰点，路明非未被阻止或反应». The mechanics clause took
    // 诺诺 with it; the remaining sentence is about 路明非, so the fact was
    // dropped as "another character's explanation" and nono's failed attempt
    // disappeared from settlement. The subject is restored from the model's own
    // sentence (未成功 comes from it), so the negative result survives.
    const raw = JSON.stringify({
      judgments: [{ memberId: 'b', label: 'not_achieved', reason: '甲的骰点未被触发。', effects: [{ targetId: 'a', reacted: false }] }],
      facts: [{ text: '乙未成功触发骰点，甲未被阻止或反应。', memberIds: ['b'] }],
    });
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([raw]) }).results('group_12', {
      groupId: 'group_12',
      members: [{ memberId: 'b', actionText: '乙掀开甲的袖口', rollRefs: [{ targetId: 'a', rollId: 'r1', result: 12, eligible: true, admitted: false }] }],
      workingState: world(),
    } as unknown as Json);
    const detail = outcome.evidence.detail as {
      facts: { text: string; actorId: string; targetId?: string; outcome: string }[];
      droppedFacts: { reason: string }[];
      subjectRestored: { original: string; restored: string; memberId: string }[];
    };
    expect(detail.droppedFacts ?? []).toEqual([]);
    expect(detail.subjectRestored[0]).toMatchObject({ memberId: 'b' });
    expect(detail.subjectRestored[0].restored).toContain('未成功');
    expect(detail.facts[0]).toMatchObject({ actorId: 'b', targetId: 'a', outcome: 'failed' });
    expect(outcome.value?.b ?? '').toContain('未成功');
  });

  it('still drops a fact whose only subject is the other character', async () => {
    // The 11a7/448e/5810 class: the same group answered «路明非未被掀开袖口，未看到
    // 规则牌，骰点未落地，且未被阻止。» — 诺诺 is not in that sentence at all, so
    // it is the judgement's explanation of 路明非's action, which another group
    // already settled. Restoring a subject there would invent one.
    const raw = JSON.stringify({
      judgments: [{ memberId: 'b', label: 'not_achieved', reason: '甲的骰点未被触发。', effects: [{ targetId: 'a', reacted: false }] }],
      facts: [{ text: '甲未被掀开袖口，未看到规则牌，骰点未落地，且未被阻止。', memberIds: ['b'] }],
    });
    const outcome = await createSettlementHandlers({ engine: new ScriptedEngine([raw]) }).results('group_12', {
      groupId: 'group_12',
      members: [{ memberId: 'b', actionText: '乙掀开甲的袖口', rollRefs: [{ targetId: 'a', rollId: 'r1', result: 12, eligible: true, admitted: false }] }],
      workingState: world(),
    } as unknown as Json);
    const detail = outcome.evidence.detail as { facts: unknown[]; droppedFacts: { reason: string }[]; subjectRestored?: unknown[] };
    expect(detail.facts).toEqual([]);
    expect(detail.droppedFacts[0]).toMatchObject({ reason: 'explains_another_character' });
    expect(detail.subjectRestored ?? []).toEqual([]);
  });

  it('asks for achieved-only task answers and defaults the rest to unchanged', async () => {
    // 171 recorded task-stage answers (532 updates answers, 44 evidence files)
    // named every character under `unchanged` and never achieved a task: the
    // roster skeleton was copied. Under the 'achieved' contract the model names
    // only what changed, and the program applies unchanged to the rest.
    const engine = new ScriptedEngine([
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      // The verifier is a second model call: the cited fact must satisfy the goal.
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true, tasksContract: 'achieved' } }).updates('group_1#tasks', {
      groupId: 'group_1', mode: 'group', stage: 'tasks', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具拿到手，放进自己的口袋。', b: '' }, workingState: world(),
    } as unknown as Json);
    const prompt = engine.prompts[0];
    expect(prompt).toContain('没有变化的人物不要写');
    expect(prompt).not.toContain('"unchanged":[');
    expect(prompt).toContain('"achieved":[{"characterId":"a"');
    // The model asserted one change and said nothing about the other owner; the
    // reader must apply unchanged instead of failing coverage, and record it.
    const detail = outcome.evidence.detail as {
      stageDetail?: {
        newlyAchievedTaskIds?: string[];
        taskScope?: { defaultedUnchanged?: string[]; supports?: { taskId: string }[]; verifier?: { satisfied: string }[] };
      };
    };
    expect(detail.stageDetail?.newlyAchievedTaskIds).toEqual(['a1']);
    expect(detail.stageDetail?.taskScope?.supports?.map((row) => row.taskId)).toEqual(['a1']);
    expect(detail.stageDetail?.taskScope?.verifier?.[0]?.satisfied).toBe('yes');
    expect(detail.stageDetail?.taskScope?.defaultedUnchanged ?? []).toContain('b');
  });

  it('micro-only results returns a conservative no-change answer without an engine call', async () => {
    const engine = new ScriptedEngine([]);
    const outcome = await createSettlementHandlers({ engine, options: { microOnly: true } }).results('group_micro_only', {
      groupId: 'group_micro_only',
      members: [{ memberId: 'a', actionText: '甲把工具拿到手。', rollRefs: [{ targetId: 'a', rollId: 'r1', result: 10, eligible: true, admitted: true }] }],
      workingState: world(),
    } as unknown as Json);
    expect(engine.prompts).toHaveLength(0);
    expect(outcome.value?.a).toContain('没有变化');
  });

  it('micro-only updates does not call the engine for tasks/personality/sanity', async () => {
    const engine = new ScriptedEngine([]);
    const outcome = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('group_1#tasks', {
      groupId: 'group_1', mode: 'group', stage: 'tasks', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具拿到手（达到目的）。' }, workingState: world(),
    } as unknown as Json);
    expect(engine.prompts).toHaveLength(0);
    const detail = outcome.evidence.detail as { stageDetail?: { skipped?: string } };
    expect(detail.stageDetail?.skipped).toBe('micro_only_no_change');
  });

  it('micro-only sanity does not move on an ordinary failed outcome', async () => {
    const engine = new ScriptedEngine([]);
    const state = world();
    const outcome = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('group_1#sanity', {
      groupId: 'group_1', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具拿到手（没有成功）。' }, workingState: state,
    } as unknown as Json);
    expect(engine.prompts).toHaveLength(0);
    const call = outcome.value as UpdatesCall;
    expect(call.stage).toBe('sanity');
    expect(call.changes.a?.sanitySet).toBeUndefined();
    // A failure inside an expected danger is a real event: -1 (S37).
    const danger = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('group_2#sanity', {
      groupId: 'group_2', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲冲进交火区（没有成功）。' }, workingState: state,
    } as unknown as Json);
    expect((danger.value as UpdatesCall).changes.a?.sanitySet).toBe(Math.max(0, state.characters.a.sanity - 1));
  });

  it('micro-only sanity ignores an ordinary partial result', async () => {
    const engine = new ScriptedEngine([]);
    const state = world();
    const outcome = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('group_partial#sanity', {
      groupId: 'group_partial', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具拿到手（只完成一部分）。' }, workingState: state,
    } as unknown as Json);
    expect((outcome.value as UpdatesCall).changes.a?.sanitySet).toBeUndefined();
    const danger = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('group_partial2#sanity', {
      groupId: 'group_partial2', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲冲进交火区（只完成一部分）。' }, workingState: world(),
    } as unknown as Json);
    expect((danger.value as UpdatesCall).changes.a?.sanitySet).toBe(Math.max(0, state.characters.a.sanity - 1));
  });

  it('micro-only sanity rises on relief, not on routine care, and clamps at 100', async () => {
    const engine = new ScriptedEngine([]);
    const state = world();
    const before = state.characters.a.sanity;
    const care = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('care#sanity', {
      groupId: 'care', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲扶起乙并包扎（达到目的）。' }, workingState: state,
    } as unknown as Json);
    expect((care.value as UpdatesCall).changes.a?.sanitySet).toBeUndefined();
    const lifted = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('group_1#sanity', {
      groupId: 'group_1', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲把乙从火场里背出来，两人脱险（达到目的）。' }, workingState: state,
    } as unknown as Json);
    expect((lifted.value as UpdatesCall).changes.a?.sanitySet).toBe(Math.min(100, before + 3));
    const full = world();
    full.characters.a.sanity = 98;
    const capped = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('group_2#sanity', {
      groupId: 'group_2', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲把乙从火场里背出来，两人脱险（达到目的）。' }, workingState: full,
    } as unknown as Json);
    expect((capped.value as UpdatesCall).changes.a?.sanitySet).toBe(100);
  });

  it('micro-only sanity scales with severity and appraisal', async () => {
    const engine = new ScriptedEngine([]);
    const state = world();
    const before = state.characters.a.sanity;
    const sudden = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('sudden#sanity', {
      groupId: 'sudden', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲突然撞见交火，枪声贴着耳边（只完成一部分）。' }, workingState: state,
    } as unknown as Json);
    expect((sudden.value as UpdatesCall).changes.a?.sanitySet).toBe(Math.max(0, before - 5));
    const death = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('death#sanity', {
      groupId: 'death', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲看见乙倒下，没了呼吸（没有成功）。' }, workingState: state,
    } as unknown as Json);
    expect((death.value as UpdatesCall).changes.a?.sanitySet).toBe(Math.max(0, before - 10));
    // Cautious trait: one extra point on the same threat.
    const cautious = world();
    cautious.characters.a.personalityChanges = [{
      id: 'change_1', text: '遇事先退半步', supersedes: [], sourcePointId: 'p0', sourceSequence: 1, active: true,
    }];
    const amplified = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('caution#sanity', {
      groupId: 'caution', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲突然撞见交火，枪声贴着耳边（只完成一部分）。' }, workingState: cautious,
    } as unknown as Json);
    expect((amplified.value as UpdatesCall).changes.a?.sanitySet).toBe(Math.max(0, before - 6));
  });

  it('micro-only sanity uses the model port and falls back on an invalid delta', async () => {
    const engine = new ScriptedEngine([]);
    const state = world();
    const before = state.characters.a.sanity;
    const answered = await createSettlementHandlers({
      engine,
      options: { microOnly: true, sanityModel: () => ({ delta: -3, reason: 'test' }) },
    }).updates('model_sanity#sanity', {
      groupId: 'model_sanity', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具拿到手（达到目的）。' }, workingState: state,
    } as unknown as Json);
    expect((answered.value as UpdatesCall).changes.a?.sanitySet).toBe(before - 3);
    const invalid = await createSettlementHandlers({
      engine,
      options: { microOnly: true, sanityModel: () => ({ delta: 99 }) },
    }).updates('model_invalid#sanity', {
      groupId: 'model_invalid', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: '甲冲进交火区（没有成功）。' }, workingState: world(),
    } as unknown as Json);
    expect((invalid.value as UpdatesCall).changes.a?.sanitySet).toBe(Math.max(0, before - 1));
  });

  it('sanity update gate: no means no change, yes leaves the magnitude to the policy (S49)', async () => {
    const engine = new ScriptedEngine([]);
    const fact = '甲冲进交火区（没有成功）。';
    const state = world();
    const before = state.characters.a.sanity;
    const blocked = await createSettlementHandlers({
      engine,
      options: { microOnly: true, sanityModel: () => ({ update: 'no', reason: 'test' }) },
    }).updates('gate_no#sanity', {
      groupId: 'gate_no', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: fact }, workingState: state,
    } as unknown as Json);
    expect((blocked.value as UpdatesCall).changes.a?.sanitySet).toBeUndefined();
    const blockedDetail = (blocked.evidence.detail as { stageDetail?: { events?: Record<string, string[]>; modelOwners?: string[] } }).stageDetail;
    expect(blockedDetail?.events?.a).toContain('model:no_update');
    expect(blockedDetail?.modelOwners).toEqual(['a']);
    const allowed = await createSettlementHandlers({
      engine,
      options: { microOnly: true, sanityModel: () => ({ update: 'yes', reason: 'test' }) },
    }).updates('gate_yes#sanity', {
      groupId: 'gate_yes', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: { a: fact }, workingState: world(),
    } as unknown as Json);
    // The program severity policy still decides the number for a model yes.
    expect((allowed.value as UpdatesCall).changes.a?.sanitySet).toBe(Math.max(0, before - 1));
    const allowedDetail = (allowed.evidence.detail as { stageDetail?: { source?: string; modelAllowed?: string[] } }).stageDetail;
    expect(allowedDetail?.source).toBe('model_gate_with_program_severity');
    expect(allowedDetail?.modelAllowed).toEqual(['a']);
  });

  it('micro-only sanity recovers one point on an idle time scan', async () => {
    const engine = new ScriptedEngine([]);
    const state = world();
    const outcome = await createSettlementHandlers({ engine, options: { microOnly: true } }).updates('time_scan_1', {
      mode: 'time_scan', workingState: state, results: {},
    } as unknown as Json);
    const calls = outcome.value as UpdatesCall[];
    const sanity = calls.find((call) => call.stage === 'sanity')!;
    expect(sanity.changes.a?.sanitySet).toBe(state.characters.a.sanity + 1);
    expect(sanity.changes.c?.sanitySet).toBe(state.characters.c.sanity + 1);
  });

  it('micro-only personality uses the model port and falls back when it abstains', async () => {
    const engine = new ScriptedEngine([]);
    const state = world();
    const care = { a: '甲扶起乙并包扎（达到目的）。' };
    const modeled = await createSettlementHandlers({
      engine,
      options: { microOnly: true, personalityModel: () => ({ changes: [{ op: 'add', text: '愿意照护同伴' }] }) },
    }).updates('model_personality#personality', {
      groupId: 'model_personality', mode: 'group', stage: 'personality', priorStages: [], appliedDelta: {},
      results: care, workingState: state,
    } as unknown as Json);
    expect((modeled.value as UpdatesCall).changes.a?.personalityChanges?.[0]?.text).toBe('愿意照护同伴');
    const fallback = await createSettlementHandlers({
      engine,
      options: { microOnly: true, personalityModel: () => null },
    }).updates('fallback_personality#personality', {
      groupId: 'fallback_personality', mode: 'group', stage: 'personality', priorStages: [], appliedDelta: {},
      results: care, workingState: state,
    } as unknown as Json);
    // The program ledger needs three points; one point alone changes nothing.
    expect((fallback.value as UpdatesCall).changes).toEqual({});
  });

  it('micro-only personality rejects a model removal of an unknown record', async () => {
    const engine = new ScriptedEngine([]);
    const outcome = await createSettlementHandlers({
      engine,
      options: { microOnly: true, personalityModel: () => ({ changes: [{ op: 'remove', recordId: 'ghost' }] }) },
    }).updates('bad_remove#personality', {
      groupId: 'bad_remove', mode: 'group', stage: 'personality', priorStages: [], appliedDelta: {},
      results: { a: '甲扶起乙并包扎（达到目的）。' }, workingState: world(),
    } as unknown as Json);
    expect((outcome.value as UpdatesCall).changes).toEqual({});
  });

  it('micro-only environment model adds appearance text and rejects unknown entities', async () => {
    const engine = new ScriptedEngine([]);
    const state = world();
    const modeled = await createSettlementHandlers({
      engine,
      options: { microOnly: true, environmentModel: () => ({ changes: [{ entityId: 'a', text: '手上沾了灰' }] }) },
    }).updates('model_env#appearance', {
      groupId: 'model_env', mode: 'group', stage: 'appearance', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具擦净（达到目的）。' }, workingState: state,
    } as unknown as Json);
    expect((modeled.value as UpdatesCall).changes.a?.appearanceChanges?.[0]?.text).toBe('手上沾了灰');
    const rejected = await createSettlementHandlers({
      engine,
      options: { microOnly: true, environmentModel: () => ({ changes: [{ entityId: 'ghost', text: '不存在' }] }) },
    }).updates('bad_env#appearance', {
      groupId: 'bad_env', mode: 'group', stage: 'appearance', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具擦净（达到目的）。' }, workingState: world(),
    } as unknown as Json);
    expect((rejected.value as UpdatesCall).changes).toEqual({});
  });

  // Each settlement point has its own clock; the personality ledger counts
  // points, not group stage calls.
  const atMinute = (state: WorldState, minute: number): WorldState => ({
    ...state, time: { ...state.time, dateTime: `2026-11-09T12:${String(minute).padStart(2, '0')}:00` },
  });

  it('micro-only personality adds a care trait after three points and pairs it with sanity', async () => {
    const engine = new ScriptedEngine([]);
    const handlers = createSettlementHandlers({ engine, options: { microOnly: true } });
    const care = { a: '甲扶起乙并包扎（达到目的）。' };
    const state = world();
    const personality = (group: string, minute: number) => handlers.updates(`${group}#personality`, {
      groupId: group, mode: 'group', stage: 'personality', priorStages: [], appliedDelta: {},
      results: care, workingState: atMinute(state, minute),
    } as unknown as Json);
    const first = (await personality('g1', 1)).value as UpdatesCall;
    expect(first.changes).toEqual({});
    const second = (await personality('g2', 2)).value as UpdatesCall;
    expect(second.changes).toEqual({});
    const third = (await personality('g3', 3)).value as UpdatesCall;
    expect(third.changes.a?.personalityChanges?.map((change) => change.text)).toEqual(['愿意照护同伴']);
    expect(engine.prompts).toHaveLength(0);
    // Routine care no longer moves sanity (S37); the trait's point still carries
    // the pairing with the current value.
    const sanity = (await handlers.updates('g3#sanity', {
      groupId: 'g3', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: care, workingState: atMinute(state, 3),
    } as unknown as Json)).value as UpdatesCall;
    expect(sanity.changes.a?.sanitySet).toBe(state.characters.a.sanity);
  });

  it('micro-only personality does not add a trait from three groups of one point', async () => {
    const engine = new ScriptedEngine([]);
    const handlers = createSettlementHandlers({ engine, options: { microOnly: true } });
    const care = { a: '甲扶起乙并包扎（达到目的）。' };
    const state = world();
    for (const group of ['g1', 'g2', 'g3']) {
      const outcome = (await handlers.updates(`${group}#personality`, {
        groupId: group, mode: 'group', stage: 'personality', priorStages: [], appliedDelta: {},
        results: care, workingState: atMinute(state, 4),
      } as unknown as Json)).value as UpdatesCall;
      expect(outcome.changes).toEqual({});
    }
    // Each later point adds one piece of evidence; the third one earns the trait.
    for (const [group, minute] of [['g4', 5], ['g5', 6]] as [string, number][]) {
      const outcome = (await handlers.updates(`${group}#personality`, {
        groupId: group, mode: 'group', stage: 'personality', priorStages: [], appliedDelta: {},
        results: care, workingState: atMinute(state, minute),
      } as unknown as Json)).value as UpdatesCall;
      if (minute === 5) expect(outcome.changes).toEqual({});
      else expect(outcome.changes.a?.personalityChanges?.map((change) => change.text)).toEqual(['愿意照护同伴']);
    }
  });

  it('micro-only personality keeps the sanity pair when the value is clamped', async () => {
    const engine = new ScriptedEngine([]);
    const handlers = createSettlementHandlers({ engine, options: { microOnly: true } });
    const state = world();
    state.characters.a.sanity = 100;
    const care = { a: '甲扶起乙并包扎（达到目的）。' };
    const minutes: Record<string, number> = { g1: 1, g2: 2, g3: 3 };
    for (const group of ['g1', 'g2']) {
      await handlers.updates(`${group}#personality`, {
        groupId: group, mode: 'group', stage: 'personality', priorStages: [], appliedDelta: {},
        results: care, workingState: atMinute(state, minutes[group]),
      } as unknown as Json);
    }
    const third = (await handlers.updates('g3#personality', {
      groupId: 'g3', mode: 'group', stage: 'personality', priorStages: [], appliedDelta: {},
      results: care, workingState: atMinute(state, 3),
    } as unknown as Json)).value as UpdatesCall;
    expect(third.changes.a?.personalityChanges?.[0]?.text).toBe('愿意照护同伴');
    const sanity = (await handlers.updates('g3#sanity', {
      groupId: 'g3', mode: 'group', stage: 'sanity', priorStages: [], appliedDelta: {},
      results: care, workingState: atMinute(state, 3),
    } as unknown as Json)).value as UpdatesCall;
    // No emotional change at the cap, but the pair must still carry the value.
    expect(sanity.changes.a?.sanitySet).toBe(100);
  });

  it('commits a goal-level task decision without any engine call', async () => {
    const engine = new ScriptedEngine([]);
    const outcome = await createSettlementHandlers({
      engine,
      options: {
        microGoalTasks: ({ facts }) => ({
          achieved: [{ characterId: 'a', taskId: 'a1', basis: facts[0]?.id ?? 'f1', score: 0.9 }],
          scored: [{ characterId: 'a', taskId: 'a1', basis: facts[0]?.id ?? 'f1', score: 0.9 }],
          source: 'micro',
        }),
      },
    }).updates('group_1#tasks', {
      groupId: 'group_1', mode: 'group', stage: 'tasks', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具拿到手，放进自己的口袋。' }, workingState: world(),
    } as unknown as Json);
    const detail = outcome.evidence.detail as {
      stageDetail?: { newlyAchievedTaskIds?: string[]; source?: string; taskScope?: { supports?: { taskId: string }[] } };
    };
    expect(engine.prompts).toHaveLength(0);
    expect(detail.stageDetail?.newlyAchievedTaskIds).toEqual(['a1']);
    expect(detail.stageDetail?.source).toBe('micro_goal_tasks');
    expect(detail.stageDetail?.taskScope?.supports?.map((row) => row.taskId)).toEqual(['a1']);
  });

  it('returns an explicit no-change goal decision without falling back to the LLM', async () => {
    const engine = new ScriptedEngine([]);
    const outcome = await createSettlementHandlers({
      engine,
      options: { microGoalTasks: () => ({ achieved: [], scored: [], source: 'micro' }) },
    }).updates('group_1#tasks', {
      groupId: 'group_1', mode: 'group', stage: 'tasks', priorStages: [], appliedDelta: {},
      results: { a: '甲站在原地。' }, workingState: world(),
    } as unknown as Json);
    const detail = outcome.evidence.detail as { stageDetail?: { newlyAchievedTaskIds?: string[] } };
    expect(engine.prompts).toHaveLength(0);
    expect(detail.stageDetail?.newlyAchievedTaskIds ?? []).toEqual([]);
  });

  it('refuses an achievement credited to another member fact unless it names them', async () => {
    // Real 0.6B probe 2026-11-11: with the 'achieved' contract the model marked
    // caesar's bridge task achieved on lu's goggles fact, and the verifier said
    // yes. The fact's owner is structural, so the reader rejects the swap; a fact
    // that names the other character still counts.
    const answer = (characterId: string, taskKey: string) => JSON.stringify({
      achieved: [{ characterId, tasks: [{ taskId: taskKey, basis: 'f1' }] }], subtasks: [],
    });
    const engine = new ScriptedEngine([answer('b', 't3')]);
    const swapped = await createSettlementHandlers({ engine, options: { requireTaskSupport: true, tasksContract: 'achieved' } })
      .updates('group_1#tasks', {
        groupId: 'group_1', mode: 'group', stage: 'tasks', priorStages: [], appliedDelta: {},
        results: { a: '甲把工具拿到手，放进自己的口袋。' }, workingState: world(),
      } as unknown as Json);
    const swappedDetail = swapped.evidence.detail as {
      stageDetail?: { newlyAchievedTaskIds?: string[]; taskScope?: { rejectedTaskIds?: { characterId: string; reason: string }[] } };
    };
    expect(swappedDetail.stageDetail?.newlyAchievedTaskIds ?? []).toEqual([]);
    expect((swappedDetail.stageDetail?.taskScope?.rejectedTaskIds ?? []).map((row) => `${row.characterId}:${row.reason}`))
      .toEqual(['b:support_belongs_to_a']);

    const naming = new ScriptedEngine([
      answer('b', 't3'),
      JSON.stringify({ judgments: [{ characterId: 'b', taskId: 'b1', satisfied: 'yes', reason: '乙的条件成立。' }] }),
    ]);
    const named = await createSettlementHandlers({ engine: naming, options: { requireTaskSupport: true, tasksContract: 'achieved' } })
      .updates('group_1#tasks', {
        groupId: 'group_1', mode: 'group', stage: 'tasks', priorStages: [], appliedDelta: {},
        results: { a: '甲把工具交给乙，乙协助甲把工具拿稳。' }, workingState: world(),
      } as unknown as Json);
    const namedDetail = named.evidence.detail as { stageDetail?: { newlyAchievedTaskIds?: string[] } };
    expect(namedDetail.stageDetail?.newlyAchievedTaskIds ?? []).toEqual(['b1']);
  });

  it('still refuses an achieved entry whose fact basis is not in this point', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f9' }] }],
      subtasks: [],
    })]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true, tasksContract: 'achieved' } }).updates('group_1#tasks', {
      groupId: 'group_1', mode: 'group', stage: 'tasks', priorStages: [], appliedDelta: {},
      results: { a: '甲把工具拿到手，放进自己的口袋。' }, workingState: world(),
    } as unknown as Json);
    const detail = outcome.evidence.detail as { stageDetail?: { changes?: Record<string, unknown>; reason?: string } };
    expect(Object.keys(detail.stageDetail?.changes ?? {})).toEqual([]);
    expect(detail.stageDetail?.reason ?? '').toContain('unknown_support');
  });

  it('records a target-less member row the model omitted as no_change instead of failing the point', async () => {
    // 3turn 9623 group_29: lu asked nono a question, the answer judged nono only
    // and facts were attributed to both. lu had no roll target, so the row is
    // evidence, not state; the point must not die after a 59 s call.
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'b', label: 'achieved', reason: '乙接住工具。', effects: [] }],
      facts: [
        { text: '甲把工具推向乙，乙伸手接住。', memberIds: ['a', 'b'] },
        { text: '工具落在乙脚边。', memberIds: ['b'] },
      ],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲把工具推向乙。', rollRefs: [] },
        { memberId: 'b', actionText: '乙伸手接住工具。', rollRefs: [] },
      ],
      workingState: world(),
    } as unknown as Json);
    expect(outcome.value).not.toBeNull();
    expect(outcome.value!.a).toContain('乙伸手接住');
    expect(outcome.evidence.calls).toHaveLength(1);
    const detail = outcome.evidence.detail as { implicitJudgments: string[]; labels: string[] };
    expect(detail.implicitJudgments).toEqual(['a']);
    expect(detail.labels).toContain('a:no_change');

    // A missing row for a member WITH a declared target is also evidence, not
    // state: nothing reads effects[].reacted (the reaction lane already used the
    // frozen rolls), so the row is derived from admitted and the facts decide.
    const rollMember = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'b', label: 'achieved', reason: '乙接住工具。', effects: [] }],
      facts: [
        { text: '甲把工具推向乙，乙伸手接住。', memberIds: ['a', 'b'] },
        { text: '工具落在乙脚边。', memberIds: ['b'] },
      ],
    })]);
    const accepted = await createSettlementHandlers({ engine: rollMember }).results('g1', resultsInput());
    expect(accepted.value).not.toBeNull();
    const acceptedDetail = accepted.evidence.detail as { implicitJudgments: string[] };
    expect(acceptedDetail.implicitJudgments).toEqual(['a']);

    // With no fact for a, the repair names the missing member and the action;
    // when the repair repeats, the point settles with the facts that exist and
    // records the gap instead of ending the turn with a stop.
    const noFact = JSON.stringify({
      judgments: [{ memberId: 'b', label: 'achieved', reason: '乙接住工具。', effects: [] }],
      facts: [{ text: '乙伸手接住工具。', memberIds: ['b'] }],
    });
    const missing = new ScriptedEngine([noFact, noFact]);
    const settled = await createSettlementHandlers({ engine: missing }).results('g1', resultsInput());
    expect(settled.value).not.toBeNull();
    expect(settled.value!.b).toContain('乙伸手接住工具');
    const settledDetail = settled.evidence.detail as { missingFactMembers: string[]; droppedFacts?: unknown };
    expect(settledDetail.missingFactMembers).toEqual(['a']);
    // The first two attempts still asked for the missing member by name.
    expect(settled.evidence.calls[0]?.error).toContain('no fact attributed to a');
    expect(settled.evidence.calls[0]?.error).toContain('甲把工具推向乙');
  });

  it('keeps every entity id and every slot id in the compact container catalog', async () => {
    // The catalog is the largest block in the position prompt (3.4k chars). The
    // compaction drops empty brackets and prints the 14 identical character slot
    // sets once; it must not drop an id or a slot.
    const engine = new ScriptedEngine([JSON.stringify({ changes: [] })]);
    const state = world();
    await createSettlementHandlers({ engine }).updates('g1', {
      groupId: 'g1',
      mode: 'group',
      results: { a: '甲把盒子推到桌边。' },
      workingState: state,
    } as unknown as Json);
    const prompt = engine.prompts.find((row) => row.includes('位置结算器')) ?? '';
    const from = prompt.indexOf('地点和容器');
    const to = prompt.indexOf('第二部分：外貌', from);
    const catalog = prompt.slice(from, to > from ? to : undefined);
    const ids = [...Object.keys(state.initial.locations), ...Object.keys(state.initial.characters),
      ...Object.keys(state.initial.items).filter((id) => (state.initial.items[id]?.slots ?? []).length)];
    for (const id of ids) expect(catalog).toContain(`${id}=`);
    for (const entity of [...Object.values(state.initial.locations), ...Object.values(state.initial.items), ...Object.values(state.initial.characters)]) {
      for (const slot of entity.slots ?? []) expect(catalog).toContain(slot.id);
    }
    expect(catalog).not.toContain('[]');
    // A slotless item can hold nothing and the world never uses one as a
    // container, so its line is not worth its prefill on every point.
    const slotless = Object.keys(state.initial.items).filter((id) => !(state.initial.items[id]?.slots ?? []).length);
    for (const id of slotless) expect(catalog).not.toContain(`${id}=`);
  });

  it('keeps the first judgement when a member is repeated instead of failing the turn', async () => {
    // 10turn turn 5: a single-member group answered with three rows for lu
    // (no_change / partial / not_achieved) on every attempt, and
    // «duplicate judgment for lu» ended the turn with no paragraph. The first
    // row is the primary judgement; the repeats are recorded, not fatal.
    const repeated = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'no_change', reason: '行动未被阻止。' },
        { memberId: 'a', label: 'partial', reason: '部分成功。' },
        { memberId: 'a', label: 'not_achieved', reason: '未完成目标。' },
      ],
      facts: [{ text: '甲把工具推向乙。', memberIds: ['a'], actorId: 'a', outcome: 'completed' }],
    })]);
    const soloInput = {
      groupId: 'g1',
      members: [{ memberId: 'a', actionText: '甲把工具推向乙。', rollRefs: [] }],
      workingState: world(),
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine: repeated }).results('g1', soloInput);
    expect(outcome.value).not.toBeNull();
    expect(outcome.value!.a).toContain('甲把工具推向乙');
    expect(outcome.evidence.calls[0]?.error).toBeUndefined();
    const detail = outcome.evidence.detail as { labels: string[]; duplicateJudgments: { memberId: string; label: string }[] };
    expect(detail.labels).toEqual(['a:no_change']);
    expect(detail.duplicateJudgments.map((row) => `${row.memberId}:${row.label}`)).toEqual(['a:partial', 'a:not_achieved']);
  });

  it('retries a length-truncated results answer with a shorter-answer instruction and the member list', async () => {
    const truncated = new IncompleteGenerationError({
      raw: '{"judgments":[{"memberId":"a","label":"achieved","reason":"甲把工具推向乙',
      finishReason: 'length', firstTokenMs: 20, wallMs: 49_866,
    });
    const complete = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲把工具推向乙。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '乙接住工具。', effects: [] },
      ],
      facts: [
        { text: '甲把工具推向乙，乙伸手接住。', memberIds: ['a', 'b'] },
        { text: '工具落在乙脚边。', memberIds: ['b'] },
      ],
    });
    const engine = new ScriptedEngine([truncated, complete]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.value!.a).toContain('乙伸手接住');
    expect(outcome.evidence.calls).toHaveLength(2);
    expect(outcome.evidence.calls[0]?.error).toContain('ended with length');
    // The paid partial output is evidence, not discarded: the page has to show
    // what the model wrote before the cap.
    expect(outcome.evidence.calls[0]?.truncated).toBe(true);
    expect(outcome.evidence.calls[0]?.finishReason).toBe('length');
    expect(outcome.evidence.calls[0]?.raw).toContain('甲把工具推向乙');
    const retry = engine.prompts[1];
    // A capacity failure must not be retried with the same request.
    expect(retry).toContain('因长度上限被截断');
    expect(retry).toContain('每条 reason 压到 20 字以内');
    // The group's own members are named, so a repair cannot silently judge only
    // one of them (3turn 9623 group_29 answered nono only while lu was frozen).
    expect(retry).toContain('甲(a)');
    expect(retry).toContain('乙(b)');
    expect(retry).toContain('judgments 必须每人一条');
  });

  it('does not put pending task goals into the results prompt', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲把工具推向乙。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '乙接住工具。', effects: [] },
      ],
      facts: [
        { text: '甲把工具推向乙，乙伸手接住。', memberIds: ['a', 'b'] },
        { text: '工具落在乙脚边。', memberIds: ['b'] },
      ],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    expect(engine.prompts[0]).toContain('乙伸手接住工具');
    expect(engine.prompts[0]).not.toContain('协助甲');
    expect(engine.prompts[0]).not.toContain('待办=');
    expect(engine.prompts[0]).toContain('不要写“完成参赛选择/任务”');
  });

  it('drops a completion claim from a result fact and keeps the action result', async () => {
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'achieved', reason: '甲确认了状态。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '乙留在房间。', effects: [] },
      ],
      facts: [
        { text: '甲确认故障短讯机与乙的联络状态，且未被阻止或阻碍，行动成功完成。', memberIds: ['a'] },
        { text: '乙留在房间里。', memberIds: ['b'] },
      ],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    expect(outcome.value!.a).toBe('甲确认故障短讯机与乙的联络状态，且未被阻止或阻碍。');
    expect(outcome.value!.a).not.toContain('行动成功完成');
    const detail = outcome.evidence.detail as { sanitizedFacts: { memberIds: string[]; original: string; text: string; removed: string[] }[] };
    expect(detail.sanitizedFacts).toHaveLength(1);
    expect(detail.sanitizedFacts[0]?.memberIds).toEqual(['a']);
    expect(detail.sanitizedFacts[0]?.removed).toContain('行动成功完成');
    expect(detail.sanitizedFacts[0]?.text).not.toContain('行动成功完成');
  });

  it('corrects a denied roll narrated as a reaction from the frozen admission', async () => {
    // 09-frozen-raw-6186 turn 2: the group wrote reacted=true for an admitted=false
    // target twice and the whole turn ended with 世界没有完成. The admission is
    // frozen state, so the value is corrected and recorded, not re-asked.
    const state = world();
    const input = {
      groupId: 'g1',
      members: [
        { memberId: 'a', actionText: '甲伸手抓向乙。', rollRefs: [{ targetId: 'b', rollId: 'r1', result: 3, eligible: true, admitted: false }] },
        { memberId: 'b', actionText: '乙侧身避开。', rollRefs: [] },
      ],
      workingState: state,
    } as unknown as Json;
    const answer = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '抓到了。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'achieved', reason: '躲开。', effects: [] },
      ],
      facts: [
        { text: '甲伸手抓向乙，乙侧身避开。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙侧身避开。', memberIds: ['b'], actorId: 'b', outcome: 'completed' },
      ],
    });
    const engine = new ScriptedEngine([answer]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', input);
    expect(outcome.error ?? null).toBeNull();
    expect(outcome.value).not.toBeNull();
    expect(engine.prompts).toHaveLength(1);
    const detail = outcome.evidence.detail as {
      facts: { actorId: string; text: string }[];
      effectsAdjusted: { memberId: string; targetId: string; written: boolean; frozen: boolean }[];
    };
    expect(detail.facts.map((fact) => fact.actorId)).toEqual(['a', 'b']);
    expect(detail.effectsAdjusted[0]).toMatchObject({ memberId: 'a', targetId: 'b', written: true, frozen: false });
  });

  it('aborts the point after repeated invalid output instead of inventing a result', async () => {
    const engine = new ScriptedEngine(['not json', 'still not json', 'not json either']);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.results('g1', resultsInput());
    expect(outcome.value).toBeNull();
    expect(outcome.fallback).toBe(true);
    expect(outcome.error).toContain('model_output_invalid');
    const detail = outcome.evidence.detail as { reason: string };
    expect(detail.reason).toBe('point_aborted_after_repair');
    expect(outcome.raw).toContain('not json');
  });
});

describe('six-stage updates', () => {
  it('settles a whole submission in one six-stage pass when the caller unions the groups’ facts', async () => {
    // 736a spent two full six-stage passes (19.1 s + 20.6 s) because the
    // controller calls updates per group. The stages judge the world after the
    // whole submission, so one pass over the union of the settled fact lines
    // scans the same full cast (14 characters, 73 rows in the real world) half
    // as often. Nothing in updates requires the key to be a single group.
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ decisions: [
        { characterId: 'a', achieved: [] },
        { characterId: 'b', achieved: [] },
        { characterId: 'off', achieved: [] },
      ] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ scanned: ['a', 'b', 'c', 'off'], changes: [] }),
      JSON.stringify({ sanity: [] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('turn:1', {
      groupId: 'turn:1',
      // The controller already holds results keyed by member; a turn-level call
      // is the union of the two groups' maps.
      results: {
        a: '甲沿着走廊往远处走，先看清墙上的规则牌。',
        b: '乙没有掀开袖口，也没有看到规则牌。',
      },
      workingState: world(),
    } as unknown as Json);
    expect(outcome.error ?? null).toBeNull();
    expect(outcome.value).not.toBeNull();
    const stages = (outcome.value as UpdatesCall[]).map((call) => call.stage);
    expect(stages).toEqual(['position', 'appearance', 'tasks', 'subtasks', 'personality', 'sanity']);
    // Both groups' facts reach the projection: the actor from the player group
    // and the reaction target from the second group.
    const positionPrompt = engine.prompts[0];
    expect(positionPrompt).toContain('甲沿着走廊往远处走');
    expect(positionPrompt).toContain('乙没有掀开袖口');
    // A quoted "地点id" example got copied verbatim by the 0.6B (T111).
    expect(positionPrompt).not.toContain('地点id');
    const detail = outcome.evidence.detail as { taskCoverageIds: string[] };
    expect(detail.taskCoverageIds).toEqual(['a', 'b', 'c', 'off']);
  });

  it('skips the six-stage pass when a group settled no fact at all', async () => {
    // 73f3's denied reaction group now settles with no fact (04 9c295392); a
    // full cast scan would cost ~20 s to write nothing.
    let calls = 0;
    const engine: InferenceEngine = {
      info: { backend: 'scripted', modelId: 'skip-empty' },
      async load() {},
      async dispose() {},
      async complete() { calls += 1; return '{}'; },
    };
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('group_12', {
      groupId: 'group_12',
      results: { nono: '' },
      workingState: world(),
    } as unknown as Json);
    expect(calls).toBe(0);
    expect(outcome.value).not.toBeNull();
    expect((outcome.value as UpdatesCall[]).map((call) => call.stage)).toEqual(['position', 'appearance', 'tasks', 'subtasks', 'personality', 'sanity']);
    const detail = outcome.evidence.detail as { skipped: string };
    expect(detail.skipped).toBe('no_settled_fact');

    // The production controller splits the stages; a split call for the empty
    // group must skip too, or that saving never happens.
    const splitEngine = new ScriptedEngine([JSON.stringify({ changes: [] })]);
    const split = await createSettlementHandlers({ engine: splitEngine }).updates('group_12', {
      groupId: 'group_12',
      stage: 'position',
      results: { nono: '' },
      workingState: world(),
    } as unknown as Json);
    expect(splitEngine.prompts).toHaveLength(0);
    expect(split.value).toMatchObject({ stage: 'position', changes: {} });

    // Any settled fact still runs the whole pass.
    const engine2 = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ decisions: [{ characterId: 'a', achieved: [] }, { characterId: 'b', achieved: [] }, { characterId: 'off', achieved: [] }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ scanned: ['a', 'b', 'c', 'off'], changes: [] }),
      JSON.stringify({ sanity: [] }),
    ]);
    const ran = await createSettlementHandlers({ engine: engine2 }).updates('group_10', {
      groupId: 'group_10',
      results: { a: '甲走到远处。' },
      workingState: world(),
    } as unknown as Json);
    expect(engine2.prompts.length).toBeGreaterThan(0);
    expect((ran.evidence.detail as { skipped?: string }).skipped).toBeUndefined();
  });

  it('applies a condition-proposer support through the verifier without the tasks LLM call', async () => {
    const engine = new ScriptedEngine([]);
    const handlers = createSettlementHandlers({
      engine,
      options: {
        microTaskProposer: () => ({
          supports: [{ characterId: 'b', taskId: 'b1', basis: 'f1' }], updates: [], pending: [],
        }),
        microTaskVerifier: () => [{
          characterId: 'b', taskId: 'b1', satisfied: 'yes', confidence: 0.9, reason: '条件满足',
        }],
      },
    });
    const outcome = await handlers.updates('g_task', {
      groupId: 'g_task', stage: 'tasks', results: { b: '乙协助了甲。' }, workingState: world(),
    } as unknown as Json);
    expect(outcome.value).toMatchObject({ stage: 'tasks', changes: { b: { tasksAchieved: ['b1'] } } });
    expect(engine.prompts).toHaveLength(0);
  });

  it('applies a structured item destination in the program scene stage', async () => {
    const engine = new ScriptedEngine([]);
    const handlers = createSettlementHandlers({ engine, options: { programScene: true } });
    const outcome = await handlers.updates('g_transfer', {
      groupId: 'g_transfer', stage: 'position',
      results: { a: '甲把工具递给乙（达到目的）；去向=tool:b；涉及=b' }, workingState: world(),
    } as unknown as Json);
    expect(outcome.value).toMatchObject({
      stage: 'position',
      changes: { tool: { positionSet: { containerId: 'b' } } },
    });
    expect(engine.prompts).toHaveLength(0);
  });

  it('applies item positions from the model port and rejects bad containers (S55)', async () => {
    const engine = new ScriptedEngine([]);
    const captured: { input?: import('./types').ItemEffectInput } = {};
    const handlers = createSettlementHandlers({
      engine,
      options: {
        microUpdates: () => ({ positions: [] }),
        itemEffectModel: (input) => {
          captured.input = input;
          return { positions: [{ entityId: 'tool', containerId: 'b' }] };
        },
      },
    });
    const outcome = await handlers.updates('g_item_model#position', {
      groupId: 'g_item_model', stage: 'position',
      results: { a: '甲把工具拿到手（达到目的）。' }, workingState: world(),
    } as unknown as Json);
    expect((outcome.value as UpdatesCall).changes.tool?.positionSet?.containerId).toBe('b');
    expect(captured.input?.items.map((row) => row.id)).toContain('tool');
    expect(captured.input?.containers.some((row) => row.id === 'b' && row.kind === 'character')).toBe(true);
    expect(engine.prompts).toHaveLength(0);

    const invalid = createSettlementHandlers({
      engine: new ScriptedEngine([]),
      options: {
        microUpdates: () => ({ positions: [] }),
        itemEffectModel: () => ({ positions: [{ entityId: 'tool', containerId: 'nowhere' }] }),
      },
    });
    const rejected = await invalid.updates('g_item_bad#position', {
      groupId: 'g_item_bad', stage: 'position',
      results: { a: '甲把工具拿到手（达到目的）。' }, workingState: world(),
    } as unknown as Json);
    expect((rejected.value as UpdatesCall).changes.tool).toBeUndefined();
    const detail = rejected.evidence.detail as { stageDetail?: { itemEffects?: { rejected?: string[] } } };
    expect(detail.stageDetail?.itemEffects?.rejected).toEqual(['tool']);
  });

  it('builds the default item-position port prompt and parses its answer', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ positions: [{ entityId: 'tool', containerId: 'b' }] })]);
    const port = createItemPositionModel(engine, {});
    const answer = await port({
      facts: ['甲把工具塞进乙的背包（达到目的）。'],
      items: [{ id: 'tool', name: '工具', position: { containerId: 'a', slotId: null } }],
      containers: [
        { id: 'a', name: '甲', kind: 'character', slots: [] },
        { id: 'b', name: '乙', kind: 'character', slots: [] },
      ],
    });
    expect(answer?.positions).toEqual([{ entityId: 'tool', containerId: 'b' }]);
    expect(engine.prompts[0]).toContain('可放容器');
    expect(engine.prompts[0]).toContain('b=乙（人物）');
  });

  it('does not ask the item port when no fact names an item', async () => {
    let called = 0;
    const handlers = createSettlementHandlers({
      engine: new ScriptedEngine([]),
      options: {
        microUpdates: () => ({ positions: [] }),
        itemEffectModel: () => { called += 1; return { positions: [] }; },
      },
    });
    const outcome = await handlers.updates('g_item_none#position', {
      groupId: 'g_item_none', stage: 'position',
      results: { a: '甲向乙点头（达到目的）。' }, workingState: world(),
    } as unknown as Json);
    expect(outcome.value).not.toBeNull();
    expect(called).toBe(0);
  });

  it('rejects a subtask that restates its parent goal', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ subtasks: [{ parentTaskId: 'a1', goal: '拿到工具' }] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g_sub', {
      groupId: 'g_sub', stage: 'subtasks', results: { a: '甲把工具拿在手里。' }, workingState: world(),
    } as unknown as Json);
    expect(outcome.value).toMatchObject({ stage: 'subtasks', changes: {} });
    const detail = outcome.evidence.detail as { stageDetail?: { rejectedSubtasks: { reason: string; goal: string }[] } };
    expect(detail.stageDetail?.rejectedSubtasks).toEqual([expect.objectContaining({ reason: 'subtask_duplicates_existing', goal: '拿到工具' })]);
  });

  it('rejects a subtask with a foreign subject or a fact restatement', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ subtasks: [
      { parentTaskId: 'a1', goal: '乙把工具拿到手' },
      { parentTaskId: 'a1', goal: '甲把工具拿到手，工具上有刻痕' },
      { parentTaskId: 'a1', goal: '查看工具上的刻痕' },
    ] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g_sub2', {
      groupId: 'g_sub2', stage: 'subtasks', results: { a: '甲把工具拿到手，工具上有刻痕。', b: '乙留在房间。' }, workingState: world(),
    } as unknown as Json);
    const call = outcome.value as UpdatesCall;
    expect(call.changes.a?.subtasksAdded?.map((task) => task.goal)).toEqual(['查看工具上的刻痕']);
    const detail = outcome.evidence.detail as { stageDetail?: { rejectedSubtasks: { reason: string }[] } };
    expect(detail.stageDetail?.rejectedSubtasks.map((row) => row.reason)).toEqual(['subtask_foreign_subject', 'subtask_restates_fact']);
  });

  it('runs the canonical six stages, moves an item, covers the full cast, and pairs personality with sanity', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [
        { entityId: 'a', containerId: 'far', slotId: null, relativeTo: null },
        { entityId: 'tool', containerId: 'box', slotId: null, relativeTo: null },
      ] }),
      JSON.stringify({ operations: [{ entityId: 'tool', op: 'add', recordIds: [], text: '表面沾了灰' }] }),
      JSON.stringify({ unchanged: ['b'], achieved: [
        { characterId: 'a', achieved: ['a1'] },
        { characterId: 'off', achieved: ['off1'] },
      ], subtasks: [{ parentTaskId: 't1', goal: '把工具从盒子里取回' }] }),
      JSON.stringify({ scanned: ['a', 'b', 'c', 'off'], changes: [
        { entityId: 'a', op: 'add', recordIds: [], text: '更愿意相信同伴' },
        { entityId: 'off', op: 'add', recordIds: [], text: '开始留意远处的动静' },
      ] }),
      JSON.stringify({ sanity: [{ characterId: 'a', value: 52 }, { characterId: 'off', value: 48 }] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1', updatesInput());
    expect(Array.isArray(outcome.value)).toBe(true);
    const calls = outcome.value as UpdatesCall[];
    expect(calls.map((call) => call.stage)).toEqual(['position', 'appearance', 'tasks', 'subtasks', 'personality', 'sanity']);
    expect(calls[0].changes.a.positionSet).toEqual({ containerId: 'far', slotId: null, relativeTo: null });
    expect(calls[0].changes.tool.positionSet).toEqual({ containerId: 'box', slotId: null, relativeTo: null });
    expect(calls[1].changes.tool.appearanceChanges?.[0].text).toBe('表面沾了灰');
    expect(calls[2].changes.a.tasksAchieved).toEqual(['a1']);
    expect(calls[2].changes.a.tasksAchieved).not.toContain('a2');
    expect(calls[2].changes.off.tasksAchieved).toEqual(['off1']);
    expect(calls[3].changes.a.subtasksAdded?.[0]).toMatchObject({ ownerId: 'a', parentTaskId: 'a1', status: 'pending' });
    expect(Object.keys(calls[4].changes).sort()).toEqual(['a', 'off']);
    expect(calls[5].changes.a.sanitySet).toBe(52);
    expect(calls[5].changes.off.sanitySet).toBe(48);
    const detail = outcome.evidence.detail as { taskCoverageIds: string[]; personalityCoverageIds: string[] };
    expect(detail.taskCoverageIds).toEqual(['a', 'b', 'c', 'off']);
    expect(detail.personalityCoverageIds).toEqual(['a', 'b', 'c', 'off']);
    // The tasks stage reads the post-position working state.
    const tasksPrompt = engine.prompts.find((prompt) => prompt.includes('任务判定器'))!;
    expect(tasksPrompt).toContain('甲（id=a）位置=远处');
    const personalityPrompt = engine.prompts.find((prompt) => prompt.includes('个性变化判断器'))!;
    // Every scanned character is listed as a row; the answer no longer prints a
    // copyable roster skeleton, so the ids appear as rows rather than as quotes.
    for (const id of ['a', 'b', 'c', 'off']) expect(personalityPrompt).toContain(`id=${id}`);
  });

  it('keeps an unchanged sanity when the same batch changed that personality', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ unchanged: ['b'], achieved: [{ characterId: 'a', achieved: ['a1'] }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ scanned: ['a', 'b', 'c', 'off'], changes: [
        { entityId: 'a', op: 'add', recordIds: [], text: '更愿意相信同伴' },
      ] }),
      JSON.stringify({ sanity: [{ characterId: 'a', value: 60 }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine }).updates('g1', updatesInput());
    expect(outcome.value).not.toBeNull();
    const calls = outcome.value as UpdatesCall[];
    // 60 is a's current sanity; the pair rule still needs the value present.
    expect(calls[5].changes.a?.sanitySet).toBe(60);
    expect(Object.keys(calls[4].changes)).toEqual(['a']);
  });

  it('accepts a changes-only personality answer and keeps everyone else', async () => {
    // Same defect class as the tasks roster: the prompt printed
    // {"scanned":[...],"changes":[]}, the 0.6B copied it, and no personality
    // change was ever produced on real output (five probes, 2026-11-11).
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),                                     // position
      JSON.stringify({ operations: [] }),                                  // appearance
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }), // tasks
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }), // verifier
      JSON.stringify({ subtasks: [] }),                                    // subtasks
      JSON.stringify({ changes: [{ entityId: 'a', op: 'add', recordIds: [], text: '做完这件事后更愿意先动手。' }] }),
      JSON.stringify({ sanity: [{ characterId: 'a', value: 61 }] }),
    ]);
    const handlers = createSettlementHandlers({ engine, options: { requireTaskSupport: true } });
    const outcome = await handlers.updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    const personality = calls.find((call) => call.stage === 'personality')!;
    expect(personality.changes.a?.personalityChanges?.[0]?.text).toBe('做完这件事后更愿意先动手。');
    expect(Object.keys(personality.changes)).toEqual(['a']);
    const sanity = calls.find((call) => call.stage === 'sanity')!;
    expect(sanity.changes.a?.sanitySet).toBe(61);
    expect(engine.prompts.find((prompt) => prompt.includes('个性变化判断器'))).not.toContain('"scanned":[');
  });

  it('unwraps one layer of brackets around a real id but not a shape placeholder', async () => {
    // The real 0.6B answered entityId "<lu>" (it kept the shape's brackets) and
    // the point aborted as "unknown character <lu>"; "<人物id>" must still fail.
    expect(unwrapIdBrackets('<lu>')).toBe('lu');
    expect(unwrapIdBrackets('（路明非）')).toBe('路明非');
    expect(unwrapIdBrackets('人物id')).toBe('人物id');
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ changes: [{ entityId: '<a>', op: 'add', recordIds: [], text: '更愿意先动手。' }] }),
      JSON.stringify({ sanity: [{ characterId: 'a', value: 61 }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    expect(calls.find((call) => call.stage === 'personality')!.changes.a?.personalityChanges?.[0]?.text).toBe('更愿意先动手。');
  });

  it('resolves a fact id in personality entityId to the fact actor', async () => {
    // Real 2026-11-26 turn: the model wrote entityId "<f1>" and the whole
    // point aborted, dropping the task achievements settled in the same batch.
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ changes: [{ entityId: '<f1>', op: 'add', recordIds: [], text: '更愿意先动手。' }] }),
      JSON.stringify({ sanity: [{ characterId: 'a', value: 61 }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    expect(calls.find((call) => call.stage === 'personality')!.changes.a?.personalityChanges?.[0]?.text).toBe('更愿意先动手。');
  });

  it('resolves the schema placeholder to the only trigger owner', async () => {
    // Real 2026-11-26 turn 3: the model copied "<人物id>" and the point aborted
    // after the task verifier had accepted the goggles achievement.
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ changes: [{ entityId: '<人物id>', op: 'add', recordIds: [], text: '更愿意先动手。' }] }),
      JSON.stringify({ sanity: [{ characterId: 'a', value: 61 }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    expect(calls.find((call) => call.stage === 'personality')!.changes.a?.personalityChanges?.[0]?.text).toBe('更愿意先动手。');
  });

  it('keeps the verified task when the personality call cannot be repaired', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [] }),
      'not json',
      'not json',
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    expect(calls.find((call) => call.stage === 'tasks')!.changes.a.tasksAchieved).toEqual(['a1']);
    expect(calls.find((call) => call.stage === 'personality')!.changes).toEqual({});
    expect(outcome.error).toBeUndefined();
  });

  it('rejects one invalid personality row and keeps the verified task', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ operations: [
        { entityId: '<bad>', op: 'add', recordIds: [], text: '这条应被拒绝。' },
        { entityId: 'a', op: 'add', recordIds: [], text: '更愿意先动手。' },
      ] }),
      JSON.stringify({ sanity: [{ characterId: 'a', value: 61 }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    expect(calls.find((call) => call.stage === 'tasks')!.changes.a.tasksAchieved).toEqual(['a1']);
    expect(calls.find((call) => call.stage === 'personality')!.changes.a.personalityChanges?.[0]?.text).toBe('更愿意先动手。');
    const personality = calls.find((call) => call.stage === 'personality')!;
    expect(JSON.stringify(personality)).not.toContain('应被拒绝');
  });

  it('drops a personality text that just repeats the settled fact', async () => {
    // Real 0.6B (probe 04-six-stage-real-8): the personality answer for both lu
    // and nono was the settled fact verbatim. A permanent trait made of the
    // event sentence is state pollution, so the text is dropped and reported.
    const echo = '甲把工具放进盒子，站在房间门口。';
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ changes: [{ entityId: 'a', op: 'add', recordIds: [], text: echo }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    const personality = calls.find((call) => call.stage === 'personality')!;
    expect(Object.keys(personality.changes)).toEqual([]);
    const detail = outcome.evidence.detail as {
      stages?: { stage: string; rejectedPersonality?: { entityId: string; reason: string }[] }[];
    };
    const personalityDetail = detail.stages?.find((row) => row.stage === 'personality');
    expect(personalityDetail?.rejectedPersonality ?? []).toEqual([{ entityId: 'a', reason: 'personality_echoes_fact' }]);
    // No personality change means no sanity rewrite.
    expect(calls.find((call) => call.stage === 'sanity')!.changes).toEqual({});
  });

  it('still asks the subtask stage when the merged tasks answer returns an empty array', async () => {
    // The tasks schema always includes subtasks: [], so the merged path used to
    // answer the subtask stage with "nothing" and its own prompt never ran.
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [{ parentTaskId: 't1', goal: '把工具擦干净再放回盒子' }] }),
      JSON.stringify({ changes: [] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    const subtasks = calls.find((call) => call.stage === 'subtasks')!;
    expect(subtasks.changes.a?.subtasksAdded?.[0]).toMatchObject({ parentTaskId: 'a1', status: 'pending' });
    expect(engine.prompts.some((prompt) => prompt.includes('新增小任务判断器'))).toBe(true);
  });

  it('skips the position model when every fact has no movement or place cue', async () => {
    const engine = new ScriptedEngine([]);
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲检查工具。', b: '乙留在房间。' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine, options: { localPosition: true } })
      .updates('g1', input);
    expect(outcome.value).toMatchObject({ stage: 'position', changes: {} });
    expect(engine.prompts).toHaveLength(0);
  });

  it('never invents a position for an actor whose fact has no destination', async () => {
    // 09's open request (4b1e turn 10): the lu fact is "路明非离开演习场" with no
    // destination. The position stage only reads the answer's own changes array;
    // a fact never becomes a position here, and an empty answer yields none.
    const engine = new ScriptedEngine([JSON.stringify({ changes: [] })]);
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲离开演习场。', b: '乙留在房间。' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine }).updates('g1#position', input);
    const call = outcome.value as UpdatesCall;
    expect(call.changes).toEqual({});
    const prompt = engine.prompts[0];
    // The fact is input to the judgement, but the stage cannot derive a place
    // from it: nothing in the prompt offers a destination for 离开.
    expect(prompt).toContain('甲离开演习场');
    expect(prompt).not.toContain('离开→');
  });

  it('drops a personality text that names a character or an item', async () => {
    // Real 0.6B (probe 04-six-stage-real-12): the accepted trait was
    // "护目镜戴好并确认镜片无裂纹" — the event again, compressed below the echo
    // threshold. A trait naming an item or a character is the event.
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ changes: [{ entityId: 'a', op: 'add', recordIds: [], text: '更会照顾工具' }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    expect(Object.keys(calls.find((call) => call.stage === 'personality')!.changes)).toEqual([]);
    const detail = outcome.evidence.detail as {
      stages?: { stage: string; rejectedPersonality?: { reason: string }[] }[];
    };
    expect(detail.stages?.find((row) => row.stage === 'personality')?.rejectedPersonality ?? [])
      .toEqual([{ entityId: 'a', reason: 'personality_names_entity' }]);
  });

  it('drops a personality text that keeps template angle brackets', async () => {
    // 09-turns20-pi g8-t2 actually committed "<自信且喜欢让计划听起来…>" as a trait.
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [{ characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] }], subtasks: [] }),
      JSON.stringify({ judgments: [{ characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '目标已达成。' }] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ changes: [{ entityId: 'a', op: 'add', recordIds: [], text: '<自信且喜欢让计划听起来毫不费力>' }] }),
    ]);
    const outcome = await createSettlementHandlers({ engine, options: { requireTaskSupport: true } })
      .updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    expect(Object.keys(calls.find((call) => call.stage === 'personality')!.changes)).toEqual([]);
    const detail = outcome.evidence.detail as {
      stages?: { stage: string; rejectedPersonality?: { reason: string }[] }[];
    };
    expect(detail.stages?.find((row) => row.stage === 'personality')?.rejectedPersonality ?? [])
      .toEqual([{ entityId: 'a', reason: 'personality_placeholder_text' }]);
  });

  it('does not ask the subtask stage on a time-scan point with no settled fact', async () => {
    // With no facts the grounding check had nothing to compare against, so the
    // only possible outcome on an automatic point was an invented goal. The
    // stage is skipped instead of spending 17 s on it (measured on the real 0.6B).
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ achieved: [], subtasks: [] }),
    ]);
    const outcome = await createSettlementHandlers({ engine })
      .updates('time_scan_1', { mode: 'time_scan', workingState: world(), results: {} } as never);
    const stages = (outcome.evidence.detail as { stages?: { stage: string; skipped?: string }[] }).stages ?? [];
    const subtasks = stages.find((row) => row.stage === 'subtasks');
    expect(subtasks?.skipped).toBe('no_facts_to_ground');
    expect(engine.prompts.filter((prompt) => prompt.includes('新增小任务'))).toEqual([]);
  });

  it('asks position and appearance in one call and reports them as two stages', async () => {
    // Both questions read the same facts and the same entity lines; the real 0.6B
    // spent 10.4 s + 9.1 s on two prefills of that material. One answer now
    // carries both halves, and the appearance stage reports the same changes
    // without a second call.
    const engine = new ScriptedEngine([
      JSON.stringify({
        positions: [{ entityId: 'a', containerId: 'hall' }],
        appearances: [{ entityId: 'a', op: 'add', recordIds: [], text: '袖口湿了一片。' }],
      }),
      JSON.stringify({ achieved: [], subtasks: [] }),
      JSON.stringify({ subtasks: [] }),
    ]);
    // A quiet third room, so the walk does not pull another character into view
    // (that case is covered by the leftover call below).
    const base = world();
    const withHall = buildInitialState({
      ...base.initial,
      locations: { ...base.initial.locations, hall: { id: 'hall', name: '门厅', parentLocationId: null, initialAppearance: '空着。' } },
    });
    const outcome = await createSettlementHandlers({ engine }).updates('g1', {
      groupId: 'g1', mode: 'group',
      results: { a: '甲走进门厅，袖口被雨打湿。', b: '乙留在房间。' },
      workingState: withHall,
    } as unknown as Json);
    const stages = (outcome.evidence.detail as { stages?: { stage: string; mergedWithPosition?: boolean; changedEntityIds?: string[] }[] }).stages ?? [];
    expect(stages.find((row) => row.stage === 'position')?.changedEntityIds).toEqual(['a']);
    const appearance = stages.find((row) => row.stage === 'appearance');
    expect(appearance?.mergedWithPosition).toBe(true);
    expect(appearance?.changedEntityIds).toEqual(['a']);
    // One prompt for both halves, and no second appearance question.
    expect(engine.prompts.filter((prompt) => prompt.includes('位置结算器'))).toHaveLength(1);
    expect(engine.prompts.filter((prompt) => prompt.includes('外貌结算器'))).toHaveLength(0);
    expect(engine.prompts[0]).toContain('第二部分：外貌');
    expect(engine.prompts[0]).toContain('袖口');

    // A legacy answer without an appearances key does not silently mean "no
    // change": the appearance stage asks its own question.
    const legacy = new ScriptedEngine([
      JSON.stringify({ changes: [{ entityId: 'a', containerId: 'far' }] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ achieved: [], subtasks: [] }),
      JSON.stringify({ subtasks: [] }),
    ]);
    const legacyOutcome = await createSettlementHandlers({ engine: legacy }).updates('g1', {
      groupId: 'g1', mode: 'group',
      results: { a: '甲退到远处。', b: '乙留在房间。' },
      workingState: world(),
    } as unknown as Json);
    const legacyStages = (legacyOutcome.evidence.detail as { stages?: { stage: string; mergedWithPosition?: boolean }[] }).stages ?? [];
    expect(legacyStages.find((row) => row.stage === 'appearance')?.mergedWithPosition).toBeUndefined();
    expect(legacy.prompts.filter((prompt) => prompt.includes('外貌结算器'))).toHaveLength(1);
  });

  it('carries the merged appearance half across split stage calls', async () => {
    // The controller splits the six stages into separate updates calls; the
    // merged position answer's appearance half used to die with that call and
    // the appearance stage re-asked a question already answered.
    const engine = new ScriptedEngine([
      JSON.stringify({ positions: [], appearances: [{ entityId: 'a', op: 'add', recordIds: [], text: '衣袖湿了一片。' }] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲站在房间里。', b: '乙留在房间。' },
    } as unknown as Json;
    const position = await handlers.updates('g1#position', input);
    expect((position.value as UpdatesCall).changes).toEqual({});
    const appearance = await handlers.updates('g1#appearance', { ...(input as Record<string, unknown>), stage: 'appearance' } as unknown as Json);
    expect((appearance.value as UpdatesCall).changes.a?.appearanceChanges?.[0]?.text).toBe('衣袖湿了一片。');
    expect(engine.prompts).toHaveLength(1);
    expect(engine.prompts[0]).toContain('第二部分：外貌');
  });

  it('applies a settled environment fact without asking the appearance model', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ operations: [] })]);
    const input = {
      ...(updatesInput(world(), 'appearance') as Record<string, unknown>),
      results: { a: '甲把盒子提开（达到目的）；环境=box:已被提开' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine }).updates('g1#appearance', input);
    expect((outcome.value as UpdatesCall).changes.box?.appearanceChanges?.[0]?.text).toBe('已被提开');
    const detail = (outcome.evidence.detail as { stageDetail?: { environmentPatches?: unknown[] } }).stageDetail;
    expect(detail?.environmentPatches).toEqual([{ entityId: 'box', text: '已被提开' }]);
  });

  it('does not patch an environment that the fact says failed', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ operations: [] })]);
    const input = {
      ...(updatesInput(world(), 'appearance') as Record<string, unknown>),
      results: { a: '甲没能把盒子提开（没有成功）；环境=box:已被提开' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine }).updates('g1#appearance', input);
    expect((outcome.value as UpdatesCall).changes.box).toBeUndefined();
  });

  it('keeps an existing appearance record when the answer adds another', async () => {
    const state = world();
    state.items.tool.appearanceChanges = [
      { id: 'appear_old', text: '旧划痕。', supersedes: [], sourcePointId: 'p0', sourceSequence: 1, active: true },
    ];
    const engine = new ScriptedEngine([
      JSON.stringify({ operations: [{ entityId: 'tool', op: 'add', recordIds: [], text: '新划痕。' }] }),
    ]);
    const input = {
      ...(updatesInput(state, 'appearance') as Record<string, unknown>),
      results: { a: '甲检查工具，发现了新划痕。' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine }).updates('g1#appearance', input);
    expect((outcome.value as UpdatesCall).changes.tool?.appearanceChanges?.[0]?.text).toBe('新划痕。');
    expect(outcome.error).toBeUndefined();
  });

  it('applies an env hint carried by a partial fact', async () => {
    const state = world();
    state.items.box.position = { containerId: 'room', slotId: null, relativeTo: null };
    const engine = new ScriptedEngine([JSON.stringify({ operations: [] })]);
    const input = {
      ...(updatesInput(state, 'appearance') as Record<string, unknown>),
      results: { a: '甲走到房间，把盒子拉下一半，挡住半边窗口。（只完成一部分）；环境=box:已被部分拉下' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine }).updates('g1#appearance', input);
    expect((outcome.value as UpdatesCall).changes.box?.appearanceChanges?.[0]?.text).toBe('已被部分拉下');
  });

  it('applies structured destinations without the position call', async () => {
    const engine = new ScriptedEngine([]);
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲走进远处。去向=a:far', b: '乙留在房间。' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine, options: { programScene: true } })
      .updates('g1#position', input);
    expect(engine.prompts).toEqual([]);
    expect((outcome.value as UpdatesCall).changes.a?.positionSet?.containerId).toBe('far');
    const stageDetail = (outcome.evidence.detail as { stageDetail?: { source?: string } }).stageDetail;
    expect(stageDetail?.source).toBe('program');
  });

  it('falls back to the LLM when a fact could change an appearance', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ changes: [] })]);
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲走进远处。去向=a:far', b: '乙的外套沾了泥。' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine, options: { programScene: true } })
      .updates('g1#position', input);
    expect(engine.prompts.length).toBeGreaterThan(0);
    expect((outcome.value as UpdatesCall).changes).toEqual({});
  });

  it('asks the small position question only for the moving entity', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [{ entityId: 'a', containerId: 'far' }] }),
      JSON.stringify({ changes: [] }),
    ]);
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲走进远处。', b: '乙留在房间。' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine, options: { localPosition: true } })
      .updates('g1#position', input);
    // b 的「留在房间」是确定无移动，不再问模型。
    expect(engine.prompts).toHaveLength(1);
    expect(engine.prompts[0]).toContain('只判断这个实体');
    expect((outcome.value as UpdatesCall).changes.a?.positionSet?.containerId).toBe('far');
    const stageDetail = (outcome.evidence.detail as { stageDetail?: { source?: string } }).stageDetail;
    expect(stageDetail?.source).toBe('local');
  });

  it('accepts a movement-head answer that the fact already supports, with no LLM call', async () => {
    const engine = new ScriptedEngine([]);
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲走进远处。', b: '乙留在房间。' },
    } as unknown as Json;
    const seen: { scanned: string[]; appearance: string[] }[] = [];
    const outcome = await createSettlementHandlers({
      engine,
      options: {
        microUpdates: (request) => {
          seen.push({ scanned: request.scanned, appearance: request.appearance });
          return { positions: [{ entityId: 'a', containerId: 'far' }] };
        },
      },
    }).updates('g1#position', input);
    const call = outcome.value as UpdatesCall;
    expect(call.changes.a?.positionSet?.containerId).toBe('far');
    expect(engine.prompts).toEqual([]);
    expect(seen).toHaveLength(1);
    expect(seen[0].scanned).toContain('a');
    const stageDetail = (outcome.evidence.detail as { stageDetail?: { source?: string; microMs?: number } }).stageDetail;
    expect(stageDetail?.source).toBe('micro');
    expect(stageDetail?.microMs).toBeGreaterThanOrEqual(0);
  });

  it('rejects a no-move micro answer when a fact walks, and falls back to the LLM', async () => {
    // A head false negative with a fact behind it must not silently keep the
    // old room: the missing-move check sends the stage to the LLM.
    const engine = new ScriptedEngine([JSON.stringify({ changes: [] })]);
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲走进远处。', b: '乙留在房间。' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({
      engine,
      options: { microUpdates: () => ({ positions: [] }) },
    }).updates('g1#position', input);
    expect((outcome.value as UpdatesCall).changes).toEqual({});
    expect(engine.prompts.length).toBeGreaterThan(0);
    const stageDetail = (outcome.evidence.detail as { stageDetail?: { microAbstain?: string } }).stageDetail;
    expect(stageDetail?.microAbstain).toBe('micro_position_rejected');
  });

  it('rejects a micro position that leaves a fact-backed walk unmoved', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ changes: [] })]);
    const input = {
      ...(updatesInput(world(), 'position') as Record<string, unknown>),
      results: { a: '甲走进远处。', b: '乙留在房间。' },
    } as unknown as Json;
    const outcome = await createSettlementHandlers({
      engine,
      options: { microUpdates: () => ({ positions: [{ entityId: 'b', containerId: 'far' }] }) },
    }).updates('g1#position', input);
    expect(engine.prompts.length).toBeGreaterThan(0);
    const stageDetail = (outcome.evidence.detail as { stageDetail?: { microAbstain?: string } }).stageDetail;
    expect(stageDetail?.microAbstain).toBe('micro_position_rejected');
  });

  it('reuses the micro appearance half instead of asking the appearance stage', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ achieved: [], subtasks: [] }),
      JSON.stringify({ subtasks: [] }),
    ]);
    const outcome = await createSettlementHandlers({
      engine,
      options: {
        microUpdates: () => ({
          positions: [],
          appearances: [{ entityId: 'a', op: 'add', recordIds: [], text: '外套湿了一片。' }],
        }),
      },
    }).updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    const appearance = calls.find((call) => call.stage === 'appearance')!;
    expect(appearance.changes.a?.appearanceChanges?.[0]?.text).toBe('外套湿了一片。');
    expect(engine.prompts.filter((prompt) => prompt.includes('外貌结算器'))).toHaveLength(0);
  });

  it('does not ask the tasks stage on a time-scan point whose goals are not about the clock', async () => {
    // The time-scan tasks prompt printed no task id (the fact shortlist is empty
    // without facts), so the stage could only answer "nothing changed" and still
    // cost 11.4 s on every automatic point. This world's goals are all actions
    // ("拿到工具"), so the point records the skip instead of paying for it.
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ achieved: [], subtasks: [] }),
    ]);
    const outcome = await createSettlementHandlers({ engine })
      .updates('time_scan_1', { mode: 'time_scan', workingState: world(), results: {} } as never);
    const stages = (outcome.evidence.detail as { stages?: { stage: string; skipped?: string }[] }).stages ?? [];
    // This fixture's clock touches no owner at all; a world that does list
    // owners records no_time_triggered_task instead (probe 04-timescan-skip).
    expect(['no_affected_tasks', 'no_time_triggered_task']).toContain(stages.find((row) => row.stage === 'tasks')?.skipped);
    expect(engine.prompts.filter((prompt) => prompt.includes('任务判定器'))).toEqual([]);

    // A goal that is about time passing still gets its call.
    const clocked = world();
    clocked.characters.a.tasks.a1 = { ...clocked.characters.a.tasks.a1, goal: '等到午夜' };
    const clockEngine = new ScriptedEngine([
      JSON.stringify({ achieved: [], subtasks: [] }),
      JSON.stringify({ subtasks: [] }),
    ]);
    const clockOutcome = await createSettlementHandlers({ engine: clockEngine })
      .updates('time_scan_2', { mode: 'time_scan', workingState: clocked, results: {} } as never);
    const clockStages = (clockOutcome.evidence.detail as { stages?: { stage: string; skipped?: string }[] }).stages ?? [];
    expect(clockStages.find((row) => row.stage === 'tasks')?.skipped).toBeUndefined();
  });

  it('does not ask the tasks stage when no pending goal shares wording with the facts', async () => {
    // 4.1k 字提示、每次约 10 s；事实与所有待办目标零重叠时，提示里没有任何任务编号，
    // 调用只可能回“无变化”。新增目标由 subtasks 阶段独立判断。
    const engine = new ScriptedEngine([JSON.stringify({ subtasks: [] })]);
    const outcome = await createSettlementHandlers({
      engine,
      options: { microUpdates: () => ({ positions: [], appearances: [] }) },
    }).updates('g1', { ...(updatesInput() as Record<string, unknown>), results: { a: '甲伸了个懒腰。' } } as unknown as Json);
    const stages = (outcome.evidence.detail as { stages?: { stage: string; skipped?: string }[] }).stages ?? [];
    expect(stages.find((row) => row.stage === 'tasks')?.skipped).toBe('no_shortlisted_task');
    expect(engine.prompts.filter((prompt) => prompt.includes('任务判定器'))).toEqual([]);
  });

  it('drops the redundant text on a keep/remove row instead of failing the point', async () => {
    // 09's open request: "keep cannot add text for spare_mag1" refused a turn
    // 88.5 s in. The op is unambiguous; the text is redundant and never applied.
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [
        { entityId: 'tool', op: 'keep', recordIds: [], text: '表面沾了灰' },
        { entityId: 'tool', op: 'add', recordIds: [], text: '把手缠了布条' },
      ] }),
    ]);
    const outcome = await createSettlementHandlers({ engine }).updates('g1#appearance', updatesInput(world(), 'appearance'));
    const call = outcome.value as UpdatesCall;
    expect(call.changes.tool?.appearanceChanges?.map((change) => change.text)).toEqual(['把手缠了布条']);
    const detail = outcome.evidence.detail as {
      stageDetail?: { lenientDrops?: { entityId: string; op: string; droppedText: string }[] };
    };
    expect(detail.stageDetail?.lenientDrops ?? []).toEqual([{ entityId: 'tool', op: 'keep', droppedText: '表面沾了灰' }]);
  });

  it('does not re-achieve an already achieved task', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ decisions: [
        { characterId: 'a', achieved: [] },
        { characterId: 'b', achieved: [] },
        { characterId: 'off', achieved: [] },
      ] }),
      JSON.stringify({ subtasks: [] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1', updatesInput());
    const calls = outcome.value as UpdatesCall[];
    expect(calls[2].changes).toEqual({});
    expect(engine.prompts.filter((prompt) => prompt.includes('个性变化判断器'))).toHaveLength(0);
    expect(engine.prompts.filter((prompt) => prompt.includes('理智重算器'))).toHaveLength(0);
  });

  it('skips position/appearance on a time scan, scans every task, and keeps sanity empty when personality stays unchanged', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ decisions: [
        { characterId: 'a', achieved: ['a1'] },
        { characterId: 'b', achieved: [] },
        { characterId: 'off', achieved: [] },
      ] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ operations: [
        { entityId: 'a', op: 'keep', recordIds: [], text: null },
        { entityId: 'b', op: 'keep', recordIds: [], text: null },
        { entityId: 'c', op: 'keep', recordIds: [], text: null },
        { entityId: 'off', op: 'keep', recordIds: [], text: null },
      ] }),
    ]);
    const timeWorld = world();
    timeWorld.characters.a.tasks.a1.goal = '在天亮前拿到工具';
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('time_scan:p1', { ...(updatesInput(timeWorld, undefined, 'time_scan') as Record<string, unknown>), workingState: timeWorld } as unknown as Json);
    const calls = outcome.value as UpdatesCall[];
    expect(calls[0].changes).toEqual({});
    expect(calls[1].changes).toEqual({});
    expect(calls[2].changes.a.tasksAchieved).toEqual(['a1']);
    expect(calls[4].changes).toEqual({});
    expect(calls[5].changes).toEqual({});
    expect(engine.prompts.every((prompt) => !prompt.includes('位置结算器'))).toBe(true);
    expect(engine.prompts.every((prompt) => !prompt.includes('外貌结算器'))).toBe(true);
    expect(engine.prompts.some((prompt) => prompt.includes('理智重算器'))).toBe(false);
  });

  it('defers a failed sanity recalculation to current values without dropping tasks', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [] }),
      JSON.stringify({ operations: [] }),
      JSON.stringify({ decisions: [
        { characterId: 'a', achieved: ['a1'] },
        { characterId: 'b', achieved: [] },
        { characterId: 'off', achieved: [] },
      ] }),
      JSON.stringify({ subtasks: [] }),
      JSON.stringify({ operations: [
        { entityId: 'a', op: 'add', recordIds: [], text: '更愿意相信同伴' },
        { entityId: 'b', op: 'keep', recordIds: [], text: null },
        { entityId: 'c', op: 'keep', recordIds: [], text: null },
        { entityId: 'off', op: 'keep', recordIds: [], text: null },
      ] }),
      JSON.stringify({ sanity: [] }),
      JSON.stringify({ sanity: [] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1', updatesInput());
    expect(outcome.value).not.toBeNull();
    expect(outcome.error).toBeUndefined();
    const calls = outcome.value as UpdatesCall[];
    expect(calls.find((call) => call.stage === 'tasks')!.changes.a.tasksAchieved).toEqual(['a1']);
    expect(calls.find((call) => call.stage === 'personality')!.changes.a.personalityChanges).toHaveLength(1);
    expect(calls.find((call) => call.stage === 'sanity')!.changes.a.sanitySet).toBe(60);
  });

  it('returns one UpdatesCall for a split stage and uses the batch task achievement for personality', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ decisions: [
        { characterId: 'a', achieved: ['a1'] },
        { characterId: 'b', achieved: [] },
        { characterId: 'off', achieved: [] },
      ] }),
      JSON.stringify({ operations: [
        { entityId: 'a', op: 'keep', recordIds: [], text: null },
        { entityId: 'b', op: 'keep', recordIds: [], text: null },
        { entityId: 'c', op: 'keep', recordIds: [], text: null },
        { entityId: 'off', op: 'keep', recordIds: [], text: null },
      ] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const state = world();
    const tasks = await handlers.updates('g1#tasks', updatesInput(state, 'tasks'));
    expect(Array.isArray(tasks.value)).toBe(false);
    const taskCall = tasks.value as UpdatesCall;
    expect(taskCall.stage).toBe('tasks');
    expect(taskCall.changes.a.tasksAchieved).toEqual(['a1']);
    const afterTasks = projectStage(state, 'tasks', taskCall.changes);
    const personality = await handlers.updates('g1#personality', updatesInput(afterTasks, 'personality'));
    expect(Array.isArray(personality.value)).toBe(false);
    expect(engine.prompts.filter((prompt) => prompt.includes('个性变化判断器'))).toHaveLength(1);
    const sanity = await handlers.updates('g1#sanity', updatesInput(afterTasks, 'sanity'));
    expect(Array.isArray(sanity.value)).toBe(false);
    expect(engine.prompts.filter((prompt) => prompt.includes('理智重算器'))).toHaveLength(0);
  });
});

describe('continuation', () => {
  const progress = (amount = 59): Json[] => [{
    pointId: 'p1',
    timeAdvance: { boundary: 'elapsed', duration: { amount: 1, unit: 'minute' } },
    entityDeltas: { a: { entityId: 'a', sanitySet: amount } },
  }];

  it('continues when a candidate is likely and related', async () => {
    const engine = new ScriptedEngine([continueProposal(), continueJudgment()]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect(outcome.value).toEqual({
      kind: 'continue', closedBy: 'model', cancelReason: null,
      candidateCharacterIds: ['b'], nextRoundId: expect.any(String),
    });
    expect((outcome.value as { nextRoundId: string }).nextRoundId).not.toBe('r1');
    expect((outcome.evidence.detail as { decision: string }).decision).toBe('continue');
  });

  it('continues from the micro port without a language-model call', async () => {
    const engine = new ScriptedEngine([]);
    let requests = 0;
    const handlers = createSettlementHandlers({
      engine,
      options: {
        microContinuation: async (request) => {
          requests += 1;
          expect(request.trigger).toBe('automatic');
          expect(request.history).toEqual([]);
          const row = {
            characterId: 'b', text: '乙走向门口。', category: 'move',
            scores: { novelty: 0.9, unfinished: 0.9, necessity: 0.9, intervene: 0.1 },
            repeat: 'new' as const,
          };
          return { decision: 'continue', reason: 'novel_unfinished_necessary', candidates: [row], accepted: [row], rejected: [] };
        },
      },
    });
    const input = continuationInput(progress()) as Record<string, unknown>;
    input.roundProgress = { ...(input.roundProgress as object), worldDigest: 'd1' };
    const outcome = await handlers.continuation('r1', input as Json);
    expect(requests).toBe(1);
    expect(outcome.value).toMatchObject({ kind: 'continue', candidateCharacterIds: ['b'] });
    expect(engine.prompts).toHaveLength(0);
    expect((outcome.evidence.detail as { source: string }).source).toBe('micro');
  });

  it('hands back from the micro port without a language-model call', async () => {
    const engine = new ScriptedEngine([]);
    const handlers = createSettlementHandlers({
      engine,
      options: {
        microContinuation: () => ({
          decision: 'handback', reason: 'no_necessary_followup',
          candidates: [], accepted: [], rejected: [],
        }),
      },
    });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect(outcome.value).toEqual({ kind: 'handback', closedBy: 'model', cancelReason: null });
    expect((outcome.evidence.detail as { source: string; reason: string }).source).toBe('micro');
    expect((outcome.evidence.detail as { reason: string }).reason).toBe('no_necessary_followup');
    expect(engine.prompts).toHaveLength(0);
  });

  it('tags a direct-rule continuation as rule in task evidence', async () => {
    const engine = new ScriptedEngine([]);
    const seen: Array<{ task: string; source?: string }> = [];
    const row = {
      characterId: 'b', text: '乙走向门口。', category: 'move',
      scores: { novelty: 1, unfinished: 1, necessity: 1, intervene: 0 },
      repeat: 'new' as const,
    };
    const handlers = createSettlementHandlers({
      engine,
      options: {
        onTask: (task, _key, detail) => seen.push({ task, source: detail.source }),
        microContinuation: () => ({
          decision: 'continue', reason: 'novel_unfinished_necessary', source: 'rule',
          candidates: [row], accepted: [row], rejected: [],
        }),
      },
    });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect((outcome.value as { kind: string }).kind).toBe('continue');
    expect(seen).toContainEqual({ task: 'continuation', source: 'rule' });
    expect((outcome.evidence.detail as { source: string }).source).toBe('rule');
  });

  it('turns a micro continue with only invalid rows into a port handback', async () => {
    const engine = new ScriptedEngine([]);
    const handlers = createSettlementHandlers({
      engine,
      options: {
        microContinuation: () => ({
          decision: 'continue', reason: 'novel_unfinished_necessary',
          candidates: [], accepted: [{ characterId: 'a', text: '甲自己行动。', category: 'move', scores: { novelty: 1, unfinished: 1, necessity: 1, intervene: 0 }, repeat: 'new' }],
          rejected: [],
        }),
      },
    });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect(outcome.value).toEqual({ kind: 'handback', closedBy: 'model', cancelReason: null });
    expect((outcome.evidence.detail as { reason: string }).reason).toBe('micro_no_eligible_candidate');
    expect(engine.prompts).toHaveLength(0);
  });

  it('falls back to the language model when the micro port abstains', async () => {
    const engine = new ScriptedEngine([continueProposal(), continueJudgment()]);
    const handlers = createSettlementHandlers({ engine, options: { microContinuation: () => null } });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect((outcome.value as { kind: string }).kind).toBe('continue');
    expect(engine.prompts).toHaveLength(2);
    expect((outcome.evidence.detail as { source?: string }).source).toBeUndefined();
  });

  it('stops a micro repeat under an unchanged world as a policy stop', async () => {
    const engine = new ScriptedEngine([]);
    const row = {
      characterId: 'b', text: '乙守住门口。', category: 'guard',
      scores: { novelty: 0.9, unfinished: 0.9, necessity: 0.9, intervene: 0.1 },
      repeat: 'new' as const,
    };
    const handlers = createSettlementHandlers({
      engine,
      options: {
        microContinuation: () => ({
          decision: 'continue', reason: 'novel_unfinished_necessary', candidates: [row], accepted: [row], rejected: [],
        }),
      },
    });
    const first = continuationInput(progress()) as Record<string, unknown>;
    first.roundProgress = { ...(first.roundProgress as object), worldDigest: 'd1' };
    expect((await handlers.continuation('r1', first as Json)).value).toMatchObject({ kind: 'continue' });
    const second = continuationInput(progress()) as Record<string, unknown>;
    second.roundProgress = { ...(second.roundProgress as object), worldDigest: 'd1' };
    const stopped = await handlers.continuation('r2', second as Json);
    expect(stopped.value).toBeNull();
    expect(stopped.error).toBe('continuation_policy_repeated_candidate');
    expect(engine.prompts).toHaveLength(0);
  });

  it('accepts candidateId judgments from the constrained schema', async () => {
    const engine = new ScriptedEngine([
      continueProposal(),
      JSON.stringify({ judgments: [{ candidateId: 'c1', likely: true, related: true, reason: '主角自己的下一步。' }] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect((outcome.value as { kind: string }).kind).toBe('continue');
  });

  it('hands back when the model proposes no candidate', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ candidates: [] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect(outcome.value).toEqual({ kind: 'handback', closedBy: 'model', cancelReason: null });
    expect((outcome.evidence.detail as { reason: string }).reason).toBe('model_no_candidate');
    expect(engine.prompts).toHaveLength(1);
  });

  it('does not use a default call cap: three progressing chains all continue', async () => {
    const engine = new ScriptedEngine([
      continueProposal('乙继续向前走。'), continueJudgment('乙继续向前走。'),
      continueProposal('乙推开门。'), continueJudgment('乙推开门。'),
      continueProposal('乙走进门里。'), continueJudgment('乙走进门里。'),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const outcomes = [];
    for (let index = 0; index < 3; index += 1) {
      outcomes.push(await handlers.continuation(`r${index + 1}`, continuationInput(progress(59 - index), `r${index + 1}`)));
    }
    expect(outcomes.map((outcome) => (outcome.value as { kind: string }).kind)).toEqual(['continue', 'continue', 'continue']);
    expect((outcomes[2].evidence.detail as { policy: { continues: number } }).policy.continues).toBe(3);
    expect(continuationPolicy.maxAutoContinuations).toBeNull();
  });

  it('stops a no-progress chain as a policy stop, never as a model handback', async () => {
    const engine = new ScriptedEngine([
      continueProposal('乙继续向前走。'), continueJudgment('乙继续向前走。'),
      continueProposal('乙停下来听。'), continueJudgment('乙停下来听。'),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const first = await handlers.continuation('r1', continuationInput([]));
    const second = await handlers.continuation('r2', continuationInput([]));
    expect((first.value as { kind: string }).kind).toBe('continue');
    // The transport records every handback as closedBy:'model'; a policy stop
    // therefore must carry no conclusion value at all.
    expect(second.value).toBeNull();
    expect(second.error).toBe('continuation_policy_no_progress');
    const detail = second.evidence.detail as { decision: string; policy: { anomaly: boolean } };
    expect(detail.decision).toBe('policy_stop');
    expect(detail.policy.anomaly).toBe(false);
    expect(continuationPolicy.noProgressRounds).toBe(2);
  });

  it('stops the second identical accepted candidate instead of spending another group', async () => {
    const engine = new ScriptedEngine([
      continueProposal('乙继续向前走。'), continueJudgment('乙继续向前走。'),
      continueProposal('乙继续向前走。'), continueJudgment('乙继续向前走。'),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const first = await handlers.continuation('r1', continuationInput(progress(59)));
    const second = await handlers.continuation('r2', continuationInput(progress(58)));
    expect((first.value as { kind: string }).kind).toBe('continue');
    expect(second.value).toBeNull();
    expect(second.error).toBe('continuation_policy_repeated_candidate');
    expect((second.evidence.detail as { decision: string }).decision).toBe('policy_stop');
    expect(continuationPolicy.repeatRounds).toBe(2);
  });

  it('rejects a task-goal restatement before it becomes an automatic action', async () => {
    const state = world();
    state.characters.b.tasks.b2 = {
      id: 'b2', ownerId: 'b', parentTaskId: null,
      goal: '让甲的行动有掩护，而不被看见', status: 'pending',
    };
    const engine = new ScriptedEngine([continueProposal('让甲的行动有掩护，而不被看见')]);
    const handlers = createSettlementHandlers({ engine });
    const input = { ...(continuationInput([]) as Record<string, unknown>), workingState: state } as unknown as Json;
    const outcome = await handlers.continuation('r1', input);
    expect(outcome.value).toBeNull();
    expect(outcome.error).toBe('continuation_policy_abstract_task_goal');
    const detail = outcome.evidence.detail as {
      decision: string;
      policy: { reason: string };
      rejectedCandidates: { reason: string; text: string }[];
    };
    expect(detail.decision).toBe('policy_stop');
    expect(detail.policy.reason).toBe('abstract_task_goal');
    expect(detail.rejectedCandidates).toHaveLength(1);
    expect(detail.rejectedCandidates[0]?.reason).toBe('abstract_task_goal');
    // The proposal was the only model call: no judgment was spent proving a
    // task goal is executable.
    expect(engine.prompts).toHaveLength(1);
  });

  it('does not treat a filled positionSet without actual round evidence as progress', async () => {
    const engine = new ScriptedEngine([
      continueProposal('乙继续向前走。'), continueJudgment('乙继续向前走。'),
      continueProposal('乙停下来听。'), continueJudgment('乙停下来听。'),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const withPosition = (roundId: string): Json => {
      const input = continuationInput([{
        pointId: 'p1',
        entityDeltas: { b: { positionSet: { containerId: 'far', slotId: null, relativeTo: null } } },
      }], roundId) as Record<string, unknown>;
      // The position field is filled, but the handler has no before/after
      // evidence. The old field check would call this progress; it must not.
      delete input.roundProgress;
      return input as unknown as Json;
    };
    const first = await handlers.continuation('r1', withPosition('r1'));
    expect((first.value as { kind: string }).kind).toBe('continue');
    const second = await handlers.continuation('r2', withPosition('r2'));
    expect(second.value).toBeNull();
    expect(second.error).toBe('continuation_policy_no_progress');
  });

  it('counts a real new action/fact but not a repeated position assignment', () => {
    const policy = createContinuationPolicy();
    const same = progressEvidence(false, 'no_change');
    const reading = progressEvidence(true, 'new_action');
    expect(policy.observe([], [{ characterId: 'b', text: '乙继续向前走。' }], same, 'automatic').allow).toBe(true);
    // The first observation had no actual progress; the second different
    // action does, so the streak resets instead of deleting the action.
    expect(policy.observe([], [{ characterId: 'b', text: '乙低头看盒子。' }], reading, 'automatic').allow).toBe(true);
    expect(policy.observe([], [{ characterId: 'b', text: '乙抬头看门。' }], reading, 'automatic').allow).toBe(true);
    expect(policy.observe([], [{ characterId: 'b', text: '乙退到墙边。' }], reading, 'automatic').allow).toBe(true);
  });

  it('stops a consumed candidate even after a different candidate in between', () => {
    const policy = createContinuationPolicy();
    const reading = progressEvidence(true, 'new_action');
    const a = { characterId: 'b', text: '乙继续向前走。' };
    const b = { characterId: 'b', text: '乙低头看盒子。' };
    expect(policy.observe([], [a], reading, 'automatic').allow).toBe(true);
    expect(policy.observe([], [b], reading, 'automatic').allow).toBe(true);
    const third = policy.observe([], [a], reading, 'automatic');
    expect(third.allow).toBe(false);
    expect(third.reason).toBe('repeated_candidate');
    expect(third.consumedCount).toBe(2);
  });

  it('does not count the player round in the automatic no-progress streak', () => {
    const policy = createContinuationPolicy();
    const same = progressEvidence(false, 'no_change');
    const a = { characterId: 'b', text: '乙继续向前走。' };
    const b = { characterId: 'b', text: '乙低头看盒子。' };
    const c = { characterId: 'b', text: '乙退到墙边。' };
    expect(policy.observe([], [a], same, 'player').allow).toBe(true);
    expect(policy.observe([], [b], same, 'automatic').allow).toBe(true);
    const third = policy.observe([], [c], same, 'automatic');
    expect(third.allow).toBe(false);
    expect(third.reason).toBe('no_progress');
  });

  it('resets consumed identity at the start of a new submission', () => {
    const policy = createContinuationPolicy();
    const a = { characterId: 'b', text: '乙继续向前走。' };
    const reading = progressEvidence(true, 'new_action');
    expect(policy.observe([], [a], reading, 'automatic').allow).toBe(true);
    expect(policy.observe([], [a], reading, 'automatic').allow).toBe(false);
    policy.reset();
    expect(policy.observe([], [a], reading, 'automatic').allow).toBe(true);
    expect(policy.observe([], [{ characterId: 'b', text: '乙停车。' }], reading, 'automatic').allow).toBe(true);
    expect(policy.observe([], [{ characterId: 'b', text: '乙后退。' }], reading, 'automatic').allow).toBe(true);
  });

  it('turns a configured 0 call cap into a policy stop, not a model handback', async () => {
    const engine = new ScriptedEngine([continueProposal(), continueJudgment()]);
    const handlers = createSettlementHandlers({ engine, options: { continuation: { maxAutoContinuations: 0 } } });
    const outcome = await handlers.continuation('r1', continuationInput(progress(59)));
    expect(outcome.value).toBeNull();
    expect(outcome.error).toBe('continuation_policy_safety_cap');
    const detail = outcome.evidence.detail as { decision: string; anomaly: boolean; policy: { reason: string } };
    expect(detail.decision).toBe('policy_stop');
    expect(detail.anomaly).toBe(true);
    expect(detail.policy.reason).toBe('safety_cap');
    // The model still ran: the cap is a program stop, not a skipped judgement.
    expect(engine.prompts).toHaveLength(2);
  });

  it('drops a protagonist candidate: the player owns the protagonist action', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ candidates: [{ characterId: 'a', text: '甲自己继续向前走。' }] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect(outcome.value).toEqual({ kind: 'handback', closedBy: 'model', cancelReason: null });
    const detail = outcome.evidence.detail as { reason: string; rejectedCandidates: { reason: string }[] };
    expect(detail.reason).toBe('no_eligible_candidate');
    expect(detail.rejectedCandidates[0].reason).toBe('protagonist_action_belongs_to_player');
    // The judgment call is not spent on an ineligible candidate.
    expect(engine.prompts).toHaveLength(1);
    expect(engine.prompts[0]).toContain('主角自己的下一步由玩家决定');
  });

  it('drops a candidate who is outside the protagonist scene', async () => {
    const packet = continuationInput(progress());
    (packet as unknown as { workingState: ReturnType<typeof world> }).workingState = world({ farOnly: true });
    const engine = new ScriptedEngine([JSON.stringify({ candidates: [{ characterId: 'b', text: '乙在远处继续向前走。' }] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', packet);
    expect(outcome.value).toEqual({ kind: 'handback', closedBy: 'model', cancelReason: null });
    const detail = outcome.evidence.detail as { reason: string; rejectedCandidates: { reason: string }[] };
    expect(detail.reason).toBe('no_eligible_candidate');
    expect(detail.rejectedCandidates[0].reason).toBe('character_outside_protagonist_scene');
  });

  it('surfaces a model failure as no candidate, never as a handback', async () => {
    const engine = new ScriptedEngine([new Error('engine offline'), new Error('engine offline')]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', continuationInput(progress()));
    expect(outcome.value).toBeNull();
    expect(outcome.error).toContain('engine offline');
    expect(outcome.evidence.detail).toMatchObject({ decision: 'failed' });
  });

  it('rejects a stale head instead of deciding on mismatched round changes', async () => {
    const engine = new ScriptedEngine([]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', continuationInput(progress(), 'r1', 'other_point'));
    expect(outcome.value).toBeNull();
    expect(outcome.error).toContain('continuation_head_mismatch');
    expect(engine.prompts).toHaveLength(0);
  });
});

describe('affected-dependency projection', () => {
  function partialInput(stage: UpdatesStage, results: Record<string, string>, mode: 'group' | 'time_scan' = 'group') {
    return { ...(updatesInput(world(), stage, mode) as Record<string, unknown>), results } as unknown as Json;
  }

  it('only asks the affected owners and leaves off-screen tasks with an audit basis', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ unchanged: ['a', 'b'], achieved: [] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1#tasks', partialInput('tasks', { a: '甲把工具推进盒子，乙在旁边看着。' }));
    expect(outcome.value).not.toBeNull();
    const call = outcome.value as UpdatesCall;
    expect(call.changes.off).toBeUndefined();
    const prompt = engine.prompts[0];
    expect(prompt).toContain('id=a');
    expect(prompt).toContain('id=b');
    expect(prompt).not.toContain('id=off');
    expect(prompt).toContain('程序已按依赖投影保留其余 1 条任务');
    const detail = outcome.evidence.detail as { taskScope: {
      mode: string; characters: number; taskRows: number; achievedCharacters: number;
      affectedCharacters: number; affectedTaskIds: string[]; unaffectedTaskIds: string[];
      unaffectedCharacters: string[]; unaffectedBasis: string; assertedUnchanged: number;
    } };
    expect(detail.taskScope).toMatchObject({
      mode: 'affected_projection',
      characters: 3,
      taskRows: 4,
      affectedCharacters: 2,
      unaffectedTaskIds: ['off1'],
      unaffectedCharacters: ['off'],
      unaffectedBasis: 'owner_and_goal_outside_point',
      assertedUnchanged: 3,
    });
    expect(detail.taskScope.affectedTaskIds).toEqual(['a1', 'a2', 'b1']);
  });

  it('includes an off-screen owner when the settled fact names that owner', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ unchanged: [], achieved: [{ characterId: 'off', tasks: [{ taskId: 'off1', basis: 'f1' }] }] }), JSON.stringify({ judgments: [{ characterId: 'off', taskId: 'off1', satisfied: 'yes', reason: '事实满足条件。' }] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1#tasks', partialInput('tasks', { off: '远处传来丙的喊声，他仍在等待。' }));
    expect(outcome.value).not.toBeNull();
    const call = outcome.value as UpdatesCall;
    expect(call.changes.off?.tasksAchieved).toEqual(['off1']);
    expect(engine.prompts[0]).toContain('id=off');
    expect(engine.prompts[0]).not.toContain('id=b');
  });

  it('drops a position delta that only repeats the current position', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ changes: [
      { entityId: 'a', containerId: 'room', slotId: null, relativeTo: null },
    ] })]);
    const outcome = await createSettlementHandlers({ engine }).updates('g1#position', updatesInput(world(), 'position'));
    expect(outcome.value).not.toBeNull();
    expect((outcome.value as UpdatesCall).changes).toEqual({});
    const detail = outcome.evidence.detail as { stageDetail: { droppedNoopEntityIds?: string[] } };
    expect(detail.stageDetail.droppedNoopEntityIds).toEqual(['a']);
  });

  it('a global fact keeps every task in the prompt', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ unchanged: ['a', 'b', 'off'], achieved: [] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1#tasks', partialInput('tasks', { a: '全城广播响起，演习区所有人停止。' }));
    expect(outcome.value).not.toBeNull();
    const prompt = engine.prompts[0];
    for (const id of ['a', 'b', 'off']) expect(prompt).toContain(`id=${id}`);
    const detail = outcome.evidence.detail as { taskScope: { affectedCharacters: number } };
    expect(detail.taskScope.affectedCharacters).toBe(3);
  });

  it('a time scan still includes explicit time-condition tasks', async () => {
    const timeWorld = world();
    timeWorld.characters.a.tasks.a1.goal = '在天亮前拿到工具';
    const engine = new ScriptedEngine([JSON.stringify({ unchanged: ['a'], achieved: [] })]);
    const handlers = createSettlementHandlers({ engine });
    const input = { ...(partialInput('tasks', {}, 'time_scan') as Record<string, unknown>), workingState: timeWorld } as unknown as Json;
    const outcome = await handlers.updates('g1#tasks', input);
    expect(outcome.value).not.toBeNull();
    expect(engine.prompts[0]).toContain('id=a');
    expect(engine.prompts[0]).not.toContain('id=b');
    expect(engine.prompts[0]).not.toContain('id=off');
  });

  it('includes an off-screen task whose goal names a fact entity (indirect dependency)', async () => {
    const indirect = world();
    indirect.characters.off.tasks.off1.goal = '把工具收进盒子';
    const engine = new ScriptedEngine([JSON.stringify({ unchanged: ['a', 'b', 'off'], achieved: [] })]);
    const input = { ...(partialInput('tasks', { a: '甲把工具推进盒子。' }) as Record<string, unknown>), workingState: indirect } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine }).updates('g1#tasks', input);
    expect(outcome.value).not.toBeNull();
    expect(engine.prompts[0]).toContain('id=off');
    const detail = outcome.evidence.detail as { taskScope: { affectedTaskIds: string[]; unaffectedTaskIds: string[] } };
    expect(detail.taskScope.affectedTaskIds).toContain('off1');
    expect(detail.taskScope.unaffectedTaskIds).not.toContain('off1');
  });

  it('includes an off-screen time-condition task when the fact states elapsed time', async () => {
    const timeWorld = world();
    timeWorld.characters.off.tasks.off1.goal = '在天亮前回来';
    const engine = new ScriptedEngine([JSON.stringify({ unchanged: ['a', 'b', 'off'], achieved: [] })]);
    const input = { ...(partialInput('tasks', { a: '几分钟后，甲把工具推进盒子。' }) as Record<string, unknown>), workingState: timeWorld } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine }).updates('g1#tasks', input);
    expect(outcome.value).not.toBeNull();
    expect(engine.prompts[0]).toContain('id=off');
    const detail = outcome.evidence.detail as { taskScope: { affectedTaskIds: string[] } };
    expect(detail.taskScope.affectedTaskIds).toContain('off1');
  });

  it('includes the family closure of an affected parent task', async () => {
    const family = world();
    family.characters.a.tasks.a3 = { id: 'a3', ownerId: 'a', parentTaskId: 'a1', goal: '打开工具盒', status: 'pending' };
    const engine = new ScriptedEngine([JSON.stringify({ unchanged: ['a', 'b'], achieved: [] })]);
    const input = { ...(partialInput('tasks', { a: '甲把工具推进盒子。' }) as Record<string, unknown>), workingState: family } as unknown as Json;
    const outcome = await createSettlementHandlers({ engine }).updates('g1#tasks', input);
    expect(outcome.value).not.toBeNull();
    const detail = outcome.evidence.detail as { taskScope: { affectedTaskIds: string[]; unaffectedTaskIds: string[]; taskRows: number } };
    expect(detail.taskScope.affectedTaskIds).toContain('a3');
    expect(detail.taskScope.unaffectedTaskIds).not.toContain('a3');
    expect(detail.taskScope.taskRows).toBe(5);
  });

  it('projects position and appearance to actors, scene and fact entities', async () => {
    const positionEngine = new ScriptedEngine([JSON.stringify({ changes: [] })]);
    const position = await createSettlementHandlers({ engine: positionEngine }).updates('g1#position', partialInput('position', { a: '甲把工具推进盒子。' }));
    expect(position.value).not.toBeNull();
    const positionPrompt = positionEngine.prompts[0];
    expect(positionPrompt).toContain('tool=工具@room');
    expect(positionPrompt).toContain('room=房间');
    expect(positionPrompt).not.toContain('id=off');
    const positionDetail = position.evidence.detail as { stageDetail: { positionScope: { affectedEntityIds: string[]; unaffectedEntityIds: string[] } } };
    expect(positionDetail.stageDetail.positionScope.affectedEntityIds).toContain('a');
    expect(positionDetail.stageDetail.positionScope.unaffectedEntityIds).toContain('off');

    const appearanceEngine = new ScriptedEngine([JSON.stringify({ operations: [] })]);
    const appearance = await createSettlementHandlers({ engine: appearanceEngine }).updates('g1#appearance', partialInput('appearance', { a: '甲把工具推进盒子。' }));
    expect(appearance.value).not.toBeNull();
    const appearancePrompt = appearanceEngine.prompts[0];
    expect(appearancePrompt).toContain('id=tool');
    expect(appearancePrompt).toContain('id=room');
    expect(appearancePrompt).not.toContain('id=off');
    const appearanceDetail = appearance.evidence.detail as { stageDetail: { appearanceScope: { affectedEntityIds: string[]; unaffectedEntityIds: string[] } } };
    expect(appearanceDetail.stageDetail.appearanceScope.unaffectedEntityIds).toContain('off');
  });
});

describe('real failed-output shapes (09 product run)', () => {
  it('repairs a task answer that skips a whole character, then covers every character', async () => {
    const partial = JSON.stringify({ decisions: [
      { characterId: 'a', achieved: ['a1'] },
      { characterId: 'b', achieved: [] },
    ] });
    const full = JSON.stringify({ decisions: [
      { characterId: 'a', achieved: ['a1'] },
      { characterId: 'b', achieved: [] },
      { characterId: 'off', achieved: ['off1'] },
    ] });
    const engine = new ScriptedEngine([partial, full]);
    // Roster-contract arm: this is the policy that requires every character to
    // be named. The product default ('achieved') applies unchanged instead.
    const handlers = createSettlementHandlers({ engine, options: { tasksContract: 'roster' } });
    const outcome = await handlers.updates('g1#tasks', updatesInput(world(), 'tasks'));
    expect(outcome.value).not.toBeNull();
    const call = outcome.value as UpdatesCall;
    expect(call.changes.a?.tasksAchieved).toEqual(['a1']);
    expect(call.changes.off?.tasksAchieved).toEqual(['off1']);
    expect(engine.prompts).toHaveLength(2);
    expect(engine.prompts[1]).toContain('task character coverage incomplete: 2/3; missing off');
    expect(engine.prompts[1]).toContain('每个有任务的人物必须出现一次');
    // The first prompt already carries a copyable row for every required
    // character, so a format-copying model still answers all of them.
    for (const id of ['a', 'b', 'off']) expect(engine.prompts[0]).toContain(`\"${id}\"`);
    const detail = outcome.evidence.detail as { taskScope: { mode: string; characters: number; taskRows: number; assertedUnchanged: number } };
    expect(detail.taskScope).toMatchObject({
      mode: 'affected_projection', characters: 3, taskRows: 4, assertedUnchanged: 2, excluded: [], emptyCharacters: 1,
      achievedByCharacter: [{ characterId: 'a', taskIds: ['a1'] }, { characterId: 'off', taskIds: ['off1'] }],
    });
  });

  it('accepts a unique full character name for a task decision', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ decisions: [
      { characterId: '甲', achieved: ['a1'] },
      { characterId: '乙', achieved: [] },
      { characterId: '丙', achieved: [] },
    ] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1#tasks', updatesInput(world(), 'tasks'));
    const call = outcome.value as UpdatesCall;
    expect(call.changes.a?.tasksAchieved).toEqual(['a1']);
  });

  it('repairs the literal id placeholder before accepting a position change', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [{ entityId: 'id', containerId: 'far', slotId: null, relativeTo: null }] }),
      JSON.stringify({ changes: [{ entityId: 'a', containerId: 'far', slotId: null, relativeTo: null }] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1#position', updatesInput(world(), 'position'));
    expect(outcome.value).not.toBeNull();
    expect((outcome.value as UpdatesCall).changes.a?.positionSet?.containerId).toBe('far');
    expect(engine.prompts[1]).toContain('placeholder_id:id');
    expect(engine.prompts[1]).toContain('例如 a');
  });

  it('aborts a position stage whose placeholder is not repaired', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ changes: [{ entityId: 'id', containerId: 'far', slotId: null, relativeTo: null }] }),
      JSON.stringify({ changes: [{ entityId: 'id', containerId: 'far', slotId: null, relativeTo: null }] }),
    ]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1#position', updatesInput(world(), 'position'));
    expect(outcome.value).toBeNull();
    expect(outcome.error).toContain('placeholder_id:id');
    expect(outcome.evidence.detail).toMatchObject({ reason: 'point_aborted_after_repair' });
  });

  it('derives the effects row from the frozen admission and does not ask for it', async () => {
    // 35ad turn 3 wrote reacted=true for a target whose 准入=false and the group
    // was re-asked (23.6 s); 09-frozen-raw-6186 turn 2 lost the whole turn to the
    // same shape. The row is frozen state, so the prompt stops asking for it.
    const engine = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'a', label: 'achieved', reason: '甲推过去。' }],
      facts: [
        { text: '甲把工具推向乙。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙伸手接住工具。', memberIds: ['b'], actorId: 'b', outcome: 'completed' },
      ],
    })]);
    const outcome = await createSettlementHandlers({ engine }).results('g1', resultsInput());
    expect(outcome.error ?? null).toBeNull();
    expect(engine.prompts[0]).toContain('准入=true');
    expect(engine.prompts[0]).not.toContain('effects 写');
    expect(engine.prompts[0]).not.toContain('"reacted"');
    const detail = outcome.evidence.detail as { judgments?: unknown };
    expect(detail).toBeTruthy();
    // A written row is still accepted; a contradicting value is recorded, not
    // re-asked.
    const written = new ScriptedEngine([JSON.stringify({
      judgments: [{ memberId: 'a', label: 'achieved', reason: '甲推过去。', effects: [{ targetId: 'b', reacted: false }] }],
      facts: [
        { text: '甲把工具推向乙。', memberIds: ['a'], actorId: 'a', outcome: 'completed' },
        { text: '乙伸手接住工具。', memberIds: ['b'], actorId: 'b', outcome: 'completed' },
      ],
    })]);
    const corrected = await createSettlementHandlers({ engine: written }).results('g1', resultsInput());
    expect(corrected.error ?? null).toBeNull();
    expect(written.prompts).toHaveLength(1);
    const correctedDetail = corrected.evidence.detail as { effectsAdjusted?: { written: boolean; frozen: boolean }[] };
    expect(correctedDetail.effectsAdjusted?.[0]).toMatchObject({ written: false, frozen: true });
  });

  it('repairs an effect for an undeclared target and resolves full names', async () => {
    const invalid = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '推到了。', effects: [{ targetId: 'tool', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '没有反应。', effects: [] },
      ],
      facts: [{ text: '甲把工具推向乙。', memberIds: ['a', 'b'] }],
    });
    const valid = JSON.stringify({
      judgments: [
        { memberId: '甲', label: 'partial', reason: '推到了。', effects: [{ targetId: '乙', reacted: true }] },
        { memberId: '乙', label: 'no_change', reason: '没有反应。', effects: [] },
      ],
      facts: [{ text: '甲把工具推向乙。', memberIds: ['甲', '乙'] }],
    });
    const engine = new ScriptedEngine([invalid, valid]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    expect(outcome.value!.a).toContain('甲把工具推向乙');
    expect(engine.prompts[1]).toContain('effect for undeclared target tool');
    expect(engine.prompts[1]).toContain('判定目标只有 b');
  });

  it('does not invent a member when the model writes the schema placeholder', async () => {
    const invalid = JSON.stringify({
      judgments: [
        { memberId: '成员id', label: 'partial', reason: '推到了。', effects: [] },
        { memberId: 'b', label: 'no_change', reason: '没有反应。', effects: [] },
      ],
      facts: [{ text: '甲把工具推向乙。', memberIds: ['a', 'b'] }],
    });
    const valid = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '推到了。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '没有反应。', effects: [] },
      ],
      facts: [{ text: '甲把工具推向乙。', memberIds: ['a', 'b'] }],
    });
    const engine = new ScriptedEngine([invalid, valid]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    expect(engine.prompts[1]).toContain('placeholder_id:成员id');
  });

  it('resolves a protagonist full name to the id and still drops the candidate', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ candidates: [{ characterId: '甲', text: '甲自己继续向前走。' }] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', continuationInput([]));
    expect(outcome.value).toEqual({ kind: 'handback', closedBy: 'model', cancelReason: null });
    const detail = outcome.evidence.detail as { reason: string; rejectedCandidates: { characterId: string; reason: string }[] };
    expect(detail.reason).toBe('no_eligible_candidate');
    expect(detail.rejectedCandidates[0]).toMatchObject({ characterId: 'a', reason: 'protagonist_action_belongs_to_player' });
    expect(engine.prompts).toHaveLength(1);
  });

  it('resolves a full name in both the proposal and the judgment', async () => {
    const proposal = JSON.stringify({ candidates: [{ characterId: '乙', text: '乙继续向前走。' }] });
    const judgment = JSON.stringify({ judgments: [{ characterId: '乙', text: '乙继续向前走。', likely: true, related: true, reason: '相关。' }] });
    const engine = new ScriptedEngine([proposal, judgment]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.continuation('r1', continuationInput([]));
    expect(outcome.value).toMatchObject({ kind: 'continue' });
  });
});

describe('results group membership (09 one-legal-turn shape)', () => {
  const memberFact = (text: string) => ({ text, memberIds: ['a', 'b'] });

  it('drops a scene bystander judgment with no effect instead of failing the turn', async () => {
    const answer = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲推到了。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '乙没有反应。', effects: [] },
        { memberId: 'c', label: 'partial', reason: '丁在旁边问了一句。', effects: [] },
      ],
      facts: [memberFact('甲把工具推向乙，丁在旁边看着。')],
    });
    const engine = new ScriptedEngine([answer]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    expect(outcome.value!.a).toContain('甲把工具推向乙');
    // The non-member observation is kept as evidence, not committed as a judge.
    const detail = outcome.evidence.detail as { droppedNonMemberJudgments: { memberId: string; reason: string }[] };
    expect(detail.droppedNonMemberJudgments).toEqual([{ memberId: 'c', label: 'partial', reason: 'not_a_group_member' }]);
    // One model call: a harmless bystander observation needs no repair round.
    expect(engine.prompts).toHaveLength(1);
  });

  it('still rejects an effect for a non-member and repairs it', async () => {
    const invalid = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲推到了。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '乙没有反应。', effects: [] },
        { memberId: 'c', label: 'partial', reason: '丁被推了。', effects: [{ targetId: 'a', reacted: true }] },
      ],
      facts: [memberFact('甲把工具推向乙。')],
    });
    const valid = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲推到了。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '乙没有反应。', effects: [] },
      ],
      facts: [memberFact('甲把工具推向乙。')],
    });
    const engine = new ScriptedEngine([invalid, valid]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    expect(engine.prompts[1]).toContain('未冻结人物不能写 effect');
  });

  it('rejects a fact attributed to a non-member and repairs it', async () => {
    const invalid = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲推到了。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '乙没有反应。', effects: [] },
      ],
      facts: [memberFact('甲把工具推向乙。'), { text: '丁在旁边问了一句。', memberIds: ['c'] }],
    });
    const valid = JSON.stringify({
      judgments: [
        { memberId: 'a', label: 'partial', reason: '甲推到了。', effects: [{ targetId: 'b', reacted: true }] },
        { memberId: 'b', label: 'no_change', reason: '乙没有反应。', effects: [] },
      ],
      facts: [memberFact('甲把工具推向乙。')],
    });
    const engine = new ScriptedEngine([invalid, valid]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.results('g1', resultsInput());
    expect(outcome.value).not.toBeNull();
    expect(engine.prompts[1]).toContain('facts 的 memberIds 只能填本组成员');
  });
});

describe('bounded task-id contract', () => {
  it('rejects an invented or wrong-owner task id per entry and keeps the valid decisions', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ decisions: [
      { characterId: 'a', achieved: ['a1', 'task_ghost'] },
      { characterId: 'b', achieved: ['a1'] },
      { characterId: 'off', achieved: [] },
    ] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1#tasks', updatesInput(world(), 'tasks'));
    expect(outcome.value).not.toBeNull();
    const call = outcome.value as UpdatesCall;
    expect(call.changes.a?.tasksAchieved).toEqual(['a1']);
    expect(call.changes.b).toBeUndefined();
    const detail = outcome.evidence.detail as { taskScope: { rejectedTaskIds: { characterId: string; taskId: string; reason: string }[] } };
    expect(detail.taskScope.rejectedTaskIds).toEqual([
      { characterId: 'a', taskId: 'task_ghost', reason: 'unknown_task_id' },
      { characterId: 'b', taskId: 'a1', reason: 'task_belongs_to_a' },
    ]);
    // A bounded reject does not spend a repair call.
    expect(engine.prompts).toHaveLength(1);
  });

  it('still refuses a task answer that omits a whole character', async () => {
    const engine = new ScriptedEngine([
      JSON.stringify({ decisions: [{ characterId: 'a', achieved: [] }, { characterId: 'b', achieved: [] }] }),
      JSON.stringify({ decisions: [{ characterId: 'a', achieved: [] }, { characterId: 'b', achieved: [] }] }),
    ]);
    const handlers = createSettlementHandlers({ engine, options: { tasksContract: 'roster' } });
    const outcome = await handlers.updates('g1#tasks', updatesInput(world(), 'tasks'));
    expect(outcome.value).toBeNull();
    expect(outcome.error).toContain('task character coverage incomplete: 2/3; missing off');
  });
});

describe('compact task keys', () => {
  it('prints t1..tN and expands a short key back to the real task id', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ decisions: [
      { characterId: 'a', achieved: ['t1'] },
      { characterId: 'b', achieved: [] },
      { characterId: 'off', achieved: [] },
    ] })]);
    const handlers = createSettlementHandlers({ engine });
    const outcome = await handlers.updates('g1#tasks', updatesInput(world(), 'tasks'));
    expect(engine.prompts[0]).toContain('t1：拿到工具');
    expect(engine.prompts[0]).not.toContain('a1：拿到工具');
    const call = outcome.value as UpdatesCall;
    expect(call.changes.a?.tasksAchieved).toEqual(['a1']);
    expect((outcome.evidence.detail as { taskScope: { rejectedTaskIds: unknown[] } }).taskScope.rejectedTaskIds).toEqual([]);
  });
});

describe('compact subtask parent keys', () => {
  it('expands a short parent key and rejects an unknown key', async () => {
    const engine = new ScriptedEngine([JSON.stringify({ subtasks: [
      { parentTaskId: 't1', goal: '查看工具上的刻痕' },
    ] })]);
    const handlers = createSettlementHandlers({ engine });
    // A new goal must come from this point's facts, so the fact mentions 刻痕.
    const input = {
      ...(updatesInput(world(), 'subtasks') as Record<string, unknown>),
      results: { a: '甲把工具翻过来，工具上的刻痕很清楚。', b: '乙留在房间。' },
    } as unknown as Json;
    const outcome = await handlers.updates('g1#subtasks', input);
    expect(outcome.value).not.toBeNull();
    const call = outcome.value as UpdatesCall;
    expect(call.changes.a?.subtasksAdded?.[0]?.parentTaskId).toBe('a1');
    expect(engine.prompts[0]).toContain('t1：拿到工具');
  });
});


describe('grounded task transitions', () => {
  it('does not accept the 17:37 all-cast answer when no settled fact is cited', async () => {
    // The real run's program draft listed every character as having completed
    // a root task; the task answer named known ids but no fact. Strict product
    // mode must reject those transitions, not commit them on coverage alone.
    const allCast = JSON.stringify({ decisions: [
      { characterId: 'a', achieved: ['a1', 'a2'] },
      { characterId: 'b', achieved: ['b1'] },
      { characterId: 'off', achieved: ['off1'] },
    ] });
    const engine = new ScriptedEngine([allCast, allCast]);
    const handlers = createSettlementHandlers({ engine, options: { requireTaskSupport: true } });
    const outcome = await handlers.updates('g1#tasks', updatesInput(world(), 'tasks'));
    expect(outcome.value).toBeNull();
    expect(outcome.error).toContain('task_support_incomplete');
    expect(outcome.error).toContain('a1:missing_support');
    expect(outcome.error).toContain('b1:missing_support');
    expect(outcome.error).toContain('off1:missing_support');
    // A repair retry is spent; the point is not committed on coverage alone.
    expect(engine.prompts).toHaveLength(2);
  });

  it('accepts an achievement that cites a settled fact', async () => {
    // Each achievement cites the fact of the member who produced it: f1 is 甲's
    // result, f3 is 丙's own ("丙仍在远处"), so neither is an actor swap.
    const grounded = JSON.stringify({ unchanged: ['b'], achieved: [
      { characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] },
      { characterId: 'off', tasks: [{ taskId: 't4', basis: 'f3' }] },
    ] });
    const engine = new ScriptedEngine([grounded, JSON.stringify({ judgments: [
      { characterId: 'a', taskId: 'a1', satisfied: 'yes', reason: '甲拿到工具，目标条件成立。' },
      { characterId: 'off', taskId: 'off1', satisfied: 'yes', reason: '丙在远处等待的条件成立。' },
    ] })]);
    const handlers = createSettlementHandlers({ engine, options: { requireTaskSupport: true } });
    const outcome = await handlers.updates('g1#tasks', updatesInput(world(), 'tasks'));
    const call = outcome.value as UpdatesCall;
    expect(call.changes.a?.tasksAchieved).toEqual(['a1']);
    expect(call.changes.off?.tasksAchieved).toEqual(['off1']);
    const scope = (outcome.evidence.detail as { taskScope: {
      supports: { characterId: string; taskId: string; basis: string }[];
      rejectedTaskIds: unknown[];
      verifier?: { satisfied: string }[];
    } }).taskScope;
    expect(scope.supports).toEqual([
      { characterId: 'a', taskId: 'a1', basis: 'f1' },
      { characterId: 'off', taskId: 'off1', basis: 'f3' },
    ]);
    expect(scope.rejectedTaskIds).toEqual([]);
    expect(scope.verifier?.map((row) => row.satisfied)).toEqual(['yes', 'yes']);
  });

  it('drops an achievement whose cited fact only shows an attempt', async () => {
    const claimed = JSON.stringify({ unchanged: ['b', 'off'], achieved: [
      { characterId: 'a', tasks: [{ taskId: 't1', basis: 'f1' }] },
    ] });
    const engine = new ScriptedEngine([claimed, JSON.stringify({ judgments: [
      { characterId: 'a', taskId: 'a1', satisfied: 'partial', reason: '只把工具推向乙，还没有被甲拿到。' },
    ] })]);
    const handlers = createSettlementHandlers({ engine, options: { requireTaskSupport: true } });
    const outcome = await handlers.updates('g1#tasks', updatesInput(world(), 'tasks'));
    const call = outcome.value as UpdatesCall;
    expect(call.changes).toEqual({});
    const scope = (outcome.evidence.detail as { taskScope: {
      rejectedTaskIds: { characterId: string; taskId: string; reason: string }[];
      supports: unknown[];
    } }).taskScope;
    expect(scope.rejectedTaskIds).toEqual([
      { characterId: 'a', taskId: 'a1', reason: 'condition_partial' },
    ]);
    expect(scope.supports).toEqual([]);
  });
});
