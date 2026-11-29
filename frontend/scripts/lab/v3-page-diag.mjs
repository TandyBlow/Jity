// Diagnose why the v3 arm never reaches ready: log failed requests, 4xx/5xx
// responses, console messages, phase samples and visible error text.
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const url = process.argv[2];
const out = process.argv[3] ?? 'v3-diag.json';
const budgetMs = Number(process.argv[4] ?? 90000);
const started = Date.now();
const result = { url, events: [], phase: null, text: null };
const browser = await chromium.launch({ channel: 'msedge', headless: true });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
page.on('console', (m) => result.events.push({ at: Date.now() - started, t: 'console', level: m.type(), msg: m.text().slice(0, 300) }));
page.on('requestfailed', (r) => result.events.push({ at: Date.now() - started, t: 'reqfail', url: r.url().slice(0, 300), err: r.failure()?.errorText }));
page.on('response', (r) => { if (r.status() >= 400) result.events.push({ at: Date.now() - started, t: 'http', status: r.status(), url: r.url().slice(0, 300) }); });
try {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  const deadline = Date.now() + budgetMs;
  while (Date.now() < deadline) {
    const s = await page.evaluate(() => ({ phase: window.__worldPhase ?? null, arm: window.__worldArm ?? null, iso: Boolean(globalThis.crossOriginIsolated) })).catch(() => null);
    if (s) result.phase = s;
    if (s?.phase === 'ready' || s?.phase === 'error') break;
    await new Promise((r) => setTimeout(r, 3000));
  }
  result.text = await page.evaluate(() => document.body.innerText.slice(0, 800)).catch(() => null);
} catch (e) { result.error = String(e).slice(0, 400); }
await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 5000))]).catch(() => undefined);
result.totalMs = Date.now() - started;
writeFileSync(out, JSON.stringify(result, null, 1));
process.exit(0);
