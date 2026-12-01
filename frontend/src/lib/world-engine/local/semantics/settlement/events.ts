/** D-149: confirmed settlement events. Action = what was attempted, Event =
 * what actually happened (occurred vs goal outcome), Delta = EntityDelta from
 * the per-field update models. Events never carry state changes themselves. */
import type { Id, WorldState } from '../../../types';

export type ActionOccurred = 'yes' | 'no' | 'blocked' | 'unknown';
export type GoalOutcome = 'achieved' | 'partial' | 'failed' | 'no_change' | 'unjudged';

export interface SettlementEvent {
  id: string;
  pointId: Id;
  groupId: Id;
  sequence: number;
  memberId: Id;
  actorId: Id;
  participants?: Id[];
  action: {
    kind: string;
    text: string;
    objectIds: Id[];
    targetIds: Id[];
    locationId?: Id;
  };
  occurred: ActionOccurred;
  goalOutcome: GoalOutcome;
  relatedEventIds?: Id[];
  details?: string;
}

/** Text-marker compatibility for S2 dual-write; S5 lets the settlement emit
 * fields directly and this parser becomes text output instead of input. */
export function readOutcomes(text: string): { occurred: ActionOccurred; goalOutcome: GoalOutcome } {
  if (/（被阻止）|\(被阻止\)/u.test(text)) return { occurred: 'blocked', goalOutcome: 'failed' };
  if (/（达到目的）|\(达到目的\)/u.test(text)) return { occurred: 'yes', goalOutcome: 'achieved' };
  if (/（只完成一部分）|\(只完成一部分\)/u.test(text)) return { occurred: 'yes', goalOutcome: 'partial' };
  if (/（没有成功）|\(没有成功\)|（失败）/u.test(text)) return { occurred: 'yes', goalOutcome: 'failed' };
  if (/（没有变化）|\(没有变化\)/u.test(text)) return { occurred: 'yes', goalOutcome: 'no_change' };
  return { occurred: 'unknown', goalOutcome: 'unjudged' };
}

export interface EventSource {
  id?: string;
  memberId: Id;
  text: string;
  occurred?: ActionOccurred;
  goalOutcome?: GoalOutcome;
  participants?: Id[];
  actionKind?: string;
  objectIds?: Id[];
  targetIds?: Id[];
  locationId?: Id;
  relatedEventIds?: Id[];
  details?: string;
}

export function buildSettlementEvents(
  pointId: Id, groupId: Id, sources: EventSource[],
): SettlementEvent[] {
  return sources.map((source, index) => {
    const markers = readOutcomes(source.text);
    return {
      id: source.id ?? `ev${index + 1}`,
      pointId,
      groupId,
      sequence: index,
      memberId: source.memberId,
      actorId: source.memberId,
      ...(source.participants?.length ? { participants: source.participants } : {}),
      action: {
        kind: source.actionKind ?? 'unknown',
        text: source.text,
        objectIds: source.objectIds ?? [],
        targetIds: source.targetIds ?? [],
        ...(source.locationId ? { locationId: source.locationId } : {}),
      },
      occurred: source.occurred ?? markers.occurred,
      goalOutcome: source.goalOutcome ?? markers.goalOutcome,
      ...(source.relatedEventIds?.length ? { relatedEventIds: source.relatedEventIds } : {}),
      ...(source.details ? { details: source.details } : {}),
    };
  });
}

export interface EventIssue { code: string; detail: string }

/** Structural checks only; never repairs or invents fields. */
export function validateSettlementEvents(state: WorldState, events: SettlementEvent[]): EventIssue[] {
  const issues: EventIssue[] = [];
  const known = (id: Id): boolean => Boolean(
    state.initial.characters[id] ?? state.initial.items[id] ?? state.initial.locations[id]);
  const ids = new Set<string>();
  for (const event of events) {
    if (ids.has(event.id)) issues.push({ code: 'duplicate_event', detail: event.id });
    ids.add(event.id);
    if (!known(event.actorId)) issues.push({ code: 'unknown_actor', detail: event.actorId });
    for (const participant of event.participants ?? []) {
      if (!known(participant)) issues.push({ code: 'unknown_participant', detail: participant });
    }
    for (const id of [...event.action.objectIds, ...event.action.targetIds]) {
      if (!known(id)) issues.push({ code: 'unknown_entity', detail: id });
    }
    if (event.action.locationId && !known(event.action.locationId)) {
      issues.push({ code: 'unknown_location', detail: event.action.locationId });
    }
  }
  const order = events.map((event) => event.sequence);
  if (order.some((value, index) => index > 0 && value < order[index - 1])) {
    issues.push({ code: 'sequence_disorder', detail: order.join(',') });
  }
  for (const event of events) {
    for (const related of event.relatedEventIds ?? []) {
      if (!ids.has(related)) issues.push({ code: 'unknown_related_event', detail: related });
    }
  }
  return issues;
}
