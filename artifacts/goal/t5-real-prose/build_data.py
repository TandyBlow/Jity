# -*- coding: utf-8 -*-
"""T107: build runtime SFT from real committed prose (accepted-runtime.jsonl),
split by session; test prompts reused from T105 so metrics are comparable."""
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ACC = ROOT / 'artifacts/goal/narration-data/accepted-runtime.jsonl'
SFT = ROOT / 'artifacts/goal/t5-runtime/sft-runtime.jsonl'


def load(p):
    return [json.loads(l) for l in open(p, encoding='utf8') if l.strip()]


def main():
    acc = load(ACC)
    sft = load(SFT)
    by_turn = defaultdict(list)
    for a in acc:
        by_turn[a['turn']].append(a['prose'])
    train_sessions = ('n1', 'n2', 'n4')
    train = [{'id': a['id'], 'prompt': a['facts'], 'target': a['prose'], 'split': 'train',
              'session': a['turn'].split('-')[0], 'style': a['style']}
             for a in acc if a['turn'].split('-')[0] in train_sessions]
    test = [{'id': r['id'], 'prompt': r['prompt'], 'target': r['target'],
             'session': r['session'], 'real': by_turn.get(r['id'][3:], [])}
            for r in sft if r['split'] == 'test']
    (HERE / 'sft-real.jsonl').write_text(
        ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in train), encoding='utf8')
    (HERE / 'test-real.jsonl').write_text(
        ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in test), encoding='utf8')
    print('train', len(train), 'turns', len({x['id'].rsplit('-', 1)[0] for x in train}),
          'test', len(test), 'with real refs', sum(1 for x in test if x['real']))


if __name__ == '__main__':
    main()
