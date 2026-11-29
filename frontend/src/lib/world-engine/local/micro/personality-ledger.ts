/** Long-term tendency ledger for program personality changes (S36).
 *
 * A single care act or failure never changes personality. Three settlement
 * points with the same signal add one trait; a trait not reinforced for
 * DECAY_TICKS points is removed and its counter resets, so re-earning it needs
 * three fresh points.
 *
 * Counting is per point, not per settlement call: one point runs the
 * personality stage once per group, so all groups of a point share one key and
 * contribute at most one increment. The traits themselves persist in the
 * world's personalityChanges records with their source point; the ledger only
 * keeps the running counts, and rebuilds them from active records on restore.
 */
export interface PersonalitySignals {
  care: boolean;
  dangerFail: boolean;
}

export interface TraitNames {
  care: string;
  caution: string;
}

export interface ActiveTrait {
  id: string;
  text: string;
}

interface Row {
  care: number;
  fail: number;
  carePoint: string | null;
  failPoint: string | null;
  traits: Map<string, number>;
}

export const CARE_TRAIT = '愿意照护同伴';
export const CAUTION_TRAIT = '遇事先退半步';
export const TRAIT_THRESHOLD = 3;
export const DECAY_TICKS = 6;

const DEFAULT_NAMES: TraitNames = { care: CARE_TRAIT, caution: CAUTION_TRAIT };

export class PersonalityLedger {
  private ticks = 0;
  private pointKey: string | null = null;
  private rows = new Map<string, Row>();

  /** Enter one settlement point and return its ordinal. Groups of the same
   * point share the key, so they advance the clock only once. */
  enter(pointKey: string): number {
    if (pointKey !== this.pointKey) {
      this.pointKey = pointKey;
      this.ticks += 1;
    }
    return this.ticks;
  }

  get current(): number {
    return this.ticks;
  }

  private row(actor: string): Row {
    let row = this.rows.get(actor);
    if (!row) {
      row = { care: 0, fail: 0, carePoint: null, failPoint: null, traits: new Map() };
      this.rows.set(actor, row);
    }
    return row;
  }

  /** Record this point's signals once and return traits to add now. */
  observe(actor: string, signals: PersonalitySignals, activeTexts: ReadonlySet<string>, names: TraitNames = DEFAULT_NAMES): string[] {
    const row = this.row(actor);
    const point = this.pointKey ?? `tick_${this.ticks}`;
    if (signals.care && row.carePoint !== point) {
      row.care += 1;
      row.carePoint = point;
    }
    if (signals.dangerFail && row.failPoint !== point) {
      row.fail += 1;
      row.failPoint = point;
    }
    // A reinforced trait keeps its window open; the refresh happens in the
    // point that carried the signal, whether or not the trait existed then.
    if (signals.care && row.traits.has(names.care)) row.traits.set(names.care, this.ticks);
    if (signals.dangerFail && row.traits.has(names.caution)) row.traits.set(names.caution, this.ticks);
    const adds: string[] = [];
    const consider = (count: number, text: string) => {
      if (count < TRAIT_THRESHOLD) return;
      if (activeTexts.has(text) || row.traits.has(text)) return;
      row.traits.set(text, this.ticks);
      adds.push(text);
    };
    consider(row.care, names.care);
    consider(row.fail, names.caution);
    return adds;
  }

  /** Adopt an active record the ledger has not seen (restored save); never
   * refreshes a known trait, so decay still runs on schedule. A reload restarts
   * the clock, so the window restarts with it. */
  adopt(actor: string, text: string): void {
    if (!text) return;
    const row = this.row(actor);
    if (!row.traits.has(text)) row.traits.set(text, this.ticks);
  }

  /** Active trait record ids whose last reinforcement is older than DECAY_TICKS
   * points. Removing a trait also clears its counter: the evidence that earned
   * it is spent, and three new points are needed to earn it again. */
  decay(actor: string, active: readonly ActiveTrait[], decayTicks = DECAY_TICKS, names: TraitNames = DEFAULT_NAMES): string[] {
    const row = this.rows.get(actor);
    if (!row) return [];
    const ids: string[] = [];
    for (const [text, last] of [...row.traits.entries()]) {
      if (this.ticks - last <= decayTicks) continue;
      const record = active.find((entry) => entry.text === text);
      if (record) ids.push(record.id);
      row.traits.delete(text);
      if (text === names.care) {
        row.care = 0;
        row.carePoint = null;
      }
      if (text === names.caution) {
        row.fail = 0;
        row.failPoint = null;
      }
    }
    return ids;
  }

  reset(): void {
    this.rows.clear();
    this.ticks = 0;
    this.pointKey = null;
  }
}
