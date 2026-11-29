import { describe, expect, it } from 'vitest';
import { CARE_TRAIT, CAUTION_TRAIT, PersonalityLedger } from './personality-ledger';

const names = { care: CARE_TRAIT, caution: CAUTION_TRAIT };
const care = { care: true, dangerFail: false };

describe('personality tendency ledger (S36)', () => {
  it('adds a care trait only after three points, once', () => {
    const ledger = new PersonalityLedger();
    ledger.enter('p1'); expect(ledger.observe('a', care, new Set(), names)).toEqual([]);
    ledger.enter('p2'); expect(ledger.observe('a', care, new Set(), names)).toEqual([]);
    ledger.enter('p3'); expect(ledger.observe('a', care, new Set(), names)).toEqual([CARE_TRAIT]);
    ledger.enter('p4'); expect(ledger.observe('a', care, new Set([CARE_TRAIT]), names)).toEqual([]);
  });

  it('counts one point once even when several groups settle in it', () => {
    const ledger = new PersonalityLedger();
    ledger.enter('p1');
    expect(ledger.observe('a', care, new Set(), names)).toEqual([]);
    expect(ledger.observe('a', care, new Set(), names)).toEqual([]);
    expect(ledger.observe('a', care, new Set(), names)).toEqual([]);
    // Three groups of one point are one point's evidence, not three.
    ledger.enter('p2'); expect(ledger.observe('a', care, new Set(), names)).toEqual([]);
    ledger.enter('p3'); expect(ledger.observe('a', care, new Set(), names)).toEqual([CARE_TRAIT]);
  });

  it('does not add a trait from a single failure', () => {
    const ledger = new PersonalityLedger();
    const fail = { care: false, dangerFail: true };
    ledger.enter('p1');
    expect(ledger.observe('a', fail, new Set(), names)).toEqual([]);
    ledger.enter('p2');
    expect(ledger.observe('a', fail, new Set(), names)).toEqual([]);
  });

  it('removes an unreinforced trait after the decay window', () => {
    const ledger = new PersonalityLedger();
    for (const point of ['p1', 'p2', 'p3']) {
      ledger.enter(point);
      ledger.observe('a', care, new Set(), names);
    }
    const active = [{ id: 'change_1', text: CARE_TRAIT }];
    ledger.enter('p4');
    expect(ledger.decay('a', active)).toEqual([]);
    for (let i = 5; i <= 9; i += 1) ledger.enter(`p${i}`);
    // Six points after the reinforcement still keep it; the seventh removes it.
    expect(ledger.decay('a', active)).toEqual([]);
    ledger.enter('p10');
    expect(ledger.decay('a', active)).toEqual(['change_1']);
  });

  it('reinforcement refreshes the decay window', () => {
    const ledger = new PersonalityLedger();
    for (const point of ['p1', 'p2', 'p3']) {
      ledger.enter(point);
      ledger.observe('a', care, new Set(), names);
    }
    const active = [{ id: 'change_1', text: CARE_TRAIT }];
    ledger.enter('p4');
    ledger.observe('a', care, new Set([CARE_TRAIT]), names);
    for (let i = 5; i <= 9; i += 1) ledger.enter(`p${i}`);
    expect(ledger.decay('a', active)).toEqual([]);
  });

  it('needs three fresh points to re-earn a decayed trait', () => {
    const ledger = new PersonalityLedger();
    for (const point of ['p1', 'p2', 'p3']) {
      ledger.enter(point);
      ledger.observe('a', care, new Set(), names);
    }
    const active = [{ id: 'change_1', text: CARE_TRAIT }];
    for (let i = 4; i <= 10; i += 1) ledger.enter(`p${i}`);
    expect(ledger.decay('a', active)).toEqual(['change_1']);
    // The three points that earned the trait are spent with it.
    expect(ledger.observe('a', care, new Set(), names)).toEqual([]);
    ledger.enter('p11'); expect(ledger.observe('a', care, new Set(), names)).toEqual([]);
    ledger.enter('p12'); expect(ledger.observe('a', care, new Set(), names)).toEqual([CARE_TRAIT]);
  });

  it('adopts a restored active trait without refreshing it', () => {
    const ledger = new PersonalityLedger();
    ledger.enter('p1');
    ledger.adopt('a', CAUTION_TRAIT);
    const active = [{ id: 'change_9', text: CAUTION_TRAIT }];
    for (let i = 2; i <= 7; i += 1) ledger.enter(`p${i}`);
    expect(ledger.decay('a', active)).toEqual([]);
    ledger.enter('p8');
    expect(ledger.decay('a', active)).toEqual(['change_9']);
  });
});
