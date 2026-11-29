/** Experimental protagonist autonomy: the player's input is an intent, and the
 * character may accept, adjust, hesitate or refuse it based on personality,
 * sanity and the scene. Default off; the frozen-command path stays the control. */
import type { WorldState } from '../../types';
import type { ActionScene } from '../semantics/actions/scene';

export type ProtagonistDecision = 'accept' | 'adjust' | 'hesitate' | 'refuse' | 'delay';

export interface ProtagonistVerdict {
  decision: ProtagonistDecision;
  reason: string;
  text?: string;
}

const RISK = /踹|砸|撞|硬闯|冲进|强行|拉开|推开|跳下|翻越|开枪|射击/u;
const LOCK = /锁|关着|卡住|紧闭|门闩/u;
const DANGER = /枪声|交火|暴露|危险|受伤|追捕/u;
const CAUTIOUS = /谨慎|小心|先确认|先退|退半步|保守|担心|先看清|怕/u;
const IMPULSIVE = /急躁|冲动|不等|直接|嘴硬|立刻|先上|动作快/u;

export function decideProtagonistAction(input: { text: string; scene: ActionScene; state: WorldState }): ProtagonistVerdict {
  const { text, scene } = input;
  const personality = scene.actor.personality.join('，');
  const sanity = scene.actor.sanity;
  const risky = RISK.test(text);
  const locked = LOCK.test(text);
  const danger = DANGER.test(scene.recentEvents.join(' ')) || DANGER.test(text);
  if (locked && risky) {
    if (CAUTIOUS.test(personality) || danger) {
      return {
        decision: 'adjust',
        reason: '谨慎或担心暴露，先找钥匙/先观察而不是硬来',
        text: `${scene.actorName}停手，先检查门锁和周围有没有钥匙。`,
      };
    }
    if (sanity < 40 || IMPULSIVE.test(personality)) {
      return { decision: 'accept', reason: '急躁或理智偏低，仍按玩家意图直接动手' };
    }
    return { decision: 'hesitate', reason: '有风险但不确定，先犹豫一下' };
  }
  return { decision: 'accept', reason: '没有触发风险或人格冲突' };
}
