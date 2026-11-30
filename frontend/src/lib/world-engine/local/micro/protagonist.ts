/** Experimental protagonist autonomy: the player's input is an intent, and the
 * character may accept, adjust, hesitate or refuse it based on personality,
 * sanity and the scene. Default off; the frozen-command path stays the control. */
import type { WorldState } from '../../types';
import type { ActionScene } from '../semantics/actions/scene';
import { matchLocation } from '../semantics/settlement/fact-destinations';

export type ProtagonistDecision = 'accept' | 'adjust' | 'hesitate' | 'refuse' | 'delay';

export const PROTAGONIST_DECISIONS: ProtagonistDecision[] = ['accept', 'adjust', 'hesitate', 'refuse', 'delay'];

export interface ProtagonistVerdict {
  decision: ProtagonistDecision;
  reason: string;
  text?: string;
  /** T35: an adjustment must still contain the player's stated action phrase.
   * A condition-driven redirect (rescue/detour) explicitly reports false. */
  preservesIntent?: boolean;
}

/** S48: what the decision model reads. The fields mirror the data Agent's
 * condition grid (personality/sanity/tasks/knowledge/experience); the text
 * projection is the model wrapper's job, not a rule's. */
export interface ProtagonistDecisionInput {
  text: string;
  personality: string[];
  sanity: number;
  tasks: string[];
  knowledge: string[];
  experience: string[];
  /** Condition facts as phrases (visibleFacts); the runtime-format model uses
   * exactly these, not the long personality/task fields. */
  facts?: string[];
}

/** A model may answer, or return null to abstain; invalid answers fall back to
 * the program control arm. */
export type ProtagonistDecisionModel = (input: ProtagonistDecisionInput) =>
  ProtagonistVerdict | null | Promise<ProtagonistVerdict | null>;

/** Experimental arms may force one condition on the page so the same input can
 * be replayed across situations (S31c). Absent means "infer from the scene". */
export interface ProtagonistConditions {
  gear?: boolean;
  ready?: boolean;
  injured?: boolean;
  dangerKnown?: boolean;
  prove?: boolean;
}

const RISK = /踹|砸|撞|硬闯|冲进|强行|拉开|推开|跳下|翻越|开枪|射击/u;
const HIGH_RISK = /开枪|射击|跳下|翻越|冲进/u;
const LOCK = /锁|关着|卡住|紧闭|门闩/u;
const DANGER = /枪声|交火|暴露|危险|受伤|追捕/u;
const CAUTIOUS = /谨慎|小心|先确认|先退|退半步|保守|担心|先看清|怕/u;
const IMPULSIVE = /急躁|冲动|不等|直接|嘴硬|立刻|先上|动作快/u;
const GEAR = /护具|护目镜|防弹背心|演习背心|头盔|护膝|面罩/u;

/** S31c: the same intent is judged from the character's situation, not from a
 * risk verb. Only structured game data is read here: held item names, own task
 * text, and explicit conditions. Injury, danger knowledge and motives are not
 * inferred from prose (S40) — they come from settlement state or an experiment. */
function appraise(text: string, scene: ActionScene, state: WorldState, forced: ProtagonistConditions = {}): {
  gear: boolean; ready: boolean; injured: boolean; dangerKnown: boolean; prove: boolean; taskServes: boolean;
} {
  const target = matchLocation(state, text);
  const gear = forced.gear ?? scene.actor.held.some((held) => GEAR.test(held.name));
  const ready = forced.ready ?? false;
  const injured = forced.injured ?? false;
  const dangerKnown = forced.dangerKnown ?? false;
  const prove = forced.prove ?? false;
  const taskServes = target
    ? scene.actor.tasks.some((task) => task.status === 'pending' && task.goal.includes(target.name))
    : false;
  return { gear, ready, injured, dangerKnown, prove, taskServes };
}

/** S48: project committed scene data plus experiment flags into the fields the
 * decision model was trained on. Flag-to-fact wording is input representation,
 * not a judgment; absent flags stay out rather than being inferred from prose. */
export function buildProtagonistDecisionInput(input: {
  text: string; scene: ActionScene; conditions?: ProtagonistConditions;
}): ProtagonistDecisionInput {
  const { text, scene, conditions } = input;
  const gear = conditions?.gear ?? scene.actor.held.some((held) => GEAR.test(held.name));
  const facts: string[] = [];
  if (gear) facts.push('护具已经穿戴好');
  if (conditions?.ready) facts.push('已经做好行动准备');
  if (conditions?.injured) facts.push('有同伴受伤倒地');
  if (conditions?.dangerKnown) facts.push('知道那边正在交火');
  if (conditions?.prove) facts.push('急着证明自己的能力');
  return {
    text,
    personality: scene.actor.personality.filter(Boolean),
    sanity: scene.actor.sanity,
    tasks: scene.actor.tasks.filter((task) => task.status === 'pending').map((task) => task.goal),
    knowledge: [...scene.recentEvents.slice(-3), ...facts],
    experience: [],
    facts,
  };
}

