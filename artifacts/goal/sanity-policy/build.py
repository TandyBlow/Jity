# -*- coding: utf-8 -*-
"""T31: sanity value-policy seed from the user's proposed event table.
Each row is a program-constructed event with the allowed delta range and one
sampled delta inside it. Design-based labels, not validated parameters; the
validator re-checks category -> range and the sampled value."""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
RNG = random.Random(20261129)
RANGES = {
    'normal_failure': (0, 0),
    'expected_danger': (-2, 0),
    'sudden_severe_threat': (-8, -3),
    'witness_major_death': (-25, -10),
    'long_safe': (1, 3),
    'relieve_major_stress': (3, 10),
}
EVENTS = {
    'normal_failure': ['斥候没能撬开仓库的侧门', '医生没有找到干净的绷带', '值守的人没能点着湿柴',
                       '搬运的人失手打翻了水桶', '学徒把工具落在了雨里', '守卫没有认出暗号',
                       '厨子把汤煮糊了', '信使没赶上换班的船'],
    'expected_danger': ['队伍按计划穿过塌方的矿道', '在已知的巡逻路线上与守卫擦肩',
                        '沿着结冰的河面走到对岸', '在雷雨里抢修屋顶的天线',
                        '穿过废弃的疫区街道', '在涨潮前撤下最后一批货',
                        '进入常年失修的旧井道', '在夜里绕过封锁的关卡'],
    'sudden_severe_threat': ['脚下的木板突然断裂，人半悬在河面上', '黑暗中有人从背后掐住喉咙',
                             '货架整排倒下，砸在脚边', '屋顶塌下一角，尘土封住出口',
                             '马车在窄桥上突然侧翻', '水面浮出一截不该出现的手臂',
                             '灯突然全灭，走廊里传来拖拽声', '枪声在耳边炸开，玻璃碎了一地'],
    'witness_major_death': ['同伴在眼前被落石压住，没能救出', '信任的向导被流弹击中，当场死亡',
                            '被困的人没能等到救援', '熟悉的老兵在撤退时留下断后，没有回来',
                            '伤员在担架上停止了呼吸', '邻队的领队被洪水卷走',
                            '孩子没能从火场里带出来', '同行的医生在爆炸中丧生'],
    'long_safe': ['在加固后的值班室守了一整夜，没有警报', '连续两天在安全营地休整',
                  '在灯塔里等过一场风暴，门窗完好', '按计划在补给站睡满八小时',
                  '在确认安全的仓库里整理物资', '沿着平稳的航线走了三天',
                  '在无人的山屋里烤干衣服', '在封闭的院内照常训练一周'],
    'relieve_major_stress': ['被困的人全部获救，家属确认平安', '长期追查的威胁被解除',
                             '失联的队友自己走回了营地', '伤员度过了危险期',
                             '争议的证词被推翻，嫌疑洗清', '堵塞的河道重新开通',
                             '被扣押的同伴获释', '多年的误会当面说开'],
}


def main():
    rows, counter = [], 0
    for category, events in EVENTS.items():
        lo, hi = RANGES[category]
        for text in events:
            counter += 1
            current = RNG.randint(20, 80)
            delta = RNG.randint(lo, hi)
            new = max(0, min(100, current + delta))
            rows.append({'id': 'sanity-policy-%03d' % counter, 'category': category,
                         'event': text, 'currentSanity': current, 'deltaMin': lo, 'deltaMax': hi,
                         'delta': delta, 'newSanity': new,
                         'label': 'design-range (user-proposed, not validated)'})
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    summary = {'rows': len(rows), 'categories': {c: sum(1 for r in rows if r['category'] == c)
                                                 for c in RANGES},
               'deltaRange': [min(r['delta'] for r in rows), max(r['delta'] for r in rows)]}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
