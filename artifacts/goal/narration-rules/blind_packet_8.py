# -*- coding: utf-8 -*-
"""Build the eight-scenario blind packet from the rules (dedupe build) and 17B runs."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
rules = json.load(open(HERE / 'n27-scenarios8-dedupe.json', encoding='utf8'))
gen = json.load(open(HERE / 'n27-scenarios8-17b.json', encoding='utf8'))
gen_by_id = {t['id']: t for t in gen['turns']}
labels = ['甲', '乙']
packet, key, template = [], {}, {}
for a in rules['turns']:
    pid = a['id']
    b = gen_by_id[pid]
    items = [('rules', a.get('text') or ''), ('17b', b.get('text') or '')]
    seed = int(hashlib.sha256(pid.encode()).hexdigest()[:8], 16)
    order = sorted(range(2), key=lambda k: (seed >> (k * 5)) & 7)
    shown = [items[k] for k in order]
    key[pid] = {labels[j]: name for j, (name, _) in enumerate(shown)}
    packet.append({'id': pid, 'input': a.get('input'), 'texts': {labels[j]: text for j, (_, text) in enumerate(shown)}})
    template[pid] = {labels[j]: {'fact': 0, 'coherence': 0, 'natural': 0, 'rank': 0} for j in range(2)}
out = HERE / 'blind-8'
out.mkdir(exist_ok=True)
(out / 'packet.json').write_text(json.dumps(packet, ensure_ascii=False, indent=1), encoding='utf8')
(out / 'key.json').write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding='utf8')
(out / 'scores-template.json').write_text(json.dumps(template, ensure_ascii=False, indent=1), encoding='utf8')
lines = ['# 盲评包：同一组八场景，两段正文（甲/乙），身份已隐藏', '',
         '每回合给出规则臂（去重后构建）与 1.7B 臂的同一输入正文。打分 1–5：fact、coherence、natural，以及同一回合内排序。',
         '填 `scores-template.json`（复制为 `scores.json`），全部打完再看 `key.json`。', '']
for entry in packet:
    lines.append(f"## {entry['id']}")
    if entry.get('input'):
        lines.append(f"输入：{entry['input']}")
    lines.append('')
    for label in labels:
        if label in entry['texts']:
            lines.append(f"**{label}**：{entry['texts'][label]}")
            lines.append('')
(out / 'packet.md').write_text('\n'.join(lines), encoding='utf8')
print('packet', len(packet))
