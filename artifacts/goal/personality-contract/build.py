# -*- coding: utf-8 -*-
"""T29: personality-update contract rows. Real rows from T16 labelled by the
guard rules (non-empty, <=12 chars, no prompt echo, no knowledge statement, no
character name); mutations add single-rule violations. check.py re-derives every
label."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CORPUS = ROOT / 'artifacts/goal/personality-corpus/personality-corpus.jsonl'
NAMES = ['路明非', '诺诺', '芬格尔', '秦越', '阿豹', '林亦舟', '楚子航', '凯撒', '顾岚',
         '唐骁', '夏弥', '绘梨衣', '曼施坦因', '苏茜', '沈澄', '周映', '富山雅史']
PROMPT_LIKE = re.compile(r'字以内|一句性格|输出|不要|请')
KNOWLEDGE = re.compile(r'^(知道|不知道|记得|看见|看到|听见)')


def violation_of(text):
    text = (text or '').strip()
    if not text:
        return 'empty'
    if len(text) > 12:
        return 'too_long'
    if PROMPT_LIKE.search(text):
        return 'prompt_echo'
    if KNOWLEDGE.search(text):
        return 'knowledge_like'
    if any(name in text for name in NAMES):
        return 'name_in_text'
    return None


def main():
    rows = [json.loads(line) for line in open(CORPUS, encoding='utf8') if line.strip()]
    out = []
    for row in rows:
        base = {'source': row['source'], 'turnId': row['turnId'], 'pointId': row['pointId'],
                'characterId': row['characterId'], 'text': row['text']}
        found = violation_of(row['text'])
        rid = '%s-%s' % (row['pointId'], row['characterId'])
        out.append({**base, 'id': rid, 'kind': 'real', 'label': 'invalid' if found else 'valid', 'violation': found})
        if found:
            continue
        out.append({**base, 'text': '', 'id': rid + '-empty', 'kind': 'mutation', 'label': 'invalid', 'violation': 'empty'})
        out.append({**base, 'text': row['text'] + '而且经常反复确认每一步',
                    'id': rid + '-too_long', 'kind': 'mutation', 'label': 'invalid', 'violation': 'too_long'})
        out.append({**base, 'text': '一句性格倾向，12字以内', 'id': rid + '-prompt_echo',
                    'label': 'invalid', 'violation': 'prompt_echo'})
        out.append({**base, 'text': '知道西回廊有蓝方伤员', 'id': rid + '-knowledge_like',
                    'label': 'invalid', 'violation': 'knowledge_like'})
        out.append({**base, 'text': '路明非谨慎', 'id': rid + '-name_in_text',
                    'label': 'invalid', 'violation': 'name_in_text'})
    for row in out:
        row.setdefault('kind', 'mutation')
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out),
                                     encoding='utf8')
    summary = {'rows': len(out), 'valid': sum(1 for r in out if r['label'] == 'valid'),
               'realInvalid': sum(1 for r in out if r['label'] == 'invalid' and r['kind'] == 'real'),
               'mutations': sum(1 for r in out if r['kind'] == 'mutation'),
               'violations': {v: sum(1 for r in out if r['violation'] == v)
                              for v in ('empty', 'too_long', 'prompt_echo', 'knowledge_like', 'name_in_text')}}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
