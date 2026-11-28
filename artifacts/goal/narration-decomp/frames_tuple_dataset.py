# -*- coding: utf-8 -*-
"""Materialize the tuple-shaped evaluation set: entity + attributes from the
eight-scenario settlement facts, with the four construction routes' outputs."""
import json
import random
import re
import sys
from collections import defaultdict

sys.path.insert(0, '.')
sys.path.insert(0, '../narration-standalone')
import frames_selector as S
from render_frames_v2 import render

HERE = S.HERE
EXIST = re.compile(r'^(?:屋里有|房间里有)([^，。]+)，(.+)$')


def main():
    d = json.load(open(HERE.parent / 'narration-rules' / 'n27-scenarios8-fixed.json', encoding='utf8'))
    rows = S.load_rows()
    groups = defaultdict(list)
    for r in rows:
        groups[r['text']].append(r)
    keys = sorted(groups)
    rng = random.Random(0)
    rng.shuffle(keys)
    n_test = max(1, int(len(keys) * 0.2))
    train = [r for k in keys if k not in set(keys[:n_test]) for r in groups[k]]
    table = S.build_table(train)
    out = []
    for turn in d['turns']:
        prod = turn.get('product') or {}
        for p in prod.get('pointPrompts') or []:
            text = p.get('prompt') or ''
            if '事实：\n' not in text:
                continue
            part = text.split('事实：\n')[-1].split('\n正文：')[0]
            for s in re.split(r'[。；]', part):
                s = s.strip()
                m = EXIST.match(s)
                if not m:
                    continue
                entity = m.group(1)
                attrs = [a for a in m.group(2).split('，') if a]
                verbatim = entity + '，' + '，'.join(attrs)
                try:
                    pattern, slots = S.select({'facts': [verbatim]}, table)
                    auto = render({'pattern': pattern, 'slots': slots})
                except Exception:
                    pattern, auto = '', ''
                single = ''.join(entity + a + '。' for a in attrs)
                pair = ''.join(entity + '，'.join(attrs[i:i + 2]) + '。' for i in range(0, len(attrs), 2))
                out.append({'turn': turn['id'], 'entity': entity, 'attrs': attrs,
                            'routes': {'verbatim': verbatim, 'autoFrame': auto,
                                       'single': single, 'pair': pair},
                            'autoPattern': pattern})
    path = HERE / 'frames-tuple-eval.jsonl'
    path.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in out), encoding='utf8')
    print(json.dumps({'rows': len(out), 'file': str(path.name)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
