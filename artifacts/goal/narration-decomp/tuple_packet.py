# -*- coding: utf-8 -*-
"""Build the tuple-route blind packet: verbatim vs paired-clause construction."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'narration-rules' / 'tuple-blind'
rows = [json.loads(l) for l in open(HERE / 'frames-tuple-eval.jsonl', encoding='utf8') if l.strip()]
picked = [r for r in rows if len(r['attrs']) >= 2][:12]
labels = ['甲', '乙']
packet, key, template = [], {}, {}
for i, r in enumerate(picked):
    pid = f'T{i+1:02d}'
    items = [('verbatim', r['routes']['verbatim'] + '。'), ('pair', r['routes']['pair'])]
    seed = int(hashlib.sha256((r['turn'] + r['entity']).encode()).hexdigest()[:8], 16)
    order = sorted(range(2), key=lambda k: (seed >> (k * 5)) & 7)
    shown = [items[k] for k in order]
    key[pid] = {labels[j]: name for j, (name, _) in enumerate(shown)}
    packet.append({'id': pid, 'turn': r['turn'], 'entity': r['entity'], 'attrs': r['attrs'],
                   'texts': {labels[j]: text for j, (_, text) in enumerate(shown)}})
    template[pid] = {labels[j]: {'fact': 0, 'coherence': 0, 'natural': 0, 'rank': 0} for j in range(2)}
OUT.mkdir(exist_ok=True)
(OUT / 'packet.json').write_text(json.dumps(packet, ensure_ascii=False, indent=1), encoding='utf8')
(OUT / 'key.json').write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding='utf8')
(OUT / 'scores-template.json').write_text(json.dumps(template, ensure_ascii=False, indent=1), encoding='utf8')
lines = ['# 元组盲评：同一组属性，两种分段（甲/乙），身份已隐藏', '',
         '每条给出同一实体的全部属性，两种写法只在“一句写完”与“两属性一句”的分段上不同。',
         '打分 1–5：fact、coherence、natural，以及组内排序。填 `scores-template.json` 后看 `key.json`。', '']
for entry in packet:
    lines.append(f"## {entry['id']}（{entry['entity']}）")
    lines.append('属性：' + '，'.join(entry['attrs']))
    lines.append('')
    for label in labels:
        lines.append(f"**{label}**：{entry['texts'][label]}")
        lines.append('')
(OUT / 'packet.md').write_text('\n'.join(lines), encoding='utf8')
print('tuple packet', len(packet))
