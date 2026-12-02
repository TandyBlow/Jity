/** D-149: confirmed settlement events. Action = what was attempted, Event =
 * what actually happened (occurred vs goal outcome), Delta = EntityDelta from
 * the per-field update models. Events never carry state changes themselves. */
import type {
  ActionOccurred, GoalOutcome, Id, SettlementEvent, WorldState,
} from '../../../types';

export type { ActionOccurred, GoalOutcome, SettlementEvent } from '../../../types';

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
  destination?: { entityId: Id; containerId: Id; slotId: Id | null };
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
        ...(source.destination ? { destination: source.destination } : {}),
      },
      occurred: source.occurred ?? markers.occurred,
      goalOutcome: source.goalOutcome ?? markers.goalOutcome,
      ...(source.relatedEventIds?.length ? { relatedEventIds: source.relatedEventIds } : {}),
      ...(source.details ? { details: source.details } : {}),
    };
  });
}

/** Point-level events across settled groups: one global sequence, unique ids. */
export interface StagedAction {
  memberId: Id;
  structured?: {
    category?: string; itemIds?: Id[]; targetIds?: Id[];
    destination?: { entityId: Id; containerId: Id; slotId: Id | null } | null;
    subActions?: Array<{
      id: string; text: string; category?: string; targetIds?: Id[]; itemIds?: Id[];
      destination?: { entityId: Id; containerId: Id; slotId: Id | null } | null;
      order?: number; dependsOn?: string[];
    }>;
  };
}

/** One structured settled fact from the results lane (S5). The text is the
 * confirmed fact; the outcome is the model's per-fact direction, so a member
 * with several facts no longer shares one member-level result. */
export interface EventFact {
  groupId: Id;
  text: string;
  memberIds: Id[];
  actorId: Id;
  targetId?: Id;
  action?: string;
  outcome: string;
}

/** ResultOutcome -> the event's two axes. Unknown values stay unjudged rather
 * than borrowing the text marker. */
function factDirection(outcome: string): { occurred: ActionOccurred; goalOutcome: GoalOutcome } {
  switch (outcome) {
    case 'completed': return { occurred: 'yes', goalOutcome: 'achieved' };
    case 'partial': return { occurred: 'yes', goalOutcome: 'partial' };
    case 'failed': return { occurred: 'yes', goalOutcome: 'failed' };
    case 'blocked': return { occurred: 'blocked', goalOutcome: 'failed' };
    case 'unaffected': return { occurred: 'yes', goalOutcome: 'no_change' };
    default: return { occurred: 'unknown', goalOutcome: 'unjudged' };
  }
}

/** Point-level events across settled groups. One member with sub-actions yields
 * one event per sub-action (ordered, dependency-linked); a member's confirmed
 * facts yield one event per fact with that fact's own direction. Simple text
 * results without either keep a single event. `sourceFactId` binds the event to
 * the member's result row so task verification can cite it. */
