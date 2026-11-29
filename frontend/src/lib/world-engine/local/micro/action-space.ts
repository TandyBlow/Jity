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

function purposeText(actor: string, person: string, verb: string, topic: string): string {
  const situation = /(?:情况|状态|型号|伤势|位置)$/u.test(topic) ? topic : `${topic}的情况`;
  switch (verb) {
    case '询问': return `${actor}向${person}询问${situation}。`;
    case '提醒': return `${actor}提醒${person}注意${topic}。`;
    case '报告': return `${actor}向${person}报告${situation}。`;
    case '求助': return `${actor}请${person}帮忙处理${topic}。`;
    default: return `${actor}和${person}核对${topic}。`;
  }
}

/** A short, grammatical topic for purpose texts: entity names first, then the
 * object of a goal verb; never a raw goal slice, and never across 不是/而是. */
export function topicOf(goal: string): string {
  const cleaned = goal.replace(/的(?:情况|事情|内容)$/u, '').replace(/[，。；、]/gu, '');
  const clause = /(?:说明|确认|报告|查看|找到|拿到|恢复|联络|通知|处置|搬运|留出|准备|安排|布置|交给|送到|接应|掩护|核实|让)([^，。；]{1,16})/u.exec(cleaned);
  const head = (clause?.[1] ?? cleaned).split(/(?:不是|而是|并且|并)/u)[0];
  const topic = head.replace(/^[是了的要把将]/u, '').trim();
  return topic.length >= 2 ? topic.slice(0, 12) : '当前情况';
}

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

  // 无任务关联的交互动词：保留自主行为空间。
  for (const person of scene.visible) {
    for (const verb of ['示意', '观察'] as const) {
      const category: ActionCategory = verb === '观察' ? 'observe' : 'communicate';
      push({ ...neutral, category, verb, text: personText(actorName, person.name, verb, scene.roomName), targetId: person.id });
    }
  }
  // 每件可达物品：查看/检查不改变位置；只有持有的物品才能放下或递给别人，
  // 避免同一回合两个 NPC 把同一件物品移向不同位置（position_invalid）。
  for (const item of items) {
    push({ ...neutral, category: 'observe', verb: '查看', text: `${actorName}查看${core(item.name)}。`, objectId: item.id });
    push({ ...neutral, category: 'observe', verb: '检查', text: `${actorName}检查${core(item.name)}的状态。`, objectId: item.id });
    if (!heldIds.has(item.id)) continue;
    push({ ...neutral, category: 'use', verb: '放下', text: `${actorName}放下${core(item.name)}。`, objectId: item.id });
    for (const person of scene.visible) {
      push({ ...neutral, category: 'assist', verb: '递给', text: `${actorName}把${core(item.name)}递给${person.name}。`, objectId: item.id, targetId: person.id });
    }
  }
  // 任务相关的地点/物品/人物：文本直接携带任务目的（topic）。
  for (const task of pending) {
    const purpose = { taskId: task.id, taskGoal: task.goal };
    const location = matchLocation(state, task.goal);
    const itemId = matchItems(task.goal, items, actorName)[0];
    const topic = location?.name
      ?? (itemId ? core(items.find((row) => row.id === itemId)?.name ?? itemId) : null)
      ?? topicOf(task.goal);
    if (location && location.id !== scene.roomId) {
      push({ ...purpose, category: 'move', verb: '走向', text: `${actorName}走向${location.name}。`, locationId: location.id });
    } else if (location && location.id === scene.roomId) {
      push({ ...purpose, category: 'guard', verb: '守住', text: `${actorName}守住${location.name}。`, locationId: location.id });
    }
    if (itemId) {
      const itemCore = core(items.find((row) => row.id === itemId)?.name ?? itemId);
      const held = heldIds.has(itemId);
      push({
        ...purpose, category: held ? 'use' : 'observe', verb: held ? '查看' : '检查',
        text: held ? `${actorName}把${itemCore}拿在手里查看。` : `${actorName}检查${itemCore}。`, objectId: itemId,
      });
    }
    for (const person of scene.visible) {
      for (const verb of ['询问', '提醒', '报告', '求助'] as const) {
        push({ ...purpose, category: 'communicate', verb, text: purposeText(actorName, person.name, verb, topic), targetId: person.id });
      }
    }
  }
  return out;
}
