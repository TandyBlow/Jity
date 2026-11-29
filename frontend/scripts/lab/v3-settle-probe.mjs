// Settle/feed/regeneration probe: after a turn fully settles, capture the reading
// feed, then click regenerate and compare the feed again.
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const url = process.argv[2];
const out = process.argv[3] ?? 'v3-settle.json';
const started = Date.now();
const result = { url, events: [], error: null };
const browser = await chromium.launch({ channel: 'msedge', headless: true });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
const feed = () => page.evaluate(() => {
  const entries = document.querySelector('[class*="entries"]');
  return {
    feed: entries ? entries.innerText.slice(0, 1500) : null,
    body: document.body.innerText.slice(0, 1500),
    phase: window.__worldPhase ?? null,
    busyButton: (() => {
      const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.trim() === '行动');
      return b ? !b.disabled : null;
    })(),
    regenDisabled: (() => {
      const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.includes('重新生成'));
      return b ? b.disabled : null;
    })(),
  };
}).catch(() => null);
try {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => window.__worldPhase === 'ready', null, { timeout: 300000 });
  result.events.push({ at: Date.now() - started, event: 'ready' });
  await page.fill('textarea', '我把胸前的护目镜拿起来，检查镜片有没有裂纹。');
  await page.waitForFunction(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.trim() === '行动');
    return Boolean(b && !b.disabled);
  }, null, { timeout: 120000 });
  await page.click('button:has-text("行动")');
  await page.waitForFunction(() => (window.__worldTurns ?? []).length > 0, null, { timeout: 180000 });
  result.afterTurn = await feed();
  await page.waitForFunction(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.trim() === '行动');
    return Boolean(b && !b.disabled);
  }, null, { timeout: 300000 }).catch(() => undefined);
  result.afterSettle = await feed();
  result.events.push({ at: Date.now() - started, event: 'settled', state: result.afterSettle });
  const regen = page.getByRole('button', { name: /重新生成/ }).first();
  await regen.click({ timeout: 10000 }).catch((e) => { result.clickError = String(e).slice(0, 200); });
  await page.waitForFunction(() => window.__worldPhase === 'streaming', null, { timeout: 60000 }).catch(() => undefined);
  await page.waitForFunction(() => window.__worldPhase === 'ready', null, { timeout: 180000 }).catch(() => undefined);
  await new Promise((r) => setTimeout(r, 3000));
  result.afterRegen = await feed();
  result.changed = result.afterSettle?.feed !== result.afterRegen?.feed;
} catch (error) {
  result.error = String(error).slice(0, 400);
} finally {
  result.totalMs = Date.now() - started;
  await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 5000))]).catch(() => undefined);
  writeFileSync(out, JSON.stringify(result, null, 1));
  process.exit(result.error ? 3 : 0);
}
