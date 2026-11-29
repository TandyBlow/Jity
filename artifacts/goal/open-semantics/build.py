# -*- coding: utf-8 -*-
"""T38: open-semantics parse rows. Sentences are rendered from a structured
parse (acts, negation, condition, reference), so the parse is verifiable by
surface markers and act words."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTORS = ['沈砚', '林鸥', '老鲁', '阿澈', '周砚', '卡斯']
OBJECTS = ['药箱', '沙袋', '救生圈', '绳子', '信号灯', '扳手']
PLACES = ['门口', '栈桥', '泵房', '仓库', '闸门', '值班室']


def main():
    rows, n = [], 0
    for i in range(12):
        a = ACTORS[i % len(ACTORS)]
        o, o2 = OBJECTS[i % len(OBJECTS)], OBJECTS[(i + 2) % len(OBJECTS)]
        p, p2 = PLACES[i % len(PLACES)], PLACES[(i + 3) % len(PLACES)]
        n += 1
        rows.append({'id': 'open-%03d-simple' % n, 'type': 'simple',
                     'surface': f'{a}把{o}推到{p}。',
                     'parse': {'acts': [{'verb': '推', 'object': o, 'place': p}]}})
        n += 1
        rows.append({'id': 'open-%03d-negation' % n, 'type': 'negation',
                     'surface': f'{a}不碰{o}，只把{o2}放到{p}。',
                     'parse': {'acts': [{'verb': '放', 'object': o2, 'place': p}],
                               'negation': {'verb': '碰', 'object': o}}})
        n += 1
        rows.append({'id': 'open-%03d-compound' % n, 'type': 'compound',
                     'surface': f'{a}先把{o}拖到{p}，再去{p2}拿{o2}。',
                     'parse': {'acts': [{'verb': '拖', 'object': o, 'place': p},
                                        {'verb': '拿', 'object': o2, 'place': p2}]}})
        n += 1
        rows.append({'id': 'open-%03d-conditional' % n, 'type': 'conditional',
                     'surface': f'如果{p}的门锁着，{a}就砸开{o}。',
                     'parse': {'condition': {'place': p, 'state': '锁着'},
                               'acts': [{'verb': '砸开', 'object': o}]}})
        n += 1
        rows.append({'id': 'open-%03d-reference' % n, 'type': 'reference',
                     'surface': f'{a}看见{o}，把它推到{p}。',
                     'parse': {'acts': [{'verb': '推', 'object': o, 'place': p}],
                               'reference': {'pronoun': '它', 'antecedent': o}}})
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    summary = {'rows': len(rows), 'types': {t: sum(1 for r in rows if r['type'] == t)
                                            for t in ('simple', 'negation', 'compound', 'conditional', 'reference')}}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
