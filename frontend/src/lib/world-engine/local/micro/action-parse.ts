/** Open action-parse reader (S43): the model returns an ActionStructure, the
 * engine validates ids and dependencies and consumes them. This module makes no
 * semantic decision; it only accepts, drops unknown ids, or rejects malformed
 * shapes. Unknown ids are dropped rather than invented; a bad shape returns
 * null and the caller records a parse failure. */
import type { Id, WorldState } from '../../types';
import type {
  ActionCategory, ActionCondition, ActionDestination, ActionStructure, SubAction,
} from '../semantics/actions/structure';

const CATEGORIES = new Set<ActionCategory>(['move', 'observe', 'communicate', 'assist', 'guard', 'hide', 'use', 'wait', 'other']);

export type ActionParser = (input: { text: string; state: WorldState; actorId: Id }) => ActionStructure | null | Promise<ActionStructure | null>;

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : null;
}

function knownIds(value: unknown, known: ReadonlySet<Id>): Id[] {
  if (!Array.isArray(value)) return [];
  const out: Id[] = [];
  for (const id of value) {
    if (typeof id === 'string' && known.has(id) && !out.includes(id)) out.push(id);
  }
  return out;
}

function destinationOf(value: unknown, state: WorldState): ActionDestination | null {
  const row = asRecord(value);
  if (!row) return null;
  const entityId = typeof row.entityId === 'string' ? row.entityId : '';
  const containerId = typeof row.containerId === 'string' ? row.containerId : '';
  if (!entityId || !containerId) return null;
  const entityKnown = Boolean(state.characters[entityId] || state.items[entityId]);
  const containerKnown = Boolean(state.locations[containerId] || state.items[containerId] || state.characters[containerId]);
  if (!entityKnown || !containerKnown) return null;
  const slotId = typeof row.slotId === 'string' && row.slotId ? row.slotId : null;
  return { entityId, containerId, slotId };
}

function conditionOf(value: unknown, state: WorldState): ActionCondition | null {
  const row = asRecord(value);
  if (!row) return null;
  const stateText = typeof row.state === 'string' ? row.state.trim() : '';
  if (!stateText || stateText.length > 24) return null;
  const placeId = typeof row.placeId === 'string' && state.locations[row.placeId] ? row.placeId : null;
  return { placeId, state: stateText };
}

export function readActionStructure(value: unknown, state: WorldState, actorId: Id): ActionStructure | null {
  const payload = asRecord(value);
  if (!payload) return null;
  const rawSubs = Array.isArray(payload.subActions) ? payload.subActions : null;
  if (!rawSubs || !rawSubs.length || rawSubs.length > 6) return null;
  const characterIds = new Set(Object.keys(state.characters));
  const itemIds = new Set(Object.keys(state.items));
  const subs: SubAction[] = [];
  for (let index = 0; index < rawSubs.length; index += 1) {
    const row = asRecord(rawSubs[index]);
    if (!row) return null;
    const text = typeof row.text === 'string' ? row.text.trim() : '';
    if (!text || text.length > 80) return null;
    const id = typeof row.id === 'string' && row.id ? row.id : `sa${index + 1}`;
    const dependsRaw = Array.isArray(row.dependsOn) ? row.dependsOn : null;
    const dependsOn = dependsRaw
      ? dependsRaw.filter((dep): dep is string => typeof dep === 'string' && subs.some((sub) => sub.id === dep))
      : index ? [subs[index - 1].id] : [];
    const category = CATEGORIES.has(row.category as ActionCategory) ? row.category as ActionCategory : 'other';
    const sub: SubAction = {
      id, text, category,
      targetIds: knownIds(row.targetIds, characterIds),
      itemIds: knownIds(row.itemIds, itemIds),
      destination: destinationOf(row.destination, state),
      order: index + 1,
      dependsOn,
    };
    const condition = conditionOf(row.condition, state);
    if (condition) sub.condition = condition;
    const negated = knownIds(row.negatedObjects, new Set([...characterIds, ...itemIds]));
    if (negated.length) sub.negatedObjects = negated;
    const reference = asRecord(row.reference);
    if (reference && typeof reference.antecedentId === 'string'
      && (characterIds.has(reference.antecedentId) || itemIds.has(reference.antecedentId))) {
      sub.reference = {
        pronoun: typeof reference.pronoun === 'string' ? reference.pronoun.slice(0, 8) : '',
        antecedentId: reference.antecedentId,
      };
    }
    if (row.intentChange === 'abandon' || row.intentChange === 'switch') sub.intentChange = row.intentChange;
    if (typeof row.implicitGoal === 'string' && row.implicitGoal.trim()) sub.implicitGoal = row.implicitGoal.trim().slice(0, 40);
    subs.push(sub);
  }
  const targets = [...new Set(subs.flatMap((sub) => sub.targetIds))];
  const items = [...new Set(subs.flatMap((sub) => sub.itemIds))];
  return {
    category: subs[0].category,
    actorId,
    targetIds: targets,
    itemIds: items,
    destination: subs.length === 1 ? subs[0].destination : null,
    conditions: subs.map((sub) => sub.condition?.state).filter((stateText): stateText is string => Boolean(stateText)),
    subActions: subs,
  };
}
