// Read the saved progress record, regenerate narration, read again, and report
// which top-level fields changed. Narration-only regeneration must leave world
// state and digests untouched.
import { writeFileSync } from 'node:fs';
import { chromium } from 'playwright';

const url = process.argv[2];
const out = process.argv[3] ?? 'v3-save.json';
const started = Date.now();
const result = { url, events: [], error: null };
const browser = await chromium.launch({ channel: 'msedge', headless: true });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
const readRecord = () => page.evaluate(() => new Promise((resolve) => {
  const open = indexedDB.open('jity-local-progress');
  open.onerror = () => resolve({ error: String(open.error) });
  open.onsuccess = () => {
    const db = open.result;
    if (!db.objectStoreNames.contains('progress')) { resolve({ error: 'no store' }); return; }
    const get = db.transaction('progress', 'readonly').objectStore('progress').getAll();
    get.onerror = () => resolve({ error: String(get.error) });
    get.onsuccess = () => resolve({ rows: get.result });
  };
})).catch((e) => ({ error: String(e) }));
try {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => window.__worldPhase === 'ready', null, { timeout: 300000 });
  result.before = await readRecord();
  await page.getByRole('button', { name: /重新生成/ }).first().click({ timeout: 10000 }).catch((e) => { result.clickError = String(e).slice(0, 200); });
  await page.waitForFunction(() => window.__worldPhase === 'streaming', null, { timeout: 60000 }).catch(() => undefined);
  await page.waitForFunction(() => window.__worldPhase === 'ready', null, { timeout: 180000 }).catch(() => undefined);
  await new Promise((r) => setTimeout(r, 3000));
  result.after = await readRecord();
  const summarize = (r) => {
    const row = r?.rows?.[0];
    if (!row) return null;
    const keys = Object.keys(row);
    const sizes = {};
    for (const k of keys) sizes[k] = JSON.stringify(row[k] ?? null).length;
    return { keys, sizes };
  };
  result.beforeSummary = summarize(result.before);
  result.afterSummary = summarize(result.after);
  const diff = [];
  const a = result.before?.rows?.[0]; const b = result.after?.rows?.[0];
  if (a && b) for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
    const sa = JSON.stringify(a[k] ?? null); const sb = JSON.stringify(b[k] ?? null);
    if (sa !== sb) diff.push({ key: k, beforeLen: sa.length, afterLen: sb.length, samePrefix: sa.slice(0, 120) === sb.slice(0, 120) });
  }
  result.diff = diff;
} catch (error) {
  result.error = String(error).slice(0, 400);
} finally {
  result.totalMs = Date.now() - started;
  await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 5000))]).catch(() => undefined);
  writeFileSync(out, JSON.stringify(result, null, 1));
  process.exit(result.error ? 3 : 0);
}