/** Model answers cross the same boundary as any other port answer: unknown
 * decisions, a missing adjust realization or a non-string reason are rejected
 * and the caller falls back to the program arm. */
export function readProtagonistVerdict(value: unknown): ProtagonistVerdict | null {
  if (!value || typeof value !== 'object') return null;
  const record = value as Record<string, unknown>;
  const decision = record.decision;
  if (typeof decision !== 'string' || !PROTAGONIST_DECISIONS.includes(decision as ProtagonistDecision)) return null;
  const text = typeof record.text === 'string' ? record.text.trim() : undefined;
  if (decision === 'adjust' && !text) return null;
  if (record.text !== undefined && typeof record.text !== 'string') return null;
  if (record.preservesIntent !== undefined && typeof record.preservesIntent !== 'boolean') return null;
  const reason = typeof record.reason === 'string' ? record.reason.trim().slice(0, 60) : '';
  return {
    decision: decision as ProtagonistDecision,
    reason,
    ...(text ? { text } : {}),
    ...(record.preservesIntent === undefined ? {} : { preservesIntent: record.preservesIntent as boolean }),
  };
}

export function decideProtagonistAction(input: { text: string; scene: ActionScene; state: WorldState; conditions?: ProtagonistConditions }): ProtagonistVerdict {
  const { text, scene, state, conditions } = input;  const personality = scene.actor.personality.join('，');
  const sanity = scene.actor.sanity;
  const risky = RISK.test(text);
  const highRisk = HIGH_RISK.test(text);
  const locked = LOCK.test(text);
  const danger = DANGER.test(scene.recentEvents.join(' ')) || DANGER.test(text);
  if (!risky) return { decision: 'accept', reason: '没有触发风险或人格冲突' };
  const cautious = CAUTIOUS.test(personality);
  const impulsive = IMPULSIVE.test(personality);
  const lowSanity = sanity < 40;
  if (locked) {
    if (cautious || danger) {
      const intent = text.replace(/^(?:我|我想|我要|直接)+/u, '').replace(/[。！？!?]$/u, '');
      return {
        decision: 'adjust',
        reason: '谨慎或担心暴露，先找钥匙/先观察而不是硬来',
        text: `${scene.actorName}停手，先检查门锁和周围有没有钥匙，再按你说的做：${intent}。`,
        preservesIntent: true,
      };
    }
    if (lowSanity || impulsive) return { decision: 'accept', reason: '急躁或理智偏低，仍按玩家意图直接动手', preservesIntent: true };
    return { decision: 'hesitate', reason: '有风险但不确定，先犹豫一下' };
  }
  const situation = appraise(text, scene, state, conditions);
  // The verb alone is not the decision: the same charge changes meaning when
  // the character sees a wounded ally, knows the place is under fire, lacks
  // gear, has a task there, or wants to prove himself (S31c).
  if (situation.injured) {
    return {
      decision: 'adjust',
      reason: '同伴受伤，先过去查看伤情',
      text: `${scene.actorName}看见倒地的同伴，先冲过去查看伤情。`,
      preservesIntent: false,
    };
  }
  if (situation.dangerKnown && !impulsive) {
    return {
      decision: 'adjust',
      reason: '知道那边正在交火，先绕到侧面',
      text: `${scene.actorName}知道那边正在交火，绕到侧面观察。`,
      preservesIntent: false,
    };
  }
  if (!situation.gear && !impulsive && !situation.prove) {
    return {
      decision: 'hesitate',
      reason: '没有护具，先准备再进去',
      text: `${scene.actorName}停了一下，先去找护具。`,
    };
  }
  if (situation.taskServes && situation.gear) {
    return { decision: 'accept', reason: '任务指向这里，护具也已备好' };
  }
  if (situation.ready && situation.gear) {
    return { decision: 'accept', reason: '护具齐备且已准备行动' };
  }
  if (situation.prove && !cautious) {
    return { decision: 'accept', reason: '想证明自己，愿意冒险进入' };
  }
  if (highRisk) {
    if (cautious) return { decision: 'hesitate', reason: '谨慎，不愿直接做高风险动作' };
    if (lowSanity || impulsive) return { decision: 'accept', reason: '急躁或理智偏低，仍按玩家意图动手' };
    return { decision: 'hesitate', reason: '高风险且个性中性，先犹豫' };
  }
  if (danger) {
    if (cautious) {
      return {
        decision: 'adjust',
        reason: '现场有危险，先观察再决定',
        text: `${scene.actorName}停步，先观察危险来自哪个方向。`,
      };
    }
    if (lowSanity || impulsive) return { decision: 'accept', reason: '急躁或理智偏低，仍按玩家意图冲进去' };
    return { decision: 'hesitate', reason: '有危险但个性中性，先犹豫' };
  }
  return { decision: 'accept', reason: '有风险动词但没有障碍或危险上下文' };
}
