/** Structured destinations carried by settled facts (`去向=entity:container[/slot]`).
 * Pure text parsing so both the settlement runner and the micro updates port
 * read the same channel without importing the browser runtime. */
import type { Id, WorldState } from '../../../types';

export interface FactDestination {
  containerId: string;
  slotId: string | null;
}

export interface DestinationConflict { entityId: string; kept: FactDestination; dropped: FactDestination }

/** First hint wins, matching the point-level merge; a second differing hint for
 * the same entity is a conflict, not a silent overwrite. */
export function readDestinations(texts: string[], conflicts?: DestinationConflict[]): Map<string, FactDestination> {
  const map = new Map<string, FactDestination>();
  for (const text of texts) {
    for (const match of text.matchAll(/去向=([^:；\s]+):([^/\s；]+)(?:\/([^\s；]+))?/gu)) {
      const next = { containerId: match[2], slotId: match[3] ?? null };
      const prev = map.get(match[1]);
      if (prev && (prev.containerId !== next.containerId || (prev.slotId ?? null) !== next.slotId)) {
        conflicts?.push({ entityId: match[1], kept: prev, dropped: next });
        continue;
      }
      map.set(match[1], next);
    }
  }
  return map;
}

/** A fact's `去向=` must agree with the committed state. A point-level
 * first-wins merge can drop a later group's move; its fact must not reach the
 * narrator as if the move happened. The state is authoritative. */
export function destinationsMatchState(state: WorldState, text: string): boolean {
  for (const [entityId, destination] of readDestinations([text])) {
    const position = state.characters[entityId]?.position ?? state.items[entityId]?.position;
    if (!position || position.containerId !== destination.containerId) return false;
    if (destination.slotId != null && (position.slotId ?? null) !== destination.slotId) return false;
  }
  return true;
}

/** Registered location named by a text. A full-name match always wins over a
 * suffix match, even when the suffix appears later (西回廊 vs 东回廊). Suffix
 * matches need a unique location; 庭院→中央庭院 is allowed, 回廊 is ambiguous. */
export function matchLocation(state: WorldState, text: string): { id: Id; at: number; name: string } | null {
  const full: Array<{ id: Id; at: number; name: string }> = [];
  const suffix: Array<{ id: Id; at: number; name: string }> = [];
  for (const [id, location] of Object.entries(state.initial.locations)) {
    const name = location.name ?? '';
    if (name.length < 2) continue;
    const at = text.lastIndexOf(name);
    if (at >= 0) {
      full.push({ id, at, name });
      continue;
    }
    for (let cut = 1; cut <= name.length - 2; cut += 1) {
      const part = name.slice(cut);
      const index = text.lastIndexOf(part);
      if (index >= 0) { suffix.push({ id, at: index, name: part }); break; }
    }
  }
  if (full.length) {
    full.sort((left, right) => right.at - left.at || right.name.length - left.name.length);
    // 同一位置的长短名（钟楼 vs 钟楼顶层）取更长者；同长不同地点才算歧义
    if (full.length > 1 && full[0].at === full[1].at && full[0].name.length === full[1].name.length) return null;
    return full[0];
  }
  if (!suffix.length) return null;
  suffix.sort((left, right) => right.at - left.at || right.name.length - left.name.length);
  if (suffix.length > 1 && (suffix[0].at === suffix[1].at || suffix[0].name === suffix[1].name)) return null;
  return suffix[0];
}

/** Wording that asserts a movement happened or was attempted. */
export const MOVEMENT_WORDS = ['走进', '走入', '走到', '走向', '走过', '走出', '走回', '进入', '来到', '回到', '退回', '退到', '跑到', '冲向', '赶到', '爬上', '走下', '走上', '上楼', '下楼', '钻出', '穿过', '递给', '交给', '塞给', '递到', '放进', '放到', '放在', '塞进', '送到'] as const;

/** `往/朝/向 + 地点 + 走` 句式；「方向」是朝向不是到达，排除。 */
export const TOWARD_MOVE = /(?:往|朝|向)[^，。；,！？]{1,10}?(?<!方向)(?:走|跑|移动|挪动)/u;

/** Wording that says the attempt did not take effect; such a fact is a
 * confirmed no-change, not an uncertain one. */
export const FAILURE_WORDS = ['没有', '没能', '未能', '未', '被阻止', '拦住', '拦下', '被挡住', '失败', '落空', '无法',
  '拉不开', '打不开', '推不开', '掀不开', '卡住', '卡死', '纹丝不动'] as const;

/** Wording that could change an appearance; anything here is uncertain and
 * must go to the LLM appearance stage. */
export const APPEARANCE_WORDS = ['穿', '脱', '擦', '洗', '湿', '血', '沾', '脏', '破', '裂', '换', '戴', '摘', '缠', '绑', '挂', '撕', '染'] as const;
