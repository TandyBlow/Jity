# -*- coding: utf-8 -*-
"""T37: rebuild the four tagger datasets from the drill pairs and the harbor
teacher rows (session labels: harbor-train / harbor-eval)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / '.local/tagger-t37'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    drill = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-data/scale-pairs.jsonl',
                                        encoding='utf8') if l.strip()]
    points = {r['id']: r for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/narration-teacher/synth-points.jsonl', encoding='utf8') if l.strip())}
    sft = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/sft-teacher.jsonl',
                                       encoding='utf8') if l.strip()]
    harbor = []
    for r in sft:
        p = points[r['id']]
        src = (p['playerLine'] + '。这一回合的结算结果：' + '；'.join(p['resultLines']) + p['factsText'])
        harbor.append({'point': r['id'],
                       'session': 'harbor-train' if r['split'] == 'train' else 'harbor-eval',
                       'src': src, 'tgt': r['target'], 'source': 'harbor-teacher'})

    def write(name, rows):
        with open(OUT / name, 'w', encoding='utf8') as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
    write('drill.jsonl', drill)
    write('combinedE.jsonl', drill + [h for h in harbor if h['session'] == 'harbor-train'])
    write('baseH.jsonl', drill + [h for h in harbor if h['session'] == 'harbor-eval'])
    write('combinedH.jsonl', drill + harbor)
    print(json.dumps({'drill': len(drill), 'harbor': len(harbor)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
