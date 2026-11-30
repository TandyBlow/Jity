/** Browser-local character knowledge (S38). Rebuilt by replaying committed
 * points; WorldState, TimelinePoint and stateDigest are untouched.
 *
 * What is derivable: own rooms, same-room characters, direct items, moves and
 * their witnesses, appearance changes, own task achievements. Told/read facts
 * only exist in the live settlement and travel as optional notes. */
import type { Id, InitialState, TimelinePoint, WorldState } from '../../types';
import { applyPoint, buildInitialState } from '../state';
import { roomOf } from '../prompt';

export type KnowledgeKind = 'location' | 'character' | 'item' | 'task' | 'event' | 'whereabouts';
export type KnowledgeRole = 'actor' | 'witness' | 'recipient' | 'told' | 'read';

export interface KnowledgeFact {
  id: string;
  subjectId: Id;
  kind: KnowledgeKind;
  objectId: Id;
  role: KnowledgeRole;
  viaId?: Id;
  confidence: number;
  pointId: Id;
  sequence: number;
  time: string;
  detail?: { from?: Id; to?: Id; text?: string; locationId?: Id; channel?: 'sight' | 'sound' | 'effect' };
}

export interface KnowledgeLedger { version: 1; worldId: Id; headPointId: Id; facts: KnowledgeFact[] }

export interface KnowledgeView {
  knows(kind: KnowledgeKind, objectId: Id): boolean;
  knowsLocation(id: Id): boolean;
  knowsCharacter(id: Id): boolean;
  knowsItem(id: Id): boolean;
  confidence(kind: KnowledgeKind, objectId: Id): number;
  fact(kind: KnowledgeKind, objectId: Id): KnowledgeFact | null;
}

const OWN = 1;
const SEEN = 0.8;
const EFFECT = 0.6;

function groupByRoom(rooms: Map<Id, Id>): Map<Id, Id[]> {
  const out = new Map<Id, Id[]>();
  for (const [id, room] of rooms) out.set(room, [...(out.get(room) ?? []), id]);
  return out;
}

function record(facts: Map<string, KnowledgeFact>, fact: KnowledgeFact): void {
  const prev = facts.get(fact.id);
  if (!prev || fact.confidence > prev.confidence
    || (fact.confidence === prev.confidence && fact.sequence < prev.sequence)) facts.set(fact.id, fact);
}

