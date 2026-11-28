# -*- coding: utf-8 -*-
"""Generate the blind scoring page from the blind-8 packet."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
packet = json.load(open(HERE / 'tuple-blind' / 'packet.json', encoding='utf8'))
data = [{'id': p['id'], 'input': p.get('input') or '', 'texts': p['texts']} for p in packet]
payload = json.dumps(data, ensure_ascii=False)
labels = json.dumps(['甲', '乙'], ensure_ascii=False)

html = f'''<title>元组分段盲评</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root {{
  --bg: #f4f5f7; --panel: #ffffff; --ink: #17191e; --muted: #5c6370;
  --line: #d8dce3; --accent: #2f5d50; --accent-soft: #e3efe9; --radius: 14px;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --bg: #111317; --panel: #171a20; --ink: #e9ebef; --muted: #9aa2ae;
    --line: #272c34; --accent: #7fbfa8; --accent-soft: #1d2b27; color-scheme: dark;
  }}
}}
:root[data-theme="dark"] {{
  --bg: #111317; --panel: #171a20; --ink: #e9ebef; --muted: #9aa2ae;
  --line: #272c34; --accent: #7fbfa8; --accent-soft: #1d2b27; color-scheme: dark;
}}
* {{ box-sizing: border-box }}
body {{
  margin: 0; background: var(--bg); color: var(--ink);
  font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif;
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 28px 56px; line-height: 1.6;
}}
main, header, footer {{ max-width: 760px; margin-left: auto; margin-right: auto }}
main {{ display: grid; gap: 22px }}
header {{ margin-bottom: 22px }}
h1 {{ font-size: 1.5rem; margin: 0 0 6px; text-wrap: balance }}
.lede {{ color: var(--muted); margin: 0; max-width: 60ch }}
.progress {{ margin-top: 14px; display: flex; align-items: center; gap: 12px; color: var(--muted); font-size: .92rem }}
.bar {{ flex: 1; height: 6px; background: var(--line); border-radius: 999px; overflow: hidden }}
.bar i {{ display: block; height: 100%; width: 0; background: var(--accent); transition: width .25s }}
article {{ background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 18px 18px 14px }}
.item-id {{ font-size: .78rem; letter-spacing: .08em; color: var(--muted) }}
.input {{ margin: 4px 0 14px; color: var(--muted); font-size: .9rem }}
.pair {{ display: grid; gap: 14px }}
@media (min-width: 720px) {{ .pair {{ grid-template-columns: 1fr 1fr }} }}
.text-card {{ border: 1px solid var(--line); border-radius: 10px; padding: 12px; min-width: 0 }}
.text-card h2 {{ font-size: .82rem; margin: 0 0 8px; color: var(--accent); letter-spacing: .12em }}
.text-card p {{
  margin: 0; font-family: "Songti SC", "Noto Serif CJK SC", "Source Han Serif SC", "SimSun", serif;
  font-size: .95rem; line-height: 1.75; white-space: pre-wrap; overflow-wrap: anywhere;
}}
.scores {{ display: grid; gap: 8px; margin-top: 12px }}
.row {{ display: grid; grid-template-columns: 5.5em 1fr; align-items: center; gap: 8px; min-width: 0 }}
.row .label, .pref .label {{ font-size: .82rem; color: var(--muted) }}
.seg {{ display: flex; gap: 4px; flex-wrap: wrap }}
.seg button {{
  min-width: 34px; padding: 4px 0; border: 1px solid var(--line); border-radius: 7px;
  background: transparent; color: var(--ink); font: inherit; font-size: .82rem; cursor: pointer;
}}
.seg button[aria-pressed="true"] {{ background: var(--accent); border-color: var(--accent); color: var(--bg) }}
.seg button:focus-visible, .pref button:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px }}
.pref {{ display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; align-items: center }}
.pref button {{
  padding: 5px 12px; border: 1px solid var(--line); border-radius: 999px;
  background: transparent; color: var(--ink); font: inherit; font-size: .84rem; cursor: pointer;
}}
.pref button[aria-pressed="true"] {{ background: var(--accent-soft); border-color: var(--accent); color: var(--accent) }}
footer {{ display: grid; gap: 12px; margin-top: 26px }}
.primary {{
  justify-self: start; padding: 10px 20px; border-radius: 10px; border: 1px solid var(--accent);
  background: var(--accent); color: var(--bg); font: inherit; font-weight: 600; cursor: pointer;
}}
.primary[disabled] {{ opacity: .45; cursor: not-allowed }}
textarea {{
  width: 100%; min-height: 220px; background: var(--panel); color: var(--ink);
  border: 1px solid var(--line); border-radius: 10px; padding: 12px;
  font-family: ui-monospace, "Cascadia Code", Consolas, monospace; font-size: .82rem;
}}
.hint {{ color: var(--muted); font-size: .85rem; margin: 0 }}
</style>
<header>
  <h1>叙事盲评</h1>
  <p class="lede">同一组元组（实体 + 属性列表），两种分段写法（甲/乙）。按事实一致、连贯、自然各打 1–5 分，再选更想读的一段；全部完成后生成可回传的 JSON。身份在评分结束后才揭示。</p>
  <div class="progress"><span id="count">0 / 8 完成</span><div class="bar"><i id="fill"></i></div></div>
</header>
<main id="items"></main>
<footer>
  <button class="primary" id="summary" disabled>生成汇总</button>
  <p class="hint">评分只保存在这个页面里；生成后复制 JSON 发回即可。</p>
  <textarea id="out" hidden readonly></textarea>
</footer>
<script>
const ITEMS = {payload};
const LABELS = {labels};
const DIMS = [['fact', '事实一致'], ['coherence', '连贯'], ['natural', '自然']];
const state = {{}};
for (const item of ITEMS) {{
  const s = {{}};
  for (const t of LABELS) s[t] = {{ fact: 0, coherence: 0, natural: 0 }};
  s.rank = '';
  state[item.id] = s;
}}
const root = document.getElementById('items');
function complete(id) {{
  const s = state[id];
  return LABELS.every((t) => DIMS.every(([k]) => s[t][k] > 0)) && s.rank;
}}
function refresh() {{
  const done = ITEMS.filter((i) => complete(i.id)).length;
  document.getElementById('count').textContent = done + ' / ' + ITEMS.length + ' 完成';
  document.getElementById('fill').style.width = (done / ITEMS.length) * 100 + '%';
  document.getElementById('summary').disabled = done === 0;
}}
function seg(label, dim, value, onPick) {{
  const wrap = document.createElement('div');
  wrap.className = 'seg';
  for (let v = 1; v <= 5; v += 1) {{
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = String(v);
    b.setAttribute('aria-pressed', String(v === value));
    b.setAttribute('aria-label', label + ' ' + DIMS.find(([k]) => k === dim)[1] + ' ' + v + ' 分');
    b.addEventListener('click', () => {{
      onPick(v);
      for (const sib of wrap.children) sib.setAttribute('aria-pressed', String(Number(sib.textContent) === v));
      refresh();
    }});
    wrap.appendChild(b);
  }}
  return wrap;
}}
for (const item of ITEMS) {{
  const art = document.createElement('article');
  const eyebrow = document.createElement('div');
  eyebrow.className = 'item-id';
  eyebrow.textContent = item.id;
  art.appendChild(eyebrow);
  if (item.input) {{
    const inp = document.createElement('p');
    inp.className = 'input';
    inp.textContent = '输入：' + item.input;
    art.appendChild(inp);
  }}
  const pair = document.createElement('div');
  pair.className = 'pair';
  for (const t of LABELS) {{
    const card = document.createElement('section');
    card.className = 'text-card';
    const h = document.createElement('h2');
    h.textContent = t;
    card.appendChild(h);
    const p = document.createElement('p');
    p.textContent = item.texts[t];
    card.appendChild(p);
    const scores = document.createElement('div');
    scores.className = 'scores';
    for (const [dim, dimLabel] of DIMS) {{
      const row = document.createElement('div');
      row.className = 'row';
      const lab = document.createElement('span');
      lab.className = 'label';
      lab.textContent = dimLabel;
      row.appendChild(lab);
      row.appendChild(seg(t, dim, state[item.id][t][dim], (v) => {{ state[item.id][t][dim] = v; }}));
      scores.appendChild(row);
    }}
    card.appendChild(scores);
    pair.appendChild(card);
  }}
  art.appendChild(pair);
  const pref = document.createElement('div');
  pref.className = 'pref';
  const plab = document.createElement('span');
  plab.className = 'label';
  plab.textContent = '更想读';
  pref.appendChild(plab);
  for (const opt of ['甲', '相当', '乙']) {{
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = opt;
    b.setAttribute('aria-pressed', String(state[item.id].rank === opt));
    b.addEventListener('click', () => {{
      state[item.id].rank = opt;
      for (const sib of pref.querySelectorAll('button')) sib.setAttribute('aria-pressed', String(sib.textContent === opt));
      refresh();
    }});
    pref.appendChild(b);
  }}
  art.appendChild(pref);
  root.appendChild(art);
}}
document.getElementById('summary').addEventListener('click', () => {{
  const rows = ITEMS.filter((i) => complete(i.id)).map((i) => Object.assign({{ id: i.id }}, state[i.id]));
  const out = document.getElementById('out');
  out.value = JSON.stringify(rows, null, 1);
  out.hidden = false;
  out.focus();
  out.select();
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(out.value).catch(() => undefined);
}});
refresh();
</script>'''

(HERE / 'tuple-scoring.html').write_text(html, encoding='utf8')
print('bytes', len(html.encode('utf8')))
