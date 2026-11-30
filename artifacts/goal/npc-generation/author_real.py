# -*- coding: utf-8 -*-
"""Author ordered proposals for captured runtime inputs (batch 1: first 6 rows).

Writes runtime-proposals.jsonl ({id, input, proposals}) and validates each
proposal with build_seed.proposal_issues against the world.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
from build_seed import build_rows, proposal_issues, world_goals, world_names  # noqa: E402

BATCH = {
 'npc-real-001': [
  ('凯撒按下短讯机，试着呼叫红方频道确认桥况', '呼叫', 'communicate', {'objectId': 'radio_caesar'}, 'coordinate', '先确认跨溪小桥还能不能走'),
  ('凯撒沿路走向跨溪小桥，先查桥面能不能过人', '走向', 'move', {'locationId': 'bridge'}, 'approach', '桥况决定全队路线'),
  ('凯撒把红方旗折好塞进怀里，检查旗面有没有损', '整理', 'use', {'objectId': 'red_flag'}, 'support', '登台前旗子不能出岔子'),
 ],
 'npc-real-002': [
  ('楚子航走到钟楼地下检修门，蹲下检查门闩', '检查', 'observe', {'locationId': 'hatch'}, 'confirm', '地下路线不能留漏洞'),
  ('楚子航举起蓝色短讯机确认频道畅通', '测试', 'use', {'objectId': 'blue_radio'}, 'confirm', '守旗台要先能联络'),
  ('楚子航退到楼梯口，把演习枪横在膝上守着旗台方向', '守', 'guard', {'objectId': 'rifle_chu', 'locationId': 'landing'}, 'hold', '守住楼梯口就守住旗台'),
 ],
 'npc-real-003': [
  ('顾岚把空床铺好，冷敷包放进冷藏格', '准备', 'assist', {'objectId': 'cold_pack'}, 'support', '有人扭伤就要立刻处置'),
  ('顾岚翻开分诊夹，核对已退出者名单', '核对', 'observe', {'objectId': 'triage_clipboard'}, 'confirm', '退出者不能带枪回来'),
 ],
 'npc-real-004': [
  ('芬格尔把相机电池换上，对着领用台试拍一张', '试拍', 'observe', {'objectId': 'camera_battery'}, 'support', '电池是拍照的前提'),
  ('芬格尔问秦越今天器材笼的登记还剩几笔', '打听', 'communicate', {'targetId': 'qin'}, 'coordinate', '登记信息可以换拍摄机会'),
  ('芬格尔观察路明非胸前的护目镜，记下当素材', '观察', 'observe', {'targetId': 'lu'}, 'confirm', '有辨识度的人先记下来'),
 ],
 'npc-real-005': [
  ('林亦舟举起短讯机，试着呼叫能听见的频道', '呼叫', 'communicate', {'objectId': 'lin_radio'}, 'coordinate', '要先让人知道自己是真扭伤'),
  ('林亦舟把演习枪推到墙根，腾出过道', '挪开', 'use', {'objectId': 'lin_gun'}, 'support', '枪不能挡在搬运路线上'),
 ],
 'npc-real-006': [
  ('曼施坦因拿起话筒，核实西回廊是否有人受伤', '呼问', 'communicate', {'objectId': 'broadcast'}, 'confirm', '伤情要先核实再广播'),
  ('曼施坦因在事件记录单上写下时间与目击者', '记录', 'other', {'objectId': 'incident_form'}, 'confirm', '违规与战术失败要分开记'),
 ],
}


def main():
    world, _ = build_rows()
    goals = world_goals(world)
    names = world_names(world)
    inputs = {row['id']: row for row in
              (json.loads(line) for line in (HERE / 'runtime-inputs.jsonl').read_text(encoding='utf-8').splitlines() if line.strip())}
    rows = []
    problems = []
    for row_id, items in BATCH.items():
        raw = inputs[row_id]
        row = {'id': row_id, 'input': raw, 'proposals': []}
        for text, verb, category, ids, stage, rationale in items:
            proposal = {'text': text, 'verb': verb, 'category': category, **ids, 'planStage': stage, 'rationale': rationale}
            row['proposals'].append(proposal)
            problems.extend((row_id, issue) for issue in proposal_issues(world, row, proposal, goals, names))
        rows.append(row)
    out = HERE / 'runtime-proposals.jsonl'
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf-8')
    print(json.dumps({'rows': len(rows), 'proposals': sum(len(r['proposals']) for r in rows), 'problems': problems}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
