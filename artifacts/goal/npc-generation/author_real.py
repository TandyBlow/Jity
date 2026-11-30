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
 'npc-real-007': [
  ('诺诺翻过故障短讯机，抠开后盖看电池触点', '检查', 'use', {'objectId': 'radio_nono'}, 'confirm', '恢复联络是她的任务'),
  ('诺诺把赛区路线图摊在膝上，把去钟楼的走法在心里过一遍', '对照', 'observe', {'objectId': 'map'}, 'coordinate', '见面时要把路线说清楚'),
 ],
 'npc-real-008': [
  ('秦越把领用簿摊在领用台上，核对今天的器材登记', '核对', 'other', {'objectId': 'checkout_book'}, 'confirm', '发放要能追溯'),
  ('秦越让芬格尔把相机电池拿来比对型号', '比对', 'communicate', {'targetId': 'fingel'}, 'confirm', '两种电池容易拿错'),
 ],
 'npc-real-009': [
  ('沈澄把水壶放到床边，先坐稳再说话', '安置', 'use', {'objectId': 'water'}, 'hold', '先安顿自己'),
  ('沈澄问富山雅史外面现在谁还在跑', '询问', 'communicate', {'targetId': 'tomiyama'}, 'confirm', '只说明亲眼看见的'),
 ],
 'npc-real-010': [
  ('苏茜检查低窗的软垫是否挪位', '检查', 'observe', {'objectId': 'window_pad'}, 'confirm', '退路不能被堵'),
  ('苏茜举起短讯机核对蓝方频道有没有求助', '监听', 'use', {'objectId': 'radio_su'}, 'confirm', '先确认有没有人需要帮助'),
 ],
 'npc-real-011': [
  ('唐骁退到石花槽后面，卸下空弹匣换上满弹匣', '换弹匣', 'use', {'objectId': 'tang_magazine'}, 'support', '探身前先把枪备好'),
  ('唐骁贴着长椅边缘探头，数钟楼正门进出的人', '观察', 'observe', {'objectId': 'bench_cover'}, 'confirm', '掩护要靠确认过的位置'),
 ],
 'npc-real-012': [
  ('富山雅史问沈澄退出前看见过哪条路线', '询问', 'communicate', {'targetId': 'shen'}, 'confirm', '退出者也只说出亲眼所见'),
  ('富山雅史把毯子叠好放在空床边，留出通道', '整理', 'assist', {'objectId': 'blanket'}, 'support', '通道不能堆东西'),
 ],
 'npc-real-013': [
  ('周映蹲下试了试白旗锁扣，看往哪边能松开', '检查', 'observe', {'objectId': 'white_flag'}, 'confirm', '弄错方向会扯坏旗杆'),
  ('周映把安全绳在旗杆上绕好，确认受力点', '加固', 'use', {'objectId': 'flag_rope'}, 'support', '守旗台先保绳子'),
 ],
 'npc-real-014': [
  ('凯撒把红方旗展开检查旗面有没有折痕', '检查', 'use', {'objectId': 'red_flag'}, 'support', '登台前旗子要完好'),
  ('凯撒按下短讯机，试着接通红方频道', '呼叫', 'use', {'objectId': 'radio_caesar'}, 'coordinate', '先恢复联络'),
 ],
 'npc-real-015': [
  ('楚子航沿钟楼楼梯下到检修门旁，检查门闩是否插紧', '检查', 'observe', {'locationId': 'hatch'}, 'confirm', '地下路线不能留漏洞'),
  ('楚子航举起蓝色短讯机，确认频道仍通', '测试', 'use', {'objectId': 'blue_radio'}, 'confirm', '守旗台要先能联络'),
 ],
 'npc-real-016': [
  ('顾岚把冷敷包从冷藏格取出，放在空床边的托盘上', '准备', 'assist', {'objectId': 'cold_pack'}, 'support', '有人扭伤就要立刻处置'),
  ('顾岚翻开分诊夹，核对退出者的名单', '核对', 'observe', {'objectId': 'triage_clipboard'}, 'confirm', '退出者不能带枪回来'),
 ],
 'npc-real-017': [
  ('芬格尔问路明非刚才有没有人从领用台这边过去', '打听', 'communicate', {'targetId': 'lu'}, 'confirm', '来往的人都是素材'),
  ('芬格尔把相机电池换进机身，对着领用台试拍', '试拍', 'use', {'objectId': 'camera_battery'}, 'support', '电池是拍照的前提'),
 ],
 'npc-real-018': [
  ('林亦舟朝曼施坦因说明自己是实际扭伤，不是演习弹蹭的', '说明', 'communicate', {'targetId': 'manstein'}, 'confirm', '先把真伤说清楚'),
  ('林亦舟把演习枪推到墙根，请曼施坦因帮忙叫担架', '求助', 'communicate', {'targetId': 'manstein', 'objectId': 'lin_gun'}, 'delegate', '枪不能挡路，人也搬不动'),
 ],
 'npc-real-019': [
  ('曼施坦因问林亦舟脚踝还能不能承重', '询问', 'communicate', {'targetId': 'lin'}, 'confirm', '先核实伤情'),
  ('曼施坦因在事件记录单上记下西回廊的伤情与时间', '记录', 'other', {'objectId': 'incident_form'}, 'confirm', '记录要能核对'),
 ],
 'npc-real-020': [
  ('诺诺检查短讯机的电池盖，确认触点有没有松', '检查', 'use', {'objectId': 'radio_nono'}, 'confirm', '恢复联络是她的任务'),
  ('诺诺把路线图折好塞回腰间，走到巷口听动静', '观察', 'observe', {'locationId': 'lane', 'objectId': 'map'}, 'approach', '先摸清外面的情况'),
 ],
 'npc-real-021': [
  ('秦越把领用簿翻到新的一页，记下刚发出的电池', '记录', 'other', {'objectId': 'checkout_book'}, 'confirm', '发放要能追溯'),
  ('秦越问芬格尔电池是不是从器材笼里领的', '询问', 'communicate', {'targetId': 'fingel'}, 'confirm', '两种电池容易拿错'),
 ],
 'npc-real-022': [
  ('沈澄把毯子往床边挪，给过道让出位置', '整理', 'assist', {'objectId': 'blanket'}, 'support', '通道不能堆东西'),
  ('沈澄问富山雅史外面有没有新的伤员送进来', '询问', 'communicate', {'targetId': 'tomiyama'}, 'confirm', '先问清再决定帮什么'),
 ],
 'npc-real-023': [
  ('苏茜检查低窗软垫有没有被踢开', '检查', 'observe', {'objectId': 'window_pad'}, 'confirm', '退路不能被堵'),
  ('苏茜朝曼施坦因报告蓝方频道没有回应', '报告', 'communicate', {'targetId': 'manstein'}, 'coordinate', '联络不上要让人知道'),
 ],
 'npc-real-024': [
  ('唐骁卸下空弹匣，换上满弹匣', '换弹匣', 'use', {'objectId': 'tang_magazine'}, 'support', '探身前先把枪备好'),
  ('唐骁贴着长椅边缘探头，记下钟楼正门的人数', '观察', 'observe', {'objectId': 'bench_cover'}, 'confirm', '掩护要靠确认过的位置'),
 ],
 'npc-real-025': [
  ('富山雅史把毯子叠好，放到空床尾', '整理', 'assist', {'objectId': 'blanket'}, 'support', '通道不能堆东西'),
  ('富山雅史问沈澄要不要喝水', '询问', 'communicate', {'targetId': 'shen'}, 'support', '退出者也要照顾'),
 ],
 'npc-real-026': [
  ('周映试着松开白旗锁扣，看旗杆会不会晃', '检查', 'observe', {'objectId': 'white_flag'}, 'confirm', '弄错方向会扯坏旗杆'),
  ('周映把安全绳绕在旗杆上，拉紧确认', '加固', 'use', {'objectId': 'flag_rope'}, 'support', '守旗台先保绳子'),
 ],
 'npc-real-030': [
  ('芬格尔把相机电池换进机身，试拍领用台', '试拍', 'use', {'objectId': 'camera_battery'}, 'support', '电池是拍照的前提'),
  ('芬格尔问秦越备用蓝色识别带是谁交回来的', '打听', 'communicate', {'targetId': 'qin'}, 'confirm', '登记信息可以换拍摄机会'),
 ],
 'npc-real-033': [
  ('诺诺把路线图摊开，核对去钟楼的走法', '对照', 'observe', {'objectId': 'map'}, 'coordinate', '见面时要把路线说清楚'),
  ('诺诺检查短讯机电池盖有没有扣紧', '检查', 'use', {'objectId': 'radio_nono'}, 'confirm', '恢复联络是她的任务'),
 ],
 'npc-real-034': [
  ('秦越把领用簿摊开，核对备用识别带的登记', '核对', 'other', {'objectId': 'checkout_book'}, 'confirm', '发放要能追溯'),
  ('秦越问芬格尔备用蓝色识别带是替谁领的', '询问', 'communicate', {'targetId': 'fingel'}, 'confirm', '登记信息要对得上人'),
 ],
 'npc-real-041': [
  ('楚子航问诺诺红方现在控制哪几个方向', '询问', 'communicate', {'targetId': 'nono'}, 'confirm', '守旗台要先知己知彼'),
  ('楚子航把演习枪背到身后，先看钟楼门口的动静', '观察', 'observe', {'objectId': 'rifle_chu', 'locationId': 'tower'}, 'confirm', '门口安静才敢换位'),
 ],
 'npc-real-045': [
  ('诺诺问楚子航钟楼还能不能守住', '询问', 'communicate', {'targetId': 'chu'}, 'confirm', '先确认蓝方的打算'),
  ('诺诺把短枪的保险合上，压住枪口', '检查', 'use', {'objectId': 'pistol_nono'}, 'hold', '巷子里先别走火'),
 ],
 'npc-real-046': [
  ('秦越把领用簿翻到新页，记下刚发的护目镜', '记录', 'other', {'objectId': 'checkout_book'}, 'confirm', '发放要能追溯'),
  ('秦越问芬格尔电池是不是从器材笼里领的', '询问', 'communicate', {'targetId': 'fingel'}, 'confirm', '两种电池容易拿错'),
 ],
 'npc-real-068': [
  ('芬格尔把相机电池换进机身，对着领口试拍', '试拍', 'use', {'objectId': 'camera_battery'}, 'support', '电池是拍照的前提'),
  ('芬格尔问秦越备用蓝色识别带还有没有登记', '打听', 'communicate', {'targetId': 'qin'}, 'confirm', '登记信息可以换拍摄机会'),
 ],
 'npc-real-072': [
  ('秦越把领用簿摊平，核对备用识别带的去向', '核对', 'other', {'objectId': 'checkout_book'}, 'confirm', '发放要能追溯'),
  ('秦越问芬格尔备用蓝色识别带是谁在用', '询问', 'communicate', {'targetId': 'fingel'}, 'confirm', '登记信息要对得上人'),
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
