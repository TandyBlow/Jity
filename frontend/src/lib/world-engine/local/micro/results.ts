/** Micro results: per-member head labels plus templated facts. A low-confidence
 * member makes the whole call abstain; the LLM then answers as before. */
import type { MicroResultsFn, MicroResultsRequest } from '../semantics/settlement/types';
import type { WorldState } from '../../types';
import { roomOf } from '../prompt';
import { environmentHint, environmentPhrase } from '../semantics/settlement/fact-environments';
import { decideInformation, informationHint, type InformationDecider } from '../semantics/settlement/fact-informations';
import { matchLocation, TOWARD_MOVE } from '../semantics/settlement/fact-destinations';
import { getMicroTokenizer } from './shared';
import { createMicroRuntime } from './runtime';
import type { MicroExistenceScores } from './existence';

const RESULT = ['achieved', 'partial', 'not_achieved', 'blocked', 'no_change'];
const PHRASE: Record<string, string> = {
  achieved: '达到目的', partial: '只完成一部分', not_achieved: '没有成功', blocked: '被阻止', no_change: '没有变化',
};
const OBSTRUCTION = ['被阻止', '拦住', '拦下', '被挡住', '锁', '关着', '紧闭', '无法', '没有', '不能', '失败',
  '拉不开', '打不开', '推不开', '掀不开', '卡住', '卡死', '纹丝不动', '不进', '没进', '未进'];
// 移动专用：裸「没有」会误伤「有没有人」这类问句，只拦否定移动本身。
const MOVE_BLOCKERS = ['被阻止', '拦住', '拦下', '被挡住', '锁', '关着', '紧闭', '无法', '不能', '失败',
  '拉不开', '打不开', '推不开', '掀不开', '卡住', '卡死', '纹丝不动', '不进', '没进', '未进'];
const MOVE_NEGATED = /没有[^，。；,！？]{0,4}(?:进|走|到|动)|没[^，。；,！？]{0,3}(?:进|走|到)|进不去|去不了|走不动/u;
const ARRIVAL = /走进|走入|走到|走向|进入|来到|回到|退回|退到|跑到|冲向|赶到|爬上|走下|走上|上楼|下楼|穿过/u;
const STOP_BEFORE = /停在|停住/u;
/** A declared walk is program-confirmed only when nothing in its text
 * obstructs it, the destination is a registered location, and the actor is the
 * protagonist. Prior failed sub-actions are checked by the caller. */
export function programMoveAllowed(input: {
  text: string; category: string; destination: { entityId: string; containerId: string } | null | undefined;
  memberId: string; protagonistId: string; currentContainer: string | null; isLocation: boolean;
}): boolean {
  return input.category === 'move'
    && input.destination?.entityId === input.memberId
    && input.memberId === input.protagonistId
    && input.isLocation
    && input.currentContainer !== input.destination.containerId
    && !MOVE_BLOCKERS.some((word) => input.text.includes(word))
    && !MOVE_NEGATED.test(input.text)
    && !(STOP_BEFORE.test(input.text) && !ARRIVAL.test(input.text));
}

export function programEnvAllowed(input: {
  text: string; itemIds: string[]; memberId: string; state: WorldState; actorRoom?: string;
}): boolean {
  if (input.itemIds.length !== 1) return false;
  const itemId = input.itemIds[0];
  if (!input.state.initial.items[itemId]) return false;
  if (!environmentPhrase(input.text)) return false;
  if (OBSTRUCTION.some((word) => input.text.includes(word))) return false;
  const room = input.actorRoom ?? roomOf(input.state, input.memberId);
  return roomOf(input.state, itemId) === room;
}

const OUTCOME: Record<string, string> = {
  achieved: 'completed', partial: 'partial', not_achieved: 'failed', blocked: 'blocked', no_change: 'unaffected',
};

const TRANSFER = ['递给', '交给', '塞给', '递到', '送给', '递上', '塞进', '放进', '装进', '放到', '放在', '塞到', '装入'];

/** A transfer is program-confirmed only when the item is in the actor's hands,
 * the target is in the same room, the text names a transfer verb, and nothing
 * obstructs it. This prevents the results head from inventing an absent target
 * (the single-action goggles turn did exactly that). */
