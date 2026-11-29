# -*- coding: utf-8 -*-
"""Build the style-conditioned expression SFT set (113 rows)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'expression' / 'rows.jsonl'
OUT = HERE.parent / 'expression' / 'expression-sft.jsonl'
STYLE = {'restrained': '克制', 'sensory': '感官', 'dialogue': '对白', 'urgent': '紧迫'}

TEMPLATE = """用{style}的笔法写一段中文小说正文。
动作：{action}
结果：{result}
事实：{facts}
对白：{dialogue}
心理：{psych}
只写正文，不要标题。
正文：
"""


def main():
    rows = [json.loads(line) for line in open(SRC, encoding='utf8') if line.strip()]
    out = []
    for row in rows:
        rep = row['representation']
        dialogue = '；'.join(f"{d['speaker']}：{d['text']}" for d in rep['dialogue']) or '无'
        psych = '；'.join(p['text'] for p in rep['psych'] if p.get('authorized')) or '无'
        prompt = TEMPLATE.format(style=STYLE.get(row['style'], row['style']),
                                 action=rep['action'], result=rep['result'],
                                 facts='；'.join(rep['facts']), dialogue=dialogue, psych=psych)
        out.append({'id': row['id'], 'prompt': prompt, 'target': row['target'],
                    'split': row['split'], 'style': row['style'], 'kind': row['kind']})
    OUT.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n', encoding='utf8')
    print(json.dumps({'rows': len(out), 'train': sum(1 for r in out if r['split'] == 'train'),
                      'test': sum(1 for r in out if r['split'] == 'test')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
