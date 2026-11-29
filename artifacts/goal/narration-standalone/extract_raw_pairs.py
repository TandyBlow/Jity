# -*- coding: utf-8 -*-
"""Extract unique (playerInput, resultsText) pairs from run artifacts for data scaling.

POV filter: keep the protagonist's and nearby characters' lines plus 去向/环境/信息
world-fact lines; drop other characters' lines and 涉及 metadata.
"""
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / 'narration-data' / 'raw-pairs.jsonl'


def pov_filter(results, nearby):
    near = {n.strip() for n in (nearby or '').split('、') if n.strip()}
    keep = near | {'路明非'}
    out = []
    for seg in (s.strip() for s in results.split('；')):
        if not seg:
            continue
        if seg.startswith('涉及='):
            continue
        if '：' in seg:
            actor = seg.split('：', 1)[0]
            if actor not in keep:
                continue
        out.append(seg)
    return '；'.join(out)


def main():
    files = []
    for pat in ('acceptance/*.json', 'narration-rules/*.json'):
        files += glob.glob(str(HERE.parent / pat))
    seen = {}
    for f in files:
        try:
            data = json.load(open(f, encoding='utf8'))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        for t in data.get('turns') or []:
            before = t.get('before') or {}
            inputs = (t.get('snapshotAfterTurn') or {}).get('narrationInputs') or {}
            for point_id, value in inputs.items():
                action = value.get('playerInput') or ''
                results = value.get('resultsText') or ''
                if not action or not results:
                    continue
                filtered = pov_filter(results, before.get('nearby'))
                if not filtered:
                    continue
                key = (action, filtered)
                if key in seen:
                    seen[key]['files'].append(Path(f).name)
                    continue
                seen[key] = {
                    'id': f'raw-{len(seen) + 1:03d}',
                    'action': action,
                    'results': filtered,
                    'results_raw': results,
                    'place': before.get('place'),
                    'nearby': before.get('nearby'),
                    'header': before.get('header'),
                    'turn': t.get('id'),
                    'point': point_id,
                    'files': [Path(f).name],
                }
    rows = list(seen.values())
    OUT.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf8')
    lengths = sorted(len(r['results']) for r in rows)
    print(json.dumps({'pairs': len(rows), 'results_len_min': lengths[0],
                      'median': lengths[len(lengths) // 2], 'max': lengths[-1]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
