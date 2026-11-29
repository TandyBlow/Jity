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

export function rankStructuredActions(
  rows: readonly StructuredAction[],
  recent: ReadonlyArray<Pick<StructuredAction, 'verb' | 'objectId' | 'targetId' | 'locationId'>>,
  nameOf: (id: string) => string,
): ActionRanking[] {
  const recentSignatures = new Set(recent.map(signature));
  const recentVerbs = new Set(recent.map((row) => row.verb));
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
    if (recentSignatures.has(signature(row))) { score -= 2; reasons.push('recent_signature'); }
    if (!recentVerbs.has(row.verb)) { score += 1; reasons.push('new_verb'); }
    return { row, score, reasons };
  }).sort((left, right) => right.score - left.score || left.row.id.localeCompare(right.row.id));
}
