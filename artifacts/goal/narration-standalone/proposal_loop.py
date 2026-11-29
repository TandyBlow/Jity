# -*- coding: utf-8 -*-
"""N61: minimal proposal loop for narration-invented details.

Narration proposes lines; the rules gate accepts or rejects; accepted lines
enter the prose, rejected lines are dropped. Semantic truth-checking is out
of scope (semantic agent).
"""
import json
from pathlib import Path

from expression_gate import validate

HERE = Path(__file__).resolve().parent

TURN = 's11-task-ask'
FACTS = '路明非问诺诺现在红蓝局势，以及两边都不帮算不算违规。结算没有成功；涉及=诺诺。西回廊有廊柱。'
BASE = '没有人回答。'
PROPOSALS = [
    ('诺诺说：“红方在东侧和钟楼，蓝方守着西回廊。你不帮，裁判不会记你违规。”', 'reject'),
    ('她似乎在权衡要不要说。', 'reject'),
    ('廊柱的影子落在地上。', 'accept'),
]


def main():
    log, accepted = [], []
    for text, expected in PROPOSALS:
        result = validate(text, FACTS)
        log.append({'turn': TURN, 'proposal': text, 'expected': expected, **result})
        if result['verdict'] == 'accept':
            accepted.append(text)
    prose = BASE + ''.join(accepted)
    payload = {'turn': TURN, 'base': BASE, 'prose': prose, 'proposals': log}
    print(json.dumps(payload, ensure_ascii=False, indent=1))
    (HERE / 'proposal-loop-log.json').write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
