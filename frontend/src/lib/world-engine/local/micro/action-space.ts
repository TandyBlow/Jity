/** W1 prototype: structured NPC action candidates.
 *
 * Experimental module; not wired into the live page yet. Instead of selecting
 * among a handful of fixed sentences, enumerate {verb, object?, target?,
 * location?, purpose} combinations over every visible person and item, check
 * basic legality, and let a later scorer rank them. The goal is to raise the
 * candidate ceiling measured in S15 (2-9 distinct texts per NPC per 20 turns). */
import type { Id, WorldState } from '../../types';
import type { ActionCategory } from '../semantics/actions/structure';
import { matchItems } from '../semantics/actions/structure';
import { matchLocation } from '../semantics/settlement/fact-destinations';
import type { ActionScene } from '../semantics/actions/scene';

export interface StructuredAction {
  id: string;
  category: ActionCategory;
  verb: string;
  text: string;
  taskId: Id | null;
  taskGoal: string | null;
  objectId?: Id;
  targetId?: Id;
  locationId?: Id;
}

function core(name: string): string {
  const value = name.replace(/^.+?的/u, '');
  return value.length >= 2 ? value : name;
}

function personText(actor: string, person: string, verb: string, place: string): string {
  switch (verb) {
    case '询问': return `${actor}向${person}询问下一步。`;
    case '提醒': return `${actor}提醒${person}注意${place}。`;
    case '报告': return `${actor}向${person}报告${place}的情况。`;
    case '求助': return `${actor}向${person}求助。`;
    case '示意': return `${actor}给${person}打手势，示意对方压低身位。`;
    default: return `${actor}观察${person}的动静。`;
  }
}

const PERSON_VERBS = ['询问', '提醒', '报告', '求助', '示意', '观察'] as const;
const MAX_ACTIONS = 60;

export function structuredActionCandidates(
  scene: ActionScene,
  state: WorldState,
  recent: readonly string[] = [],
): StructuredAction[] {
  const out: StructuredAction[] = [];
  const seen = new Set<string>();
  const recentSet = new Set(recent);
  const push = (row: Omit<StructuredAction, 'id'>): void => {
    if (!row.text || seen.has(row.text) || recentSet.has(row.text)) return;
    if (out.length >= MAX_ACTIONS) return;
    seen.add(row.text);
    out.push({ id: `sa${out.length + 1}`, ...row });
  };
  const actorName = scene.actorName;
  const pending = scene.actor.tasks.filter((task) => task.status === 'pending').slice(0, 3);
  const heldIds = new Set(scene.actor.held.map((held) => held.id));
  const items = [...scene.items, ...scene.actor.held.filter((held) => !scene.items.some((item) => item.id === held.id))]
    .map((row) => ({ id: row.id, name: row.name }));
  const neutral = { taskId: null, taskGoal: null } as const;

  push({ ...neutral, category: 'wait', verb: '等待', text: `${actorName}留在${scene.roomName}等待。` });
  if (scene.recentEvents.length) {
    push({ ...neutral, category: 'observe', verb: '查看', text: `${actorName}查看${scene.roomName}里的变化。` });
  }

  // 每个可见人物 × 交互动词，不要求与当前任务相关（保留自主行为空间）。
  for (const person of scene.visible) {
    for (const verb of PERSON_VERBS) {
      const category: ActionCategory = verb === '观察' ? 'observe' : 'communicate';
      push({ ...neutral, category, verb, text: personText(actorName, person.name, verb, scene.roomName), targetId: person.id });
    }
  }
  // 每件可达物品 × 操作动词；递给每个人单独成候选。
  for (const item of items) {
    push({ ...neutral, category: 'observe', verb: '查看', text: `${actorName}查看${core(item.name)}。`, objectId: item.id });
    push({ ...neutral, category: 'observe', verb: '检查', text: `${actorName}检查${core(item.name)}的状态。`, objectId: item.id });
    push({ ...neutral, category: 'use', verb: heldIds.has(item.id) ? '放下' : '拿起', text: `${actorName}${heldIds.has(item.id) ? '放下' : '拿起'}${core(item.name)}。`, objectId: item.id });
    for (const person of scene.visible) {
      push({ ...neutral, category: 'assist', verb: '递给', text: `${actorName}把${core(item.name)}递给${person.name}。`, objectId: item.id, targetId: person.id });
    }
  }
  // 任务相关的地点：不同房间可前往，同房间可守住。
  for (const task of pending) {
    const purpose = { taskId: task.id, taskGoal: task.goal };
    const location = matchLocation(state, task.goal);
    if (!location) continue;
    if (location.id !== scene.roomId) {
      push({ ...purpose, category: 'move', verb: '走向', text: `${actorName}走向${location.name}。`, locationId: location.id });
    } else {
      push({ ...purpose, category: 'guard', verb: '守住', text: `${actorName}守住${location.name}。`, locationId: location.id });
    }
    const itemId = matchItems(task.goal, items, actorName)[0];
    if (itemId) push({ ...purpose, category: 'use', verb: '使用', text: `${actorName}用${core(items.find((row) => row.id === itemId)?.name ?? itemId)}处理手上的事。`, objectId: itemId });
  }
  return out;
}