export function rebuildKnowledge(initial: InitialState, points: readonly TimelinePoint[], notes: readonly KnowledgeFact[] = []): KnowledgeLedger {
  const start = buildInitialState(initial);
  const facts = new Map<string, KnowledgeFact>();
  const learn = (subjectId: Id, kind: KnowledgeKind, objectId: Id, role: KnowledgeRole, confidence: number, point: { id: Id; sequence: number; time: string }, detail?: KnowledgeFact['detail'], viaId?: Id): void => {
    record(facts, {
      id: `${kind}:${subjectId}:${objectId}`, subjectId, kind, objectId, role, confidence,
      ...(viaId ? { viaId } : {}),
      pointId: point.id, sequence: point.sequence, time: point.time, ...(detail ? { detail } : {}),
    });
  };
  const seed = { id: 'initial', sequence: 0, time: start.time.dateTime };
  let state: WorldState = start;
  const seedRooms = new Map<Id, Id>();
  for (const id of Object.keys(start.characters)) seedRooms.set(id, roomOf(start, id));
  const seedByRoom = groupByRoom(seedRooms);
  for (const [id, room] of seedRooms) {
    learn(id, 'location', room, 'actor', OWN, seed, { locationId: room });
    learn(id, 'character', id, 'actor', OWN, seed);
  }
  for (const [room, ids] of seedByRoom) {
    for (const a of ids) for (const b of ids) if (a !== b) learn(a, 'character', b, 'witness', SEEN, seed);
  }
  for (const [itemId, item] of Object.entries(start.items)) {
    const holder = item.position.containerId;
    if (start.initial.locations[holder]) for (const id of seedByRoom.get(holder) ?? []) learn(id, 'item', itemId, 'witness', SEEN, seed);
    else if (start.characters[holder]) learn(holder, 'item', itemId, 'actor', OWN, seed, undefined, holder);
  }
  for (const [id, character] of Object.entries(start.characters)) {
    for (const taskId of Object.keys(character.tasks)) learn(id, 'task', taskId, 'actor', OWN, seed);
  }

  for (const point of [...points].sort((left, right) => left.sequence - right.sequence)) {
    const before = state;
    const after = applyPoint(before, point);
    const roomBefore = new Map<Id, Id>();
    const roomAfter = new Map<Id, Id>();
    for (const id of Object.keys(after.characters)) {
      roomBefore.set(id, roomOf(before, id));
      roomAfter.set(id, roomOf(after, id));
    }
    const byRoomBefore = groupByRoom(roomBefore);
    const byRoomAfter = groupByRoom(roomAfter);
    const at = { id: point.id, sequence: point.sequence, time: after.time.dateTime };
    for (const [id, room] of roomAfter) {
      learn(id, 'location', room, 'actor', OWN, at, { locationId: room });
      learn(id, 'character', id, 'actor', OWN, at);
    }
    for (const [room, ids] of byRoomAfter) {
      for (const a of ids) for (const b of ids) if (a !== b) learn(a, 'character', b, 'witness', SEEN, at);
    }
    for (const [itemId, item] of Object.entries(after.items)) {
      const holder = item.position.containerId;
      if (after.initial.locations[holder]) for (const id of byRoomAfter.get(holder) ?? []) learn(id, 'item', itemId, 'witness', SEEN, at);
      else if (after.characters[holder]) learn(holder, 'item', itemId, 'actor', OWN, at, undefined, holder);
    }
    for (const [entityId, delta] of Object.entries(point.entityDeltas)) {
      if (delta.positionSet != null) {
        if (after.characters[entityId]) {
          const from = roomBefore.get(entityId);
          const to = roomAfter.get(entityId);
          if (from) {
            learn(entityId, 'location', from, 'actor', OWN, at, { locationId: from });
            for (const id of byRoomBefore.get(from) ?? []) if (id !== entityId) learn(id, 'character', entityId, 'witness', SEEN, at);
          }
          if (to) {
            learn(entityId, 'location', to, 'actor', OWN, at, { locationId: to });
            for (const id of byRoomAfter.get(to) ?? []) if (id !== entityId) learn(id, 'character', entityId, 'witness', SEEN, at);
          }
        } else {
          const from = roomOf(before, entityId);
          const to = roomOf(after, entityId);
          for (const id of byRoomBefore.get(from) ?? []) learn(id, 'item', entityId, 'witness', EFFECT, at, { channel: 'effect', from });
          for (const id of byRoomAfter.get(to) ?? []) learn(id, 'item', entityId, 'witness', EFFECT, at, { channel: 'effect', to });
          const holder = delta.positionSet.containerId;
          if (after.characters[holder]) learn(holder, 'item', entityId, 'actor', OWN, at, undefined, holder);
        }
      }
      if (delta.appearanceChanges?.length) {
        const eventId = `appearance:${entityId}:${point.id}`;
        const room = roomAfter.get(entityId) ?? roomOf(after, entityId);
        if (after.characters[entityId]) learn(entityId, 'event', eventId, 'actor', OWN, at);
        for (const id of byRoomAfter.get(room) ?? []) if (id !== entityId) learn(id, 'event', eventId, 'witness', EFFECT, at);
      }
      for (const taskId of delta.tasksAchieved ?? []) learn(entityId, 'task', taskId, 'actor', OWN, at);
      for (const task of delta.subtasksAdded ?? []) learn(task.ownerId, 'task', task.id, 'actor', OWN, at);
    }
    state = after;
  }

  const head = points.length ? [...points].sort((left, right) => left.sequence - right.sequence)[points.length - 1] : null;
  for (const note of notes) {
    if (head && note.sequence > head.sequence) continue;
    record(facts, note);
  }
  return {
    version: 1,
    worldId: initial.worldId,
    headPointId: head?.id ?? 'initial',
    facts: [...facts.values()].sort((left, right) => left.sequence - right.sequence || left.id.localeCompare(right.id)),
  };
}

export function knowledgeView(ledger: KnowledgeLedger, subjectId: Id): KnowledgeView {
  const index = new Map<string, KnowledgeFact>();
  for (const fact of ledger.facts) {
    if (fact.subjectId !== subjectId) continue;
    const key = `${fact.kind}:${fact.objectId}`;
    const prev = index.get(key);
    if (!prev || fact.confidence > prev.confidence) index.set(key, fact);
  }
  const fact = (kind: KnowledgeKind, objectId: Id): KnowledgeFact | null => index.get(`${kind}:${objectId}`) ?? null;
  const confidence = (kind: KnowledgeKind, objectId: Id): number => fact(kind, objectId)?.confidence ?? 0;
  return {
    knows: (kind, objectId) => confidence(kind, objectId) >= 0.5,
    knowsLocation: (id) => confidence('location', id) >= 0.5,
    knowsCharacter: (id) => confidence('character', id) >= 0.5,
    knowsItem: (id) => confidence('item', id) >= 0.5,
    confidence,
    fact,
  };
}
