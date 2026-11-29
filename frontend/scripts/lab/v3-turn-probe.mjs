// One real page turn on the v3 narration arm: capture phase timings, narration
// text, arm identity and the turn record. Closes the browser on every path.
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const url = process.argv[2];
const out = process.argv[3] ?? 'v3-turn.json';
const turnText = process.argv[4] ?? '我沿着服务巷的墙根往器材棚方向走，脚步放轻，注意前面的门口。';
const budgetMs = Number(process.argv[5] ?? 420000);
const started = Date.now();
const result = { url, startedAt: new Date().toISOString(), events: [], turn: null, error: null };
const browser = await chromium.launch({ channel: 'msedge', headless: true });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
page.on('console', (m) => { if (m.type() === 'error') result.events.push({ at: Date.now() - started, error: m.text().slice(0, 300) }); });
try {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => window.__worldPhase === 'ready', null, { timeout: 300000 });
  result.events.push({ at: Date.now() - started, event: 'ready' });
  result.arm = await page.evaluate(() => window.__worldArm ?? null);
  await page.fill('textarea', turnText);
  await page.waitForFunction(() => {
    const b = [...document.querySelectorAll('button')].find((x) => x.textContent?.trim() === '行动');
    return Boolean(b && !b.disabled);
  }, { timeout: 20000 });
  await page.click('button:has-text("行动")');
  result.events.push({ at: Date.now() - started, event: 'submitted' });
  await page.waitForFunction(() => window.__worldPhase === 'ready' && (window.__worldTurns?.length ?? 0) > 0, null, { timeout: budgetMs });
  result.events.push({ at: Date.now() - started, event: 'turn-done' });
  const turns = await page.evaluate(() => window.__worldTurns ?? []);
  result.turn = turns[turns.length - 1];
  result.turnCount = turns.length;
  result.stateDigest = await page.evaluate(() => window.__worldStateDigest ?? null);
  await page.waitForFunction(() => {
    const el = document.querySelector('[data-testid="narration-content"]');
    const status = document.querySelector('[data-testid="narration-status"]')?.textContent ?? '';
    return Boolean(el && el.innerText.trim().length > 10 && (status.includes('已接受') || status.includes('失败')));
  }, null, { timeout: 180000 }).catch(() => undefined);
  result.narration = await page.evaluate(() => document.querySelector('[data-testid="narration-content"]')?.innerText ?? null).catch(() => null);
  result.narrationStatus = await page.evaluate(() => document.querySelector('[data-testid="narration-status"]')?.textContent ?? null).catch(() => null);
  result.bodyText = await page.evaluate(() => document.body.innerText.slice(0, 2000)).catch(() => null);
} catch (error) {
  result.error = String(error).slice(0, 500);
  result.phase = await page.evaluate(() => window.__worldPhase ?? null).catch(() => null);
} finally {
  await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 5000))]).catch(() => undefined);
  result.totalMs = Date.now() - started;
  writeFileSync(out, JSON.stringify(result, null, 1));
  process.exit(result.error ? 3 : 0);
}
