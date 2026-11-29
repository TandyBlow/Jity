// Regeneration probe: one turn, wait for the regenerate button to enable, click,
// and capture whether a new narration appears.
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const url = process.argv[2];
const out = process.argv[3] ?? 'v3-regen.json';
const started = Date.now();
const result = { url, events: [], error: null };
const browser = await chromium.launch({ channel: 'msedge', headless: true });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
page.on('pageerror', (e) => result.events.push({ at: Date.now() - started, pageerror: String(e).slice(0, 300) }));
page.on('console', (m) => { if (m.type() === 'error') result.events.push({ at: Date.now() - started, console: m.text().slice(0, 300) }); });
const state = () => page.evaluate(() => ({
  status: document.querySelector('[data-testid="narration-status"]')?.textContent ?? null,
  text: document.querySelector('[data-testid="narration-content"]')?.innerText ?? null,
  turns: (window.__worldTurns ?? []).length,
  regen: (() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.includes('重新生成'));
    return b ? { disabled: b.disabled, text: b.textContent?.trim() } : null;
  })(),
})).catch(() => null);
const waitAccepted = (ms) => page.waitForFunction(() => {
  const s = document.querySelector('[data-testid="narration-status"]')?.textContent ?? '';
  const el = document.querySelector('[data-testid="narration-content"]');
  return s.includes('已接受') && Boolean(el && el.innerText.trim().length > 5);
}, null, { timeout: ms }).catch(() => undefined);
try {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => window.__worldPhase === 'ready', null, { timeout: 300000 });
  const before0 = (await state())?.turns ?? 0;
  await page.fill('textarea', '我把胸前的护目镜拿起来，检查镜片有没有裂纹。');
  await page.waitForFunction(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.trim() === '行动');
    return Boolean(b && !b.disabled);
  }, null, { timeout: 300000 });
  await page.click('button:has-text("行动")');
  await page.waitForFunction((n) => (window.__worldTurns ?? []).length > n, before0, { timeout: 180000 }).catch(() => undefined);
  await waitAccepted(180000);
  result.first = await state();
  await page.waitForFunction(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.includes('重新生成'));
    return Boolean(b && !b.disabled);
  }, null, { timeout: 300000 }).catch(() => undefined);
  result.beforeRegen = await state();
  result.events.push({ at: Date.now() - started, event: 'regen-enabled', state: result.beforeRegen });
  await page.getByRole('button', { name: /重新生成/ }).first().click({ timeout: 10000 }).catch((e) => { result.clickError = String(e).slice(0, 200); });
  result.samples = [];
  for (let i = 0; i < 90; i += 1) {
    const s = await state();
    const phase = await page.evaluate(() => window.__worldPhase ?? null).catch(() => null);
    result.samples.push({ t: Date.now() - started, phase, status: s?.status ?? null, chars: (s?.text ?? '').length, turns: s?.turns ?? null });
    if (s?.status?.includes('已接受') && s?.text && s.text !== result.beforeRegen?.text) break;
    if (phase === 'error') break;
    await new Promise((r) => setTimeout(r, 2000));
  }
  result.after = await state();
  result.changed = Boolean(result.after?.text && result.after.text !== result.beforeRegen?.text);
} catch (error) {
  result.error = String(error).slice(0, 400);
} finally {
  result.totalMs = Date.now() - started;
  await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 5000))]).catch(() => undefined);
  writeFileSync(out, JSON.stringify(result, null, 1));
  process.exit(result.error ? 3 : 0);
}
