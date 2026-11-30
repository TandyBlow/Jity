import { describe, expect, it } from 'vitest';
import { buildTestWorld } from '../semantics/actions/fixtures';
import { buildScene } from '../semantics/actions';
import { decideProtagonistAction, buildProtagonistDecisionInput, readProtagonistVerdict } from './protagonist';
import runtimeWeights from '../../../../../public/micro/runtime-decision-lr.json';
import { createDecisionModel, runtimeDecisionText, type DecisionWeights } from './decision-model';

function sceneWith(personality: string, sanity: number, events: string[] = []) {
  const world = buildTestWorld();
  world.initial.characters.hero.initialPersonality = personality;
  world.characters.hero.sanity = sanity;
  return { world, scene: buildScene(world, 'hero', { events }) };
}

describe('protagonist autonomy (experimental)', () => {
  it('adjusts a risky locked-door kick for a cautious character and keeps the intent', () => {
    const { world, scene } = sceneWith('遇事先退半步，谨慎', 60);
    const verdict = decideProtagonistAction({ text: '我踹开锁着的木门', scene, state: world });
    expect(verdict.decision).toBe('adjust');
    expect(verdict.text).toContain('先检查门锁');
    // T35: a style adjustment must still contain the declared action.
    expect(verdict.preservesIntent).toBe(true);
    expect(verdict.text).toContain('踹开锁着的木门');
  });

  it('lets an impulsive character follow the same input', () => {
    const { world, scene } = sceneWith('急躁，直接动手', 60);
    expect(decideProtagonistAction({ text: '我踹开锁着的木门', scene, state: world }).decision).toBe('accept');
  });

  it('lets low sanity follow the risky input', () => {
    const { world, scene } = sceneWith('普通', 30);
    expect(decideProtagonistAction({ text: '我踹开锁着的木门', scene, state: world }).decision).toBe('accept');
  });

  it('hesitates when the risk is unclear and the character is neutral', () => {
    const { world, scene } = sceneWith('普通', 60);
    expect(decideProtagonistAction({ text: '我踹开锁着的木门', scene, state: world }).decision).toBe('hesitate');
  });

  it('accepts a plain action', () => {
    const { world, scene } = sceneWith('谨慎', 60);
    expect(decideProtagonistAction({ text: '我走进庭院', scene, state: world }).decision).toBe('accept');
  });

  it('judges the same charge from the situation, not the verb (S31c)', () => {
    const bare = sceneWith('普通', 60);
    expect(decideProtagonistAction({ text: '我直接冲进书房', scene: bare.scene, state: bare.world }).decision).toBe('hesitate');

    const geared = sceneWith('普通', 60);
    expect(decideProtagonistAction({
      text: '我直接冲进书房', scene: geared.scene, state: geared.world, conditions: { gear: true },
    }).decision).toBe('hesitate');

    const tasked = sceneWith('普通', 60);
    tasked.world.characters.hero.tasks.task_hero_key.goal = '冲进书房确认情况';
    tasked.world.initial.characters.hero.tasks.task_hero_key.goal = '冲进书房确认情况';
    const taskedScene = buildScene(tasked.world, 'hero');
    expect(decideProtagonistAction({
      text: '我直接冲进书房', scene: taskedScene, state: tasked.world, conditions: { gear: true },
    }).decision).toBe('accept');

    const injured = sceneWith('普通', 60);
    const hurt = decideProtagonistAction({
      text: '我直接冲进书房', scene: injured.scene, state: injured.world, conditions: { injured: true },
    });
    expect(hurt.decision).toBe('adjust');
    expect(hurt.text).toContain('伤情');
    expect(hurt.preservesIntent).toBe(false);

    const warned = sceneWith('普通', 60);
    const detour = decideProtagonistAction({
      text: '我直接冲进书房', scene: warned.scene, state: warned.world, conditions: { dangerKnown: true },
    });
    expect(detour.decision).toBe('adjust');
    expect(detour.text).toContain('绕到侧面');

    const eager = sceneWith('普通', 60);
    expect(decideProtagonistAction({
      text: '我直接冲进书房', scene: eager.scene, state: eager.world, conditions: { prove: true },
    }).decision).toBe('accept');

    const ready = sceneWith('普通', 60);
    expect(decideProtagonistAction({
      text: '我直接冲进书房', scene: ready.scene, state: ready.world, conditions: { gear: true, ready: true },
    }).decision).toBe('accept');
  });

  it('runs the same input across personalities and sanity as a decision matrix', () => {
    const inputs = ['我踹开锁着的木门', '我直接冲进交火区', '我朝红方人群开枪', '我强行翻越外廊护栏'];
    const conditions = [
      ['谨慎', 60], ['急躁', 60], ['普通', 60], ['普通', 30],
    ] as const;
    const table: string[] = [];
    for (const [personality, sanity] of conditions) {
      const { world, scene } = sceneWith(personality, sanity, ['远处传来枪声，有人受伤']);
      const decisions = inputs.map((text) => decideProtagonistAction({ text, scene, state: world }).decision);
      table.push(`${personality}/${sanity}: ${decisions.join(',')}`);
    }
    console.log(`[protagonist-matrix] ${table.join(' | ')}`);
    const cautious = sceneWith('谨慎', 60, ['远处传来枪声，有人受伤']);
    expect(inputs.map((text) => decideProtagonistAction({ text, scene: cautious.scene, state: cautious.world }).decision))
      .not.toContain('accept');
    const impulsive = sceneWith('急躁', 60);
    expect(inputs.map((text) => decideProtagonistAction({ text, scene: impulsive.scene, state: impulsive.world }).decision))
      .toEqual(['accept', 'accept', 'accept', 'accept']);
  });
});

