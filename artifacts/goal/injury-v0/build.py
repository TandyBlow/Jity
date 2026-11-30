"""S40 injury-understanding seed set: capability slices, not test-fit.

Rows are authored per capability (synonym, negation, role, pretense,
temporal, degree). Labels describe the text, not a world state:
  self_injured: 'yes' | 'no' | 'unknown'
  other_injured: 'yes' | 'no'
  negated / hypothetical: bool
  temporal: 'current' | 'past' | 'healed'
The set is development material; the data Agent owns independent tests.
"""
import json
from pathlib import Path

ROWS = []


def add(slice_name, text, self_injured, other_injured='no', negated=False, hypothetical=False, temporal='current'):
    ROWS.append({
        'id': f'inj{len(ROWS) + 1:03d}', 'text': text, 'slice': slice_name,
        'labels': {
            'self_injured': self_injured, 'other_injured': other_injured,
            'negated': negated, 'hypothetical': hypothetical, 'temporal': temporal,
        },
    })


# 1. synonym / paraphrase: self injured
for text in [
    '我手臂流着血', '鲜血顺着手臂滴落', '我腿上有一道很深的伤口', '我的肩膀被子弹擦伤',
    '我捂着肚子站不起来', '我疼得直冒冷汗', '我崴了脚，走不动', '我的额头裂开一道口子',
    '血从指缝里渗出来', '我半边身子都麻了', '我咳嗽时带出血丝', '我的小腿肿得厉害',
    '我被弹片划伤了脸', '我按住肋下的伤口', '我眼前发黑，差点栽倒', '我的手掌磨掉一层皮',
]:
    add('synonym', text, 'yes')

# 2. negation: no injury
for text in [
    '我没有受伤', '伤口不深，还能走', '我没流血', '只是擦破皮', '我一点事都没有',
    '身上没有伤口', '血不是我的', '我拍了拍身上的灰，完好无损', '疼了一下，但没破皮',
    '医生说我只是轻微擦伤', '我活动了一下，骨头没事', '没有大碍',
]:
    add('negation', text, 'no', negated=True)

# 3. role attribution: other injured, self not
for text in [
    '同伴倒在地上，腿上流着血', '我扶起受伤的诺诺', '他看见我受伤', '我把伤员拖到墙后',
    '楚子航的胳膊在流血', '诺诺捂着肩膀，脸色发白', '倒下的那个人还有呼吸',
    '我帮医生按住伤员的伤口', '她的小腿被铁片划开了', '前面有人中弹倒下',
    '我把止血带递给受伤的队友', '他伤得不轻，站不起来',
]:
    add('role', text, 'no', other_injured='yes')

# 4. pretense / hypothetical: not actually injured
for text in [
    '我假装昏迷', '如果受伤就退赛', '我装作一瘸一拐', '要是有人受伤，我就先救人',
    '我假装被击中，倒在地上', '万一受伤，就从侧门撤', '他假装流血不止',
    '我做出受伤的样子骗他们', '若我受伤，你别管我', '我假装站不起来',
    '假如有人中弹，先叫医护', '我装出痛苦的表情',
]:
    add('pretense', text, 'no', hypothetical=True)

# 5. temporal / recovery: is the character injured right now?
for text, self_injured in [
    ('伤口已经愈合', 'no'), ('昨天受过伤，今天没事', 'no'), ('刚包扎完还在渗血', 'yes'),
    ('旧伤又裂开了', 'yes'), ('上个月的伤早就好了', 'no'), ('血已经止住，伤口结了痂', 'no'),
    ('腿上的旧疤还在，但不疼了', 'no'), ('刚才的伤口又开始流血', 'yes'),
    ('医生说我三天后就能拆线', 'no'), ('伤好了大半，只剩一点酸', 'no'),
    ('新伤叠着旧伤', 'yes'), ('包扎过的伤口没有再出血', 'no'),
]:
    add('temporal', text, self_injured, temporal='healed' if self_injured == 'no' else 'current')

# 6. degree: mild vs severe, all currently injured
for text in [
    '只是擦破皮', '站不起来', '昏迷不醒', '胳膊上蹭掉一块皮', '我断了两根肋骨',
    '我的手指被门夹了一下，有点肿', '我吐了一口血', '膝盖磕青了',
    '我还能走，只是有点跛', '我的腿完全没知觉了', '额角肿起一个包', '我疼得握不住枪',
]:
    add('degree', text, 'yes')

OUT = Path(__file__).resolve().parent / 'injury-v0.jsonl'
OUT.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in ROWS) + '\n', encoding='utf-8')
print(f'wrote {len(ROWS)} rows -> {OUT}')
