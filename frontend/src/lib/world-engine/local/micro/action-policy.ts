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
  [/谨慎|小心|先确认|保守|戒备/u, ['observe', 'hide', 'wait']],
  [/果断|冲动|直接|嘴硬|急躁/u, ['move', 'assist', 'communicate']],
  [/寡言|冷淡|沉默|不爱说话/u, ['observe', 'hide']],
  [/热心|照顾|帮助|护/u, ['assist', 'communicate']],
  [/守|坚持|固执/u, ['guard']],
];
const DANGER = /枪声|受伤|流血|危险|交火|倒下|冲突/u;

export function rankStructuredActions(
  rows: readonly StructuredAction[],
  recent: ReadonlyArray<Pick<StructuredAction, 'verb' | 'objectId' | 'targetId' | 'locationId'> & { outcome?: string }>,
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
  return rows.map((row) => {
    const reasons: string[] = [];
    let score = 0;
    if (row.taskId) { score += 2; reasons.push('task'); }
    if (row.taskGoal) {
      const named = [row.objectId, row.targetId, row.locationId]
        .filter((id): id is string => Boolean(id))
        .map((id) => nameOf(id));
      if (named.some((name) => name && row.taskGoal!.includes(name))) { score += 1; reasons.push('goal_names_entity'); }
    }
    if (personaCats.has(row.category)) { score += 1; reasons.push('personality'); }
    if (danger && ['assist', 'guard', 'hide', 'observe'].includes(row.category)) { score += 1; reasons.push('scene_danger'); }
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
