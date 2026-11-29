/** W1 prototype: rank structured NPC action candidates.
 *
 * Experimental; not wired into the live page. Score = task relevance +
 * novelty against the actor's recent actions. The enumerator already rejects
 * exact repeats; this adds "same verb/target/object" suppression so a static
 * scene still yields varied choices across turns. */
import type { StructuredAction } from './action-space';

export interface ActionRanking {
  row: StructuredAction;
  score: number;
  reasons: string[];
}

function signature(row: Pick<StructuredAction, 'verb' | 'objectId' | 'targetId' | 'locationId'>): string {
  return `${row.verb}|${row.objectId ?? ''}|${row.targetId ?? ''}|${row.locationId ?? ''}`;
}

const PERSONALITY_HINTS: Array<[RegExp, StructuredAction['category'][]]> = [
  [/先问|先确认|核实|观察|报告|看清楚/u, ['observe', 'communicate']],
  [/危险|受伤|救人|拉住|救助|处置|伤情|救护|接诊/u, ['assist', 'observe']],
  [/动作快|不喜欢等|推进|果断|急躁|首功/u, ['move', 'assist', 'communicate']],
  [/守住|撤离|守备|规则|不能冒险|护栏|安全|撤退/u, ['guard', 'wait', 'observe']],
  [/热心|帮忙|安抚|配合|照顾|帮助|分流/u, ['assist', 'communicate']],
  [/自信|决定|证明|被看见|计划|不甘心/u, ['move', 'communicate']],
  [/带领|指挥|负责|安排|带队|队长/u, ['communicate', 'move']],
  [/寡言|冷淡|沉默|不爱说话/u, ['observe', 'hide']],
  [/坚持|固执|不甘/u, ['move', 'guard']],
];
const URGENT = /停赛前|之前|尽快|立即|马上|紧急|优先|必须|否则|来不及/u;
const STAGE_WEIGHT: Record<string, number> = {
  approach: 1.5, confirm: 1.5, hold: 1.2, delegate: 1.0, coordinate: 0.6, support: 1.0,
};
const DANGER = /枪声|受伤|流血|危险|交火|倒下|冲突/u;

export function rankStructuredActions(
  rows: readonly StructuredAction[],
  recent: ReadonlyArray<Pick<StructuredAction, 'verb' | 'objectId' | 'targetId' | 'locationId'> & { outcome?: string; taskId?: string | null; planStage?: string }>,
  nameOf: (id: string) => string,
  personality: readonly string[] = [],
  events: readonly string[] = [],
): ActionRanking[] {
  const recentSignatures = new Set(recent.map(signature));
  const recentVerbs = new Set(recent.map((row) => row.verb));
  const badSignatures = new Set(recent
    .filter((row) => ['failed', 'blocked', 'not_achieved', 'no_change', '没有成功', '被阻止', '没有变化'].includes(row.outcome ?? ''))
    .map(signature));
  const personaText = personality.join('，');
  const personaCats = new Set<StructuredAction['category']>();
  for (const [pattern, categories] of PERSONALITY_HINTS) {
    if (pattern.test(personaText)) for (const category of categories) personaCats.add(category);
  }
  const danger = DANGER.test(events.join(' '));
  const ownUrgent = rows.some((row) => row.taskId && row.taskGoal && URGENT.test(row.taskGoal));
  const last = recent[recent.length - 1];
  return rows.map((row) => {
    const reasons: string[] = [];
    let score = 0;
    if (row.taskId) { score += 2; reasons.push('task'); }
    if (row.taskGoal) {
      const named = [row.objectId, row.targetId, row.locationId]
        .filter((id): id is string => Boolean(id))
        .map((id) => nameOf(id));
      if (named.some((name) => name && row.taskGoal!.includes(name))) { score += 1; reasons.push('goal_names_entity'); }
      if (URGENT.test(row.taskGoal)) { score += 2; reasons.push('urgent_goal'); }
    }
    // Plan stage: approach before confirm, hold when on site, delegate for leaders.
    if (row.planStage) { score += STAGE_WEIGHT[row.planStage] ?? 0; reasons.push(`stage_${row.planStage}`); }
    if (row.benefit) { score += row.benefit; reasons.push('benefit'); }
    if (row.delegated) {
      // A delegation yields to the actor's own urgent task instead of overriding it.
      score += ownUrgent ? 3 : 6;
      reasons.push(ownUrgent ? 'delegated_own_urgent' : 'delegated');
    }
    if (row.taskId && row.planStage && recent.some((entry) => entry.taskId === row.taskId
      && entry.planStage === row.planStage
      && ['achieved', 'completed', '达到目的'].includes(entry.outcome ?? ''))) {
      score -= 1.5; reasons.push('stage_done');
    }
    if (personaCats.has(row.category)) { score += 1; reasons.push('personality'); }
    if (danger && ['assist', 'guard', 'hide', 'observe'].includes(row.category)) { score += 1; reasons.push('scene_danger'); }
    if (danger && row.taskGoal && /救助|伤员|受伤|救护|接诊/u.test(row.taskGoal)) { score += 1.5; reasons.push('critical_task'); }
    // Continuity: arrive somewhere, then look/talk/guard there; don't wander again.
    if (last?.verb === '走向' && row.locationId && row.locationId === last.locationId
      && ['observe', 'communicate', 'guard'].includes(row.category)) {
      score += 1.5; reasons.push('follow_up_after_move');
    }
    if (last?.verb === '走向' && row.verb === '走向' && row.locationId !== last.locationId) {
      score -= 1.5; reasons.push('wander_after_move');
    }
    if (recentSignatures.has(signature(row))) {
      // 失败/受阻的同一动作要更强地压下去，推动下一次换做法。
      const failed = badSignatures.has(signature(row));
      score -= failed ? 3 : 2;
      reasons.push(failed ? 'recent_failed' : 'recent_signature');
    }
    if (!recentVerbs.has(row.verb)) { score += 1; reasons.push('new_verb'); }
    return { row, score, reasons };
  }).sort((left, right) => right.score - left.score || left.row.id.localeCompare(right.row.id));
}
