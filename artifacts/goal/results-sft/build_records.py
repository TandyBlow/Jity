# -*- coding: utf-8 -*-
"""Derive dragon results-SFT records from the captured rsft-01 prompt.

Replaces lu's action line with each unknown-objects row and swaps lu's
judgment/fact with the authored blocked target. uo-09 (partial) is excluded:
its expectation needs the medical-case scene, which this capture lacks.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE.parent / 'unknown-objects' / 'rows.jsonl'
TEMPLATE_ID = 'rsft-01-unknown-kit'
ACTION_PREFIX = '路明非（id=lu）行动：'
TEMPLATE_ACTION = '我把领用台上的急救包塞进胸袋。'

TARGETS = {
    'uo-01': ('领用台上没有急救包', '领用台上没有急救包这件东西，路明非没能把它塞进胸袋。'),
    'uo-02': ('手里没有短枪', '路明非手里没有短枪，也找不到枪套，插不回去。'),
    'uo-03': ('急救箱不在这里', '服务巷里没有急救箱，芬格尔也不在场，路明非没有可递的东西。'),
    'uo-04': ('身上没有绳索', '路明非身上没有绳索，墙边也没有挂钩，挂不回去。'),
    'uo-05': ('没有口香糖，凯撒不在', '路明非手里没有口香糖，凯撒也不在服务巷。'),
    'uo-06': ('阿豹不在巷子里', '阿豹不在服务巷，路明非找不到人，备用护目镜没能递出去。'),
    'uo-07': ('没有对讲机', '路明非身上没有对讲机，呼叫不了裁判。'),
    'uo-08': ('器材箱与急救包都不在', '服务巷里没有器材箱，也没有急救包，路明非什么也没取出来。'),
    'uo-10': ('没有备用短枪', '路明非身上没有备用短枪，别不到腰后。'),
    'uo-15': ('识别带在诺诺身上，凯撒不在', '诺诺的红色识别带还系在她左臂上，路明非手里没有它，凯撒也不在服务巷。'),
    'uo-16': ('手里没有短枪和弹匣', '路明非手里没有短枪，也没有弹匣，装不进去。'),
}


def main():
    records = [json.loads(line) for line in (HERE / 'records.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    template = [r for r in records if r['id'] == TEMPLATE_ID][0]
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    rows = [r for r in rows if r['world'] == 'dragon' and r['id'] in TARGETS]
    assert len(rows) == len(TARGETS), len(rows)
    out = []
    for row in rows:
        line = ACTION_PREFIX + TEMPLATE_ACTION
        assert template['prompt'].count(line) == 1, row['id']
        prompt = template['prompt'].replace(line, ACTION_PREFIX + row['action'])
        target = json.loads(json.dumps(template['target']))
        reason, fact_text = TARGETS[row['id']]
        for judgment in target['judgments']:
            if judgment['memberId'] == 'lu':
                judgment['label'] = 'not_achieved'
                judgment['reason'] = reason
        for fact in target['facts']:
            if fact['actorId'] == 'lu':
                fact['text'] = fact_text
                fact['outcome'] = 'blocked'
        assert any(f['actorId'] == 'lu' and f['outcome'] == 'blocked' for f in target['facts'])
        out.append({
            'id': f"rsft-dr-{row['id']}",
            'source': 'smoke-record-results-20261130 rec-01 prompt; lu action line substituted',
            'prompt': prompt,
            'target': target,
            'note': row['note'],
        })
    path = HERE / 'records-dragon.jsonl'
    path.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n', encoding='utf-8')
    print('WROTE', path, len(out))


if __name__ == '__main__':
    main()