export function programTransferAllowed(input: {
  text: string;
  category: string;
  destination: { entityId: string; containerId: string; slotId?: string | null } | null | undefined;
  memberId: string;
  state: WorldState;
}): boolean {
  if (!['assist', 'use'].includes(input.category) || !input.destination) return false;
  const item = input.state.items[input.destination.entityId];
  const targetCharacter = input.state.initial.characters[input.destination.containerId];
  const targetItem = input.state.initial.items[input.destination.containerId];
  if (!item || (!targetCharacter && !targetItem)) return false;
  if (item.position.containerId === input.destination.containerId) return false;
  // An item held by another character is not takeable from the room.
  if (input.state.characters[item.position.containerId] && item.position.containerId !== input.memberId) return false;
  const heldByActor = item.position.containerId === input.memberId;
  const sourceRoom = roomOf(input.state, item.position.containerId);
  const actorRoom = roomOf(input.state, input.memberId);
  // Taking from an open container in the same room is as valid as from the hand.
  if (!heldByActor && (!sourceRoom || sourceRoom !== actorRoom)) return false;
  if (targetCharacter) {
    if (roomOf(input.state, input.destination.containerId) !== actorRoom) return false;
  } else if (roomOf(input.state, input.destination.containerId) !== actorRoom
    && input.state.items[input.destination.containerId]?.position.containerId !== input.memberId) {
    return false;
  }
  if (!TRANSFER.some((word) => input.text.includes(word))) return false;
  if (OBSTRUCTION.some((word) => input.text.includes(word))) return false;
  return true;
}

/** A fact may not claim a visible character is absent. If it does, the micro
 * answer abstains and the LLM results lane decides from the full scene. */
export function factContradictsPresence(text: string, visibleNames: readonly string[]): boolean {
  return visibleNames.some((name) => {
    const at = text.indexOf(name);
    if (at < 0) return false;
    const around = text.slice(Math.max(0, at - 4), at) + text.slice(at + name.length, at + name.length + 4);
    return /没有|不在|不见|却不在/u.test(around);
  });
}

/** A structured movement hint from the action text: `entity:container`.
 * The updates port reads it instead of guessing a destination from prose. */
export function destinationHint(action: string, state: MicroResultsRequest['state'], memberId: string): string | null {
  const byName = (name: string) => {
    const trimmed = name.trim();
    for (const group of [state.initial.characters, state.initial.items, state.initial.locations]) {
      for (const [id, entity] of Object.entries(group) as Array<[string, { name?: string }]>) {
        if (entity.name === trimmed) return id;
      }
    }
    return null;
  };
  const transfer = /把(.+?)(?:递给|交给|塞给|递到)(.+?)(?:[。；，,！？]|$)/u.exec(action);
  if (transfer) {
    const item = byName(transfer[1]);
    const person = byName(transfer[2]);
    if (item && person && state.initial.items[item]) {
      const holder = state.items?.[item]?.position?.containerId;
      // 物品在别人手里时，文本不能凭空把它转走。
      if (!holder || !state.characters?.[holder] || holder === memberId) return `${item}:${person}`;
    }
  }
  const walk = /(?:走进|走入|走到|走向|进入|来到|回到|退回|退到|跑到|冲向|赶到|爬上|走下)([^。；，,！？]+)/u.exec(action);
  if (walk) {
    const location = byName(walk[1]);
    if (location && state.initial.locations[location]) return `${memberId}:${location}`;
  }
  if (TOWARD_MOVE.test(action)) {
    const matched = matchLocation(state, action);
    if (matched && state.initial.locations[matched.id]) return `${memberId}:${matched.id}`;
  }
  return null;
}

/** A settled fact may assert the intended destination only for an achieved
 * action. Partial, failed and blocked actions must not move anything. */
export function settledDestination(
  label: string,
  destination: { entityId: string; containerId: string; slotId?: string | null } | null | undefined,
  fallback: () => string | null,
): string | null {
  if (label !== 'achieved') return null;
  if (destination) return `${destination.entityId}:${destination.containerId}${destination.slotId ? `/${destination.slotId}` : ''}`;
  return fallback();
}

export interface MicroResultsOptions {
  vocabUrl?: string;
  modelUrl?: string;
  threshold?: number;
  /** Evaluation arms: skipModel keeps only the program confirmations and
   * abstains otherwise; skipRules bypasses every program fast-path and lets
   * the int8 classifier label each sub-action. */
  skipModel?: boolean;
  skipRules?: boolean;
  /** Shadow existence heads; scores are evidence only, never a decision. */
  existence?: (text: string) => Promise<MicroExistenceScores | null>;
  /** Actual decision: existence gate + candidate pointer + verbatim support
   * for read actions the program had no topic for. */
  decider?: InformationDecider;
  onStats?: (record: { members: number; inferences?: number; ms: number; loadMs: number; source: 'micro' | 'abstain'; existence?: MicroExistenceScores | null }) => void;
}

