import { describe, expect, it } from 'vitest';
import { buildTestWorld } from '../semantics/actions/fixtures';
import { buildScene } from '../semantics/actions';
import { decideProtagonistAction } from './protagonist';

function sceneWith(personality: string, sanity: number, events: string[] = []) {
  const world = buildTestWorld();
  world.initial.characters.hero.initialPersonality = personality;
  world.characters.hero.sanity = sanity;
  return { world, scene: buildScene(world, 'hero', { events }) };
}

describe('protagonist autonomy (experimental)', () => {
  it('adjusts a risky locked-door kick for a cautious character', () => {
    const { world, scene } = sceneWith('遇事先退半步，谨慎', 60);
    const verdict = decideProtagonistAction({ text: '我踹开锁着的木门', scene, state: world });
    expect(verdict.decision).toBe('adjust');
    expect(verdict.text).toContain('先检查门锁');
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