export function buildPointEvents(
  pointId: Id,
  groups: Array<{ groupId: Id; results: Record<Id, string>; actions?: StagedAction[] }>,
  facts: EventFact[] = [],
): SettlementEvent[] {
  const events: SettlementEvent[] = [];
  for (const group of groups) {
    const byMember = new Map((group.actions ?? []).map((row) => [row.memberId, row.structured]));
    const entries = Object.entries(group.results)
      .filter(([, text]) => typeof text === 'string' && text.trim());
    const groupFacts = facts.filter((fact) => fact.groupId === group.groupId && fact.text.trim());
    entries.forEach(([memberId, text], index) => {
      const structured = byMember.get(memberId);
      const markers = readOutcomes(text);
      const factId = `f${index + 1}`;
      const subs = structured?.subActions ?? [];
      const memberFacts = groupFacts.filter((fact) => fact.actorId === memberId);
      if (subs.length) {
        const idOf = (subId: string): string => `ev_${group.groupId}_${memberId}_${subId}`;
        const ordered = [...subs].sort((left, right) => (left.order ?? 0) - (right.order ?? 0));
        // The prompt asks for one fact per sub-action, listed in array order;
        // pair by that order so each step keeps its own confirmed direction.
        // One member-level fact (the common 0.6B answer) applies to every
        // step; other count mismatches keep the text marker.
        const paired = memberFacts.length === subs.length;
        const memberDirection = memberFacts.length === 1 ? factDirection(memberFacts[0].outcome) : markers;
        for (const sub of ordered) {
          const fact = paired ? memberFacts[subs.indexOf(sub)] : undefined;
          const direction = fact ? factDirection(fact.outcome) : memberDirection;
          events.push({
            id: idOf(sub.id), pointId, groupId: group.groupId, sequence: events.length,
            memberId, actorId: memberId,
            action: {
              kind: sub.category ?? structured?.category ?? 'unknown',
              text: (fact?.text ?? sub.text ?? '').trim(),
              objectIds: sub.itemIds ?? [],
              targetIds: sub.targetIds ?? [],
              ...(sub.destination ? { destination: sub.destination } : {}),
            },
            occurred: direction.occurred, goalOutcome: direction.goalOutcome,
            sourceFactId: factId,
            ...(sub.dependsOn?.length ? { relatedEventIds: sub.dependsOn.map(idOf) } : {}),
          });
        }
        return;
      }
      if (memberFacts.length) {
        memberFacts.forEach((fact, factIndex) => {
          const direction = factDirection(fact.outcome);
          events.push({
            id: `ev_${group.groupId}_${memberId}_${factIndex + 1}`,
            pointId, groupId: group.groupId, sequence: events.length,
            memberId, actorId: memberId,
            action: {
              kind: structured?.category ?? 'unknown',
              text: fact.text,
              objectIds: structured?.itemIds ?? [],
              targetIds: structured?.targetIds ?? [],
              // The action lane's destination belongs to the member's move;
              // keep it on the first fact so a compound result does not claim
              // the same move twice.
              ...(factIndex === 0 && structured?.destination ? { destination: structured.destination } : {}),
            },
            occurred: direction.occurred, goalOutcome: direction.goalOutcome,
            sourceFactId: factId,
          });
        });
        return;
      }
      events.push({
        id: `ev_${group.groupId}_${memberId}`, pointId, groupId: group.groupId, sequence: events.length,
        memberId, actorId: memberId,
        action: {
          kind: structured?.category ?? 'unknown',
          text,
          objectIds: structured?.itemIds ?? [],
          targetIds: structured?.targetIds ?? [],
          ...(structured?.destination ? { destination: structured.destination } : {}),
        },
        occurred: markers.occurred, goalOutcome: markers.goalOutcome,
        sourceFactId: factId,
      });
    });
  }
  return events;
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

/** S5 prep: derive the legacy `去向=` marker from the event itself. During
 * dual-write this is compared against the settlement text; later the text is
 * rendered from these markers instead of being parsed into them. */
export function eventMarker(event: SettlementEvent): string | null {
  const destination = event.action.destination;
  if (!destination || event.occurred !== 'yes' || event.goalOutcome !== 'achieved') return null;
  const slot = destination.slotId ? `/${destination.slotId}` : '';
  return `去向=${destination.entityId}:${destination.containerId}${slot}`;
}

export function eventMarkers(events: SettlementEvent[]): string[] {
  return events.map(eventMarker).filter((marker): marker is string => Boolean(marker));
}

/** D-149 S5: only the destination marker is stripped — the event carries it.
 * Environment/information/涉及 clauses stay until events carry those fields. */
const MARKER_CLAUSE = /；?去向[=＝][^；。]*/gu;
export function cleanEventText(text: string): string {
  return text.replace(MARKER_CLAUSE, '').replace(/[；;]，?$/u, '').trim();
}