describe('protagonist decision model port (S48)', () => {
  it('projects committed scene data and experiment flags into the model input', () => {
    const { scene } = sceneWith('谨慎', 55, ['诺诺的短枪贴着黄线']);
    const input = buildProtagonistDecisionInput({
      text: '我直接冲进庭院', scene,
      conditions: { gear: true, dangerKnown: true, prove: true },
    });
    expect(input.text).toBe('我直接冲进庭院');
    expect(input.personality).toContain('谨慎');
    expect(input.sanity).toBe(55);
    expect(input.tasks).toContain(scene.actor.tasks.find((task) => task.status === 'pending')?.goal);
    expect(input.knowledge).toContain('诺诺的短枪贴着黄线');
    expect(input.knowledge).toContain('护具已经穿戴好');
    expect(input.knowledge).toContain('知道那边正在交火');
    expect(input.knowledge).toContain('急着证明自己的能力');
    expect(input.experience).toEqual([]);
  });

  it('drives the runtime-lr arm end to end on committed scene data', () => {
    const model = createDecisionModel(runtimeWeights as unknown as DecisionWeights, runtimeDecisionText);
    const prove = buildProtagonistDecisionInput({
      text: '我直接冲进庭院。', scene: sceneWith('谨慎', 55).scene,
      conditions: { gear: true, prove: true },
    });
    expect(runtimeDecisionText(prove)).toBe('我直接冲进庭院。 护具已经穿戴好 急着证明自己的能力');
    expect(model(prove).decision).toBe('accept');
    const injured = buildProtagonistDecisionInput({
      text: '我直接冲进庭院。', scene: sceneWith('谨慎', 55).scene,
      conditions: { gear: true, injured: true },
    });
    expect(model(injured).decision).toBe('adjust');
  });

  it('accepts a valid model verdict and rejects unrealizable or unknown ones', () => {
    expect(readProtagonistVerdict({ decision: 'accept', reason: '' })?.decision).toBe('accept');
    expect(readProtagonistVerdict({ decision: 'hesitate', preservesIntent: false })?.reason).toBe('');
    expect(readProtagonistVerdict({ decision: 'adjust', reason: '先看看' })).toBeNull();
    expect(readProtagonistVerdict({ decision: 'adjust', text: '先检查门锁，再按你说的做' })?.text).toBe('先检查门锁，再按你说的做');
    expect(readProtagonistVerdict({ decision: 'charge' })).toBeNull();
    expect(readProtagonistVerdict({ decision: 'accept', preservesIntent: 'yes' })).toBeNull();
    expect(readProtagonistVerdict(null)).toBeNull();
  });
});
