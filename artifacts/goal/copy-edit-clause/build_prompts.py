# -*- coding: utf-8 -*-
"""T99: build copy-then-edit prompts for the five flagged clauses (T84)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent

checks = {json.loads(l)['id']: json.loads(l) for l in
          open(ROOT / 'artifacts/goal/assist-verify-regen/assist-checks.jsonl', encoding='utf8')
          if l.strip()}
outs = []
for s in (1, 2):
    outs += [json.loads(l) for l in
             open(ROOT / f'artifacts/goal/assist-verify-regen/assist-out-{s}.jsonl', encoding='utf8')
             if l.strip()]
flags = [o for o in outs if o['verdict'] != 'OK']
prompts = []
for o in flags:
    c = checks[o['id']]
    prompt = ('先原样抄写记录中的结果，再只按下面的问题做最小修改，只输出改后的句子，不要解释。\n'
              '记录：' + json.dumps(c['record'], ensure_ascii=False) + '\n'
              '上一版：' + c['rewrite'] + '\n问题：' + o['problem'] + '\n')
    prompts.append({'id': o['id'], 'prompt': prompt})
(HERE / 'prompts.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in prompts),
                                    encoding='utf8')
print(len(prompts), [p['id'] for p in prompts])
