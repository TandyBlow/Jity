// Acceptance probe: three continuous turns, one regeneration, one offline turn
// on the v3 narration arm. Captures narration text, status and engine timings.
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const url = process.argv[2];
const out = process.argv[3] ?? 'v3-acceptance.json';
const started = Date.now();
const result = { url, events: [], turns: [], regen: null, offline: null, error: null };
const browser = await chromium.launch({ channel: 'msedge', headless: true });
const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
const page = await context.newPage();

async function status() {
  return page.evaluate(() => ({
    phase: document.querySelector('[data-testid="narration-status"]')?.textContent ?? null,
    text: document.querySelector('[data-testid="narration-content"]')?.innerText ?? null,
    chars: (document.querySelector('[data-testid="narration-content"]')?.innerText ?? '').replace(/\s/g, '').length,
    turns: (window.__worldTurns ?? []).length,
  })).catch(() => null);
}
async function waitAccepted(ms = 180000) {
  await page.waitForFunction(() => {
    const s = document.querySelector('[data-testid="narration-status"]')?.textContent ?? '';
    const el = document.querySelector('[data-testid="narration-content"]');
    return s.includes('已接受') && Boolean(el && el.innerText.trim().length > 5);
  }, null, { timeout: ms }).catch(() => undefined);
}
async function submit(text) {
  const before = (await status())?.turns ?? 0;
  await page.fill('textarea', text);
  await page.waitForFunction(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.trim() === '行动');
    const ta = document.querySelector('textarea');
    return Boolean(b && !b.disabled && ta && !ta.disabled);
  }, null, { timeout: 300000 });
  await page.click('button:has-text("行动")');
  await page.waitForFunction((n) => (window.__worldTurns ?? []).length > n, before, { timeout: 180000 }).catch(() => undefined);
  await waitAccepted();
  const s = await status();
  const rec = await page.evaluate(() => {
    const t = (window.__worldTurns ?? []).slice(-1)[0] ?? null;
    const e = t?.engines?.find((x) => x.label === 'narration');
    return { modelId: t?.modelId ?? null, clocks: t?.clocks ?? null, lastGeneration: e?.lastGeneration ?? null };
  }).catch(() => null);
  return { text, at: Date.now() - started, ...s, record: rec };
}

try {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => window.__worldPhase === 'ready', null, { timeout: 300000 });
  result.events.push({ at: Date.now() - started, event: 'ready' });
  for (const text of [
    '我沿着服务巷的墙根往器材棚方向走，脚步放轻，注意前面的门口。',
    '我走到诺诺旁边，问她红蓝两方的控制区怎么划。',
    '我把胸前的护目镜拿起来，检查镜片有没有裂纹。',
  ]) result.turns.push(await submit(text));

  const regen = [...await page.locator('button').allInnerTexts()].find((t) => t.includes('重新生成'));
  if (regen) {
    const before = (await status())?.text ?? '';
    await page.getByRole('button', { name: /重新生成/ }).first().click({ timeout: 10000 }).catch(() => undefined);
    await waitAccepted();
    const after = await status();
    result.regen = { before, after, changed: after?.text !== before, at: Date.now() - started };
  } else result.regen = { missing: true };

  await context.setOffline(true);
  result.offline = await submit('我退回服务巷的墙边，靠着墙等外面的动静。');
  await context.setOffline(false);
} catch (error) {
  result.error = String(error).slice(0, 500);
} finally {
  result.totalMs = Date.now() - started;
  await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 5000))]).catch(() => undefined);
  writeFileSync(out, JSON.stringify(result, null, 1));
  process.exit(result.error ? 3 : 0);
}
