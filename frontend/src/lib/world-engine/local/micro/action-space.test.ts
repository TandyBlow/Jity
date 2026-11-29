import { describe, expect, it } from 'vitest';
import { buildTestWorld, withPosition } from '../semantics/actions/fixtures';
import { buildScene } from '../semantics/actions';
import { structuredActionCandidates } from './action-space';

function state() {
  const world = buildTestWorld();
  world.characters.hero.tasks.task_hero_key.goal = '把手电打开并确认电量';
  world.initial.characters.hero.tasks.task_hero_key.goal = '把手电打开并确认电量';
  return world;
}

describe('structured action candidates (W1 prototype)', () => {
  it('combines verbs with the held item and visible characters', () => {
    const world = state();
    const rows = structuredActionCandidates(buildScene(world, 'hero'), world);
    const categories = new Set(rows.map((row) => row.category));
    expect(categories).toEqual(new Set(['observe', 'use', 'communicate', 'assist', 'wait']));
    expect(rows.some((row) => row.objectId === 'torch')).toBe(true);
    expect(rows.some((row) => row.targetId === 'ally' && row.verb === '求助')).toBe(true);
    expect(rows.some((row) => row.category === 'assist' && row.objectId === 'torch')).toBe(true);
    expect(rows.some((row) => row.text.includes('处理手上的事'))).toBe(false);
  });

  it('moves only held items: no 递给 or 放下 for a visible but unheld item', () => {
    const world = state();
    const rows = structuredActionCandidates(buildScene(world, 'hero'), world);
    const crate = rows.filter((row) => row.objectId === 'crate');
    expect(crate.length).toBeGreaterThan(0);
    expect(crate.some((row) => row.verb === '递给' || row.verb === '放下')).toBe(false);
    expect(rows.some((row) => row.objectId === 'torch' && row.verb === '递给')).toBe(true);
  });

  it('stages a task: approach when away, confirm when on site', () => {
    const world = state();
    world.characters.hero.tasks.task_hero_key.goal = '确认书房的路线';
    world.initial.characters.hero.tasks.task_hero_key.goal = '确认书房的路线';
    const away = structuredActionCandidates(buildScene(world, 'hero'), world);
    expect(away.some((row) => row.planStage === 'approach' && row.locationId === 'study')).toBe(true);
    const onSite = withPosition(world, 'hero', { containerId: 'study' });
    const here = structuredActionCandidates(buildScene(onSite, 'hero'), onSite);
    expect(here.some((row) => row.planStage === 'confirm' && row.locationId === 'study')).toBe(true);
  });

  it('does not repeat the room name in a confirm text', () => {
    const world = state();
    world.characters.hero.tasks.task_hero_key.goal = '确认大厅';
    world.initial.characters.hero.tasks.task_hero_key.goal = '确认大厅';
    const rows = structuredActionCandidates(buildScene(world, 'hero'), world);
    const confirm = rows.find((row) => row.planStage === 'confirm' && row.locationId === 'hall');
    expect(confirm?.text).toContain('确认现场情况');
    expect(confirm?.text).not.toContain('确认大厅');
  });

  it('lets a leader delegate a scout instead of going personally', () => {
    const world = state();
    world.initial.characters.ally.initialPersonality = '带领蓝方，果断，习惯先确认路线。';
    world.characters.ally.tasks.task_ally_watch.goal = '去书房确认撤离路线';
    world.initial.characters.ally.tasks.task_ally_watch.goal = '去书房确认撤离路线';
    const scene = buildScene(world, 'ally');
    const rows = structuredActionCandidates(scene, world);
    expect(rows.some((row) => row.planStage === 'delegate' && row.text.includes('路明非') && row.locationId === 'study')).toBe(true);
  });

  it('answers a delegation naming this actor with a move to the place', () => {
    const world = state();
    const scene = buildScene(world, 'ally', { events: ['楚子航让阿宁去书房查看情况'] });
    const rows = structuredActionCandidates(scene, world);
    const delegated = rows.find((row) => row.delegated && row.locationId === 'study');
    expect(delegated?.planStage).toBe('approach');
    expect(delegated?.text).toContain('被委派');
  });

  it('does not walk to a location the actor does not know (S38)', () => {
    const world = state();
    world.characters.hero.tasks.task_hero_key.goal = '去书房确认撤离路线';
    world.initial.characters.hero.tasks.task_hero_key.goal = '去书房确认撤离路线';
    const scene = buildScene(world, 'hero');
    const blind = structuredActionCandidates(scene, world, [], new Set(['hall']));
    expect(blind.some((row) => row.category === 'move' && row.locationId === 'study')).toBe(false);
    expect(blind.some((row) => row.verb === '打听' || row.verb === '找路')).toBe(true);
    const aware = structuredActionCandidates(scene, world, [], new Set(['hall', 'study']));
    expect(aware.some((row) => row.category === 'move' && row.locationId === 'study')).toBe(true);
  });

  it('attaches a condition-based benefit to task candidates', () => {
    const world = state();
    world.characters.hero.tasks.task_hero_key.goal = '打开手电并确认电量';
    world.initial.characters.hero.tasks.task_hero_key.goal = '打开手电并确认电量';
    const rows = structuredActionCandidates(buildScene(world, 'hero'), world);
    const support = rows.find((row) => row.planStage === 'support' && row.taskId === 'task_hero_key');
    expect(support?.benefit).toBeGreaterThanOrEqual(1.5);
    const located = state();
    located.characters.hero.tasks.task_hero_key.goal = '确认书房的撤离路线';
    located.initial.characters.hero.tasks.task_hero_key.goal = '确认书房的撤离路线';
    const approach = structuredActionCandidates(buildScene(located, 'hero'), located)
      .find((row) => row.planStage === 'approach');
    expect(approach?.benefit).toBe(1);
  });

  it('keeps every referenced entity legal and texts unique', () => {
    const world = state();
    const rows = structuredActionCandidates(buildScene(world, 'hero'), world);
    expect(new Set(rows.map((row) => row.text)).size).toBe(rows.length);
    for (const row of rows) {
      if (row.objectId) expect(world.initial.items[row.objectId]).toBeTruthy();
      if (row.targetId) expect(world.initial.characters[row.targetId]).toBeTruthy();
      if (row.locationId) expect(world.initial.locations[row.locationId]).toBeTruthy();
    }
  });

  it('drops an exact repeat from the recent history', () => {
    const world = state();
    const scene = buildScene(world, 'hero');
    const first = structuredActionCandidates(scene, world);
    const repeat = first[0]!.text;
    const second = structuredActionCandidates(scene, world, [repeat]);
    expect(second.some((row) => row.text === repeat)).toBe(false);
  });
});