export function createMicroResults(options: MicroResultsOptions = {}): MicroResultsFn {
  const runtime = createMicroRuntime({ threads: 1 });
  async function ensure() {
    return {
      tok: await getMicroTokenizer(options.vocabUrl),
      session: await runtime.load(options.modelUrl ?? '/micro/task-heads-int8.onnx'),
    };
  }

  return async (request) => {
    const started = performance.now();
    const model = options.skipModel ? null : await ensure();
    const ort = options.skipModel ? null : await import('onnxruntime-web/wasm');
    const threshold = options.threshold ?? 0.45;
    const judgments: Array<{ memberId: string; label: string; reason: string }> = [];
    let judged = 0;
    const facts: Array<{ text: string; memberIds: string[]; actorId: string; outcome: string }> = [];
    for (const member of request.members) {
      const name = request.state.initial.characters[member.memberId]?.name ?? member.memberId;
      const roll = member.rolls[0];
      const rollText = `骰点：${roll ? roll.result : '?'}；资格：${roll ? String(roll.eligible) : '?'}；准入：${roll ? String(roll.admitted) : '?'}`;
      const subActions: import('../semantics/actions/structure').SubAction[] = member.structured?.subActions?.length
        ? member.structured.subActions
        : [{ id: 'sa1', text: member.actionText, category: member.structured?.category ?? 'other', targetIds: [], itemIds: member.structured?.itemIds ?? [], destination: member.structured?.destination ?? null, order: 1, dependsOn: [] as string[] }];
      const labels: string[] = [];
      const visibleNames = Object.entries(request.state.characters)
        .filter(([id]) => id !== member.memberId && roomOf(request.state, id) === roomOf(request.state, member.memberId))
        .map(([, row]) => request.state.initial.characters[row.id]?.name ?? row.id)
        .filter(Boolean);
      let actorRoom = roomOf(request.state, member.memberId);
      for (const subAction of subActions) {
        const priorBlocked = (subAction.dependsOn ?? []).some((id) => {
          const index = Number(id.replace('sa', '')) - 1;
          const label = labels[index];
          return label === 'blocked' || label === 'not_achieved';
        });
        const destination = subAction.destination;
        const current = request.state.characters[member.memberId]?.position;
        // A free walk is program-confirmed only when nothing in the text
        // obstructs it, the destination is a registered location, and no prior
        // sub-action it depends on failed.
        const programMove = !options.skipRules && !priorBlocked && programMoveAllowed({
          text: subAction.text, category: subAction.category, destination,
          memberId: member.memberId, protagonistId: request.state.protagonistId,
          currentContainer: current?.containerId ?? null,
          isLocation: Boolean(destination?.containerId && request.state.initial.locations[destination.containerId]),
        });
        const programTransfer = !options.skipRules && !priorBlocked && programTransferAllowed({
          text: subAction.text, category: subAction.category, destination,
          memberId: member.memberId, state: request.state,
        });
        const programEnv = !options.skipRules && !priorBlocked && programEnvAllowed({
          text: subAction.text, itemIds: subAction.itemIds ?? [],
          memberId: member.memberId, state: request.state, actorRoom,
        });
        const prior = labels.length
          ? `前序：${labels.map((label, index) => `sa${index + 1}=${label}`).join('、')}；`
          : '';
        let label: string;
        if (priorBlocked) {
          label = 'blocked';
        } else if (programMove || programTransfer || programEnv) {
          label = 'achieved';
        } else if (!model || !ort) {
          // 规则臂：程序确认不了就整单弃权，不请模型
          options.onStats?.({ members: request.members.length, inferences: judged, ms: Math.round(performance.now() - started), loadMs: Math.round(runtime.stats().loadMs), source: 'abstain' });
          return null;
        } else {
          const { tok, session } = model;
          const condition = subAction.condition ? `；条件：${subAction.condition.state}` : '';
          const negatedObjects = subAction.negatedObjects ?? [];
          const negated = negatedObjects.length ? `；否定：${negatedObjects.join(',')}` : '';
          const input = `角色：${name}；子动作：${subAction.text.slice(0, 80)}${condition}${negated}；${prior}${rollText}`;
          const ids = tok.encode(input, 64);
          const data = BigInt64Array.from(ids, (value) => BigInt(value));
          const mask = BigInt64Array.from(ids, () => 1n);
          const out = await session.run({
            input_ids: new ort.Tensor('int64', data, [1, ids.length]),
            attention_mask: new ort.Tensor('int64', mask, [1, ids.length]),
          });
          judged += 1;
          const logits = Array.from((out.result?.data ?? []) as Float32Array);
          if (logits.length !== RESULT.length) return null;
          const max = Math.max(...logits);
          const exps = logits.map((value) => Math.exp(value - max));
          const sum = exps.reduce((a, b) => a + b, 0);
          const best = logits.indexOf(max);
          if (exps[best] / sum < threshold) {
            options.onStats?.({ members: request.members.length, inferences: judged, ms: Math.round(performance.now() - started), loadMs: Math.round(runtime.stats().loadMs), source: 'abstain' });
            return null;
          }
          label = RESULT[best];
        }
        labels.push(label);
        let normalized = subAction.text.replace(/我(?!们)/gu, name);
        if (factContradictsPresence(normalized, visibleNames)) return null;
        // A fact may not name a character outside the group; the action text can.
        // The id is kept in a structured marker so the outsider is not lost.
        const outsiderIds: string[] = [];
        for (const [id, character] of Object.entries(request.state.initial.characters)) {
          if (id === member.memberId || !character.name) continue;
          if (request.members.some((row) => row.memberId === id)) continue;
          if (normalized.includes(character.name)) outsiderIds.push(id);
          normalized = normalized.split(character.name).join('对方');
        }
        // Only an achieved sub-action may assert its destination. A partial,
        // failed or blocked sub-action must not move anything; updates reads
        // this hint as a settled state change.
        const hint = settledDestination(label, destination,
          () => destinationHint(normalized, request.state, member.memberId));
        // Physical manipulation of one registered item is the program half of
        // the env channel; semantic env judgment replaces it when trained.
        let env = !options.skipRules && !priorBlocked
          ? environmentHint(subAction.text, subAction.itemIds ?? [], request.state, destination, label, member.memberId, actorRoom)
          : null;
        if (!env && !options.skipRules && !priorBlocked) {
          const phrase = environmentPhrase(subAction.text, label);
          const location = phrase ? matchLocation(request.state, subAction.text) : null;
          if (phrase && location && actorRoom === location.id) {
            env = { entityId: location.id, text: phrase };
          }
        }
        // Reading one registered item yields the appearance clause that shares
        // the action's topic term; no topic -> no information claim.
        // 物品优先；只有没匹配到物品时才把人物当读取对象（观察别人）
        const reading = [...(subAction.itemIds ?? [])];
        if (!reading.length) reading.push(...((subAction as { targetIds?: string[] }).targetIds ?? []));
        const programInfo = !options.skipRules && !priorBlocked
          ? informationHint(subAction.text, reading, request.state, label, member.memberId, actorRoom, destination)
          : null;
        const decidedInfo = !programInfo && !priorBlocked && options.decider
          ? await decideInformation(subAction.text, reading, request.state, label, options.decider,
            `玩家：${subAction.text}
事实：${normalized.replace(/；?(?:去向|环境|信息|涉及)=[^；。]*/gu, '')}`,
            member.memberId, actorRoom, destination,
            (reason) => console.info(`[world-local decide] abstain ${reason}`))
          : null;
        // 程序与模型的信息事件都走同一前缀，验收驱动按 world-local 采集
        if (programInfo) console.info(`[world-local info] program ${programInfo.entityId}:${programInfo.text.slice(0, 40)}`);
        if (decidedInfo) console.info(`[world-local decide] info ${decidedInfo.entityId}:${decidedInfo.text.slice(0, 40)}`);
        const info = programInfo ?? decidedInfo;
        const involved = outsiderIds.length ? `；涉及=${outsiderIds.join(',')}` : '';
        facts.push({
          text: `${normalized}（${PHRASE[label]}）${hint ? `；去向=${hint}` : ''}${env ? `；环境=${env.entityId}:${env.text}` : ''}${info ? `；信息=${info.entityId}:${info.text}` : ''}${involved}`,
          memberIds: [member.memberId], actorId: member.memberId, outcome: OUTCOME[label],
        });
        if (destination && label === 'achieved') actorRoom = roomOf(request.state, destination.containerId);
      }
      const overall = labels.every((label) => label === labels[0]) ? labels[0] : 'partial';
      judgments.push({ memberId: member.memberId, label: overall, reason: PHRASE[overall] });
    }
    // 与训练投影一致：玩家动作 + 去结构化标记的结算事实（标记本身就是标签）
    const protagonistAction = request.members.find((member) => member.memberId === request.state.protagonistId)?.actionText
      ?? request.members[0]?.actionText ?? '';
    const existenceText = `玩家：${protagonistAction}
事实：${facts.map((fact) => fact.text.replace(/；?(?:去向|环境|信息|涉及)=[^；。]*/gu, '')).join(' ')}`;
    const existence = options.existence ? await options.existence(existenceText) : undefined;
    // 影子分数走 world-local 前缀，验收驱动会采集这行
    if (existence) console.info(`[world-local existence] env=${existence.env.toFixed(4)} info=${existence.info.toFixed(4)}`);
    options.onStats?.({ members: request.members.length, inferences: judged, ms: Math.round(performance.now() - started), loadMs: Math.round(runtime.stats().loadMs), source: 'micro', existence });
    return { judgments, facts };
  };
}
