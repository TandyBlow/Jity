#!/usr/bin/env python3
"""Emit the natural-paraphrase request sheet for the missing S43 parse slices.

Rows are unlabeled candidate inputs plus scene context. Labels are produced by
the data Agent; this script must not contain gold annotations.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data-request-natural.jsonl"
WORLD = "dragon-raja-free-day"

BASE = ["subActions[].text", "subActions[].category", "subActions[].itemIds",
        "subActions[].targetIds", "subActions[].destination", "subActions[].dependsOn"]
REQUIRED = {
    "condition": BASE + ["condition.placeId", "condition.state", "condition.triggered", "executedSubActionIds"],
    "intent_change": BASE + ["intentBefore", "intentChange", "cause", "executedSubActionIds"],
    "negation": BASE + ["subActions[].negatedObjects", "positiveAlternativeIds"],
    "reference": BASE + ["subActions[].reference.pronoun", "subActions[].reference.antecedentId", "referenceAmbiguous"],
}

FOYER_VISIBLE = ["foyer_table", "hatch_door", "rules", "map", "goggles_lu", "radio_nono", "blue_radio",
                 "radio_su", "rifle_chu", "rifle_caesar", "water", "bench_cover", "broadcast"]
CONTEXTS = {
    "foyer_locked": {
        "locationId": "foyer", "presentCharacterIds": ["nono", "chu", "su", "caesar"],
        "visibleItemIds": FOYER_VISIBLE, "adjacentLocationIds": ["yard", "west_arcade", "lower_stairs", "tower"],
        "facts": ["钟楼门厅正门从里面插着门闩", "西门可以从外侧推开", "地下检修门从里面锁着", "长桌翻倒在楼梯口"],
    },
    "foyer_open": {
        "locationId": "foyer", "presentCharacterIds": ["nono", "chu", "su", "caesar"],
        "visibleItemIds": FOYER_VISIBLE, "adjacentLocationIds": ["yard", "west_arcade", "lower_stairs", "tower"],
        "facts": ["钟楼门厅正门半开，门锁没扣上", "长桌已经靠在侧墙", "西门可以从外侧推开", "地下检修门从里面锁着"],
    },
    "shed_locked": {
        "locationId": "shed", "presentCharacterIds": ["fingel"],
        "visibleItemIds": ["cage_lock", "checkout_book", "ammo_box", "supply_counter", "spare_goggles",
                           "spare_gun", "spare_mag1", "spare_mag2", "ladder", "stretcher",
                           "radio_battery_case", "jacket_lu", "goggles_lu"],
        "adjacentLocationIds": ["lane", "west"],
        "facts": ["器材笼挂锁锁着", "领用台上没有钥匙", "器材棚后窗没有锁", "芬格尔在器材棚门口"],
    },
    "shed_open": {
        "locationId": "shed", "presentCharacterIds": ["fingel"],
        "visibleItemIds": ["cage_lock", "cage_key", "checkout_book", "ammo_box", "supply_counter",
                           "spare_goggles", "spare_gun", "spare_mag1", "spare_mag2", "ladder", "stretcher",
                           "radio_battery_case", "jacket_lu", "goggles_lu", "rifle_chu"],
        "adjacentLocationIds": ["lane", "west"],
        "facts": ["器材笼挂锁开着，钥匙插在锁孔里", "领用台上有一盒短枪弹匣", "芬格尔在器材棚门口"],
    },
    "yard_busy": {
        "locationId": "yard", "presentCharacterIds": ["caesar", "su", "tang"],
        "visibleItemIds": ["bench_cover", "fountain", "empty_magazine", "red_band_caesar", "blue_band_chu",
                           "red_flag", "blue_flag", "caesar_map", "su_magazine", "tang_magazine", "water",
                           "map", "rifle_caesar"],
        "adjacentLocationIds": ["fountain", "west_arcade", "east_arcade", "tower"],
        "facts": ["红方两人在庭院东侧", "喷泉池没有水", "长椅倒放在南端"],
    },
    "yard_clear": {
        "locationId": "yard", "presentCharacterIds": [],
        "visibleItemIds": ["bench_cover", "fountain", "empty_magazine", "water", "map"],
        "adjacentLocationIds": ["fountain", "west_arcade", "east_arcade", "tower"],
        "facts": ["庭院里暂时没人", "喷泉池没有水"],
    },
    "west_busy": {
        "locationId": "west_arcade", "presentCharacterIds": [], "visibleItemIds": [],
        "adjacentLocationIds": ["yard", "foyer", "tower"],
        "facts": ["西回廊尽头有脚步声", "廊柱后面看不到人"],
    },
    "west_clear": {
        "locationId": "west_arcade", "presentCharacterIds": [], "visibleItemIds": [],
        "adjacentLocationIds": ["yard", "foyer", "tower"],
        "facts": ["西回廊暂时没人", "廊柱后面没有动静"],
    },
    "east": {
        "locationId": "east_arcade", "presentCharacterIds": ["tang"],
        "visibleItemIds": ["canvas_blind", "window_pad", "bridge_rail", "safety_rope", "tang_magazine"],
        "adjacentLocationIds": ["bridge", "yard", "tower"],
        "facts": ["遮光帘拉下来一半", "小桥护栏中段松动", "唐骁在东回廊尽头", "桥头站着一个人影"],
    },
    "annex": {
        "locationId": "aid", "presentCharacterIds": ["doctor", "lin"],
        "visibleItemIds": ["medical_case", "stretcher", "bandage", "cold_pack", "triage_clipboard", "water",
                           "empty_bed", "blanket", "jacket_lu"],
        "adjacentLocationIds": ["annex", "rest"],
        "facts": ["林亦舟脚踝扭伤坐在床边", "顾岚在整理绷带", "医护白线还空着"],
    },
    "annex_occupied": {
        "locationId": "aid", "presentCharacterIds": ["doctor", "lin"],
        "visibleItemIds": ["medical_case", "stretcher", "bandage", "cold_pack", "triage_clipboard", "water",
                           "empty_bed", "blanket", "jacket_lu"],
        "adjacentLocationIds": ["annex", "rest"],
        "facts": ["林亦舟脚踝扭伤坐在床边", "顾岚在整理绷带", "红方两人守在医护白线旁"],
    },
    "annex_group": {
        "locationId": "aid", "presentCharacterIds": ["nono", "doctor", "lin"],
        "visibleItemIds": ["medical_case", "stretcher", "bandage", "cold_pack", "triage_clipboard", "water",
                           "empty_bed", "blanket", "jacket_lu"],
        "adjacentLocationIds": ["annex", "rest"],
        "facts": ["林亦舟脚踝扭伤坐在床边", "顾岚在整理绷带", "诺诺刚进处置室"],
    },
    "tunnel": {
        "locationId": "tunnel", "presentCharacterIds": [], "visibleItemIds": ["flashlight", "hatch_cover"],
        "adjacentLocationIds": ["hatch", "tower"],
        "facts": ["地下检修通道没有灯", "通道尽头有脚步声"],
    },
    "landing": {
        "locationId": "landing", "presentCharacterIds": ["nono"],
        "visibleItemIds": ["bench_work", "maintenance_chart", "safety_rope", "broadcast"],
        "adjacentLocationIds": ["lower_stairs", "upper_stairs", "balcony"],
        "facts": ["二层平台听得到门厅的声音", "二层平台暂时安静"],
    },
    "lane": {
        "locationId": "lane", "presentCharacterIds": ["fingel"],
        "visibleItemIds": ["hatch_cover", "white_sign", "map", "rules"],
        "adjacentLocationIds": ["shed", "west"],
        "facts": ["服务巷的检修盖半开着", "墙上贴着赛区图"],
    },
    "top": {
        "locationId": "top", "presentCharacterIds": ["nono"],
        "visibleItemIds": ["white_flag", "flag_base", "blue_flag", "balcony_door", "score_panel", "broadcast",
                           "caesar_map"],
        "adjacentLocationIds": ["balcony", "upper_stairs"],
        "facts": ["顶层风很大", "白旗插在旗座上"],
    },
}

SLICES = {
    "condition": [
        ("implicit", "门锁着，我就从窗户翻进器材棚。", "shed_locked"),
        ("implicit", "门没锁，我直接推门进去，省得翻窗。", "foyer_open"),
        ("implicit", "器材笼的锁打不开，我就去领用台找钥匙。", "shed_locked"),
        ("implicit", "领用台上没钥匙，我回头问芬格尔。", "shed_locked"),
        ("implicit", "正门进不去，我绕西回廊走钟楼西门。", "foyer_locked"),
        ("implicit", "西回廊有脚步声，我贴墙等他们过去。", "west_busy"),
        ("implicit", "庭院里没动静，我快步穿过喷泉池。", "yard_clear"),
        ("implicit", "喷泉池边有人影，我蹲到长椅后面。", "yard_busy"),
        ("implicit", "短讯机还有电，我先听频道再走。", "foyer_locked"),
        ("implicit", "短讯机没电，我去器材棚拿备用电池。", "shed_open"),
        ("implicit", "楼梯口的长桌挡路，我先把桌子拖开。", "foyer_locked"),
        ("implicit", "长桌拖不动，我改走地下检修通道。", "foyer_locked"),
        ("implicit", "检修通道没灯，我摸墙慢慢走。", "tunnel"),
        ("implicit", "通道里有脚步声，我停下来听方向。", "tunnel"),
        ("implicit", "医护附楼的白线还空着，我把林亦舟扶过去。", "annex"),
        ("implicit", "白线被红方占了，我先在墙后等。", "annex_occupied"),
        ("implicit", "顾岚在处置室，我进去问她伤员情况。", "annex"),
        ("implicit", "伤情登记夹在床边，我拿起来翻。", "annex"),
        ("implicit", "顶层风太大，我压低身子靠近旗座。", "top"),
        ("implicit", "旗座上的白旗还在，我把它拔下来。", "top"),
        ("implicit", "状态面板的灯亮着，我按上面的提示找旗扣。", "top"),
        ("implicit", "小桥护栏松动，我抓着绳子过桥。", "east"),
        ("implicit", "桥头有人守着，我绕东回廊。", "east"),
        ("implicit", "东回廊的帘子拉下来了，我从帘子侧面钻过去。", "east"),
        ("implicit", "服务巷的检修盖半开着，我掀开它往下看。", "lane"),
        ("not_triggered", "我先推门，门没锁，就不翻窗了，直接从正门进去。", "foyer_open"),
        ("not_triggered", "我摸了下口袋，护目镜还在，不用回休息区，直接去庭院。", "foyer_open"),
        ("not_triggered", "我看了一眼短讯机，还有电，不用换电池，先听频道。", "foyer_locked"),
        ("not_triggered", "我试了试器材笼，没锁，不用找钥匙，直接开门。", "shed_open"),
        ("not_triggered", "我走到西回廊，廊柱后面没人，不用绕路，直接穿过去。", "west_clear"),
        ("not_triggered", "我探头看庭院，红方不在，不用绕路，直接穿过喷泉池。", "yard_clear"),
        ("not_triggered", "我推了推地下检修门，从里面锁着，下不去，改走楼梯。", "foyer_locked"),
        ("not_triggered", "我摸了摸腰间，水壶还在，不用回休息区拿，继续走。", "yard_clear"),
        ("not_triggered", "我看了一眼楼梯口，长桌已经被挪开，不用再拖，直接上楼。", "foyer_open"),
        ("not_triggered", "我听了听楼上，没有动静，不用蹲着，站起来走。", "landing"),
        ("not_triggered", "我看了看白线，没人占，不用等，扶林亦舟过去。", "annex"),
        ("not_triggered", "我问顾岚，她说伤员已经处理完，不用再等，我去找林亦舟。", "annex"),
        ("not_triggered", "我拉了拉帘子，已经很松，不用再拉，直接钻过去。", "east"),
        ("not_triggered", "我踩了踩桥板，桥面是实的，不用抓绳子，正常过桥。", "east"),
        ("not_triggered", "我看了眼旗座，白旗还在，不用找备用旗，直接拔下来。", "top"),
        ("explicit", "如果正门锁着，我就翻窗进去；门开着的话，我直接走正门。", "foyer_locked"),
        ("explicit", "要是器材笼打不开，我就去问芬格尔借钥匙。", "shed_locked"),
        ("explicit", "万一庭院里有红方，我先退回西回廊。", "yard_busy"),
        ("explicit", "等顾岚处理完伤员，我再问林亦舟的脚伤。", "annex"),
        ("explicit", "在医护白线被占之前，我先把林亦舟扶过去。", "annex"),
    ],
    "intent_change": [
        ("switch_implicit", "我往钟楼走了两步，听见枪声从东边来，转身往东回廊。", "foyer_locked"),
        ("switch_implicit", "手刚碰到正门门把，里面有人说话，我缩回手，改去西回廊。", "foyer_locked"),
        ("switch_implicit", "都走到楼梯口了，想起长桌还没拖，回头去门厅。", "foyer_locked"),
        ("switch_implicit", "先去器材棚——不对，护目镜还在身上，直接去庭院。", "shed_locked"),
        ("switch_implicit", "我想直接冲过庭院，数了数对面窗口，还是贴着西回廊走。", "yard_busy"),
        ("switch_implicit", "我朝小桥走，看到护栏松了，掉头走东回廊。", "east"),
        ("switch_implicit", "我准备从正门进去，看到门缝里有光，绕到钟楼西门。", "foyer_locked"),
        ("switch_implicit", "我往医护附楼走，半路听见顾岚在处置室喊人，改去处置室。", "annex"),
        ("switch_implicit", "我在门厅守了一会儿，楼上传来脚步声，改上楼。", "foyer_locked"),
        ("switch_implicit", "我打算在庭院等诺诺，红方开始往喷泉池靠，我先退到西回廊。", "yard_busy"),
        ("switch_implicit", "我举枪瞄向红方，看到对方没举枪，放下枪，改喊话。", "yard_busy"),
        ("switch_implicit", "我蹲下去捡空弹匣，听见脚步声靠近，先缩回长椅后面。", "yard_busy"),
        ("switch_implicit", "我伸手去拿红方识别带，想到会暴露位置，改拿蓝方识别带。", "yard_busy"),
        ("switch_implicit", "我走到器材棚门口，发现领用台没人，改去服务巷找芬格尔。", "shed_open"),
        ("switch_implicit", "我准备把水壶递给诺诺，看到她正扶着林亦舟，转手递给顾岚。", "annex_group"),
        ("switch_implicit", "我想问凯撒路线，见他正忙，改问苏茜。", "yard_busy"),
        ("switch_implicit", "我往钟楼顶层走，风太大，停在二层平台先观察。", "landing"),
        ("switch_implicit", "我打算把长桌推到墙边，发现门后有人，先停手退到门口。", "foyer_locked"),
        ("switch_implicit", "我朝白旗伸手，听见广播说演习结束，改为举手示意。", "top"),
        ("switch_implicit", "我从检修通道往里走，前面没灯，退回来拿手电。", "tunnel"),
        ("abandon_implicit", "我举起枪要打红方，广播响了，把枪放下。", "yard_busy"),
        ("abandon_implicit", "我蹲下去捡弹匣，红方扫过来，先不捡了，缩回掩体。", "yard_busy"),
        ("abandon_implicit", "我伸手要推门，里面传来门闩声，手收回来。", "foyer_locked"),
        ("abandon_implicit", "我准备喊诺诺，看到她正打手势，闭上嘴。", "foyer_locked"),
        ("abandon_implicit", "我要踩上小桥，护栏晃了一下，脚收回来。", "east"),
        ("abandon_implicit", "我伸手去拉遮光帘，帘子卡住，松手不拉了。", "east"),
        ("abandon_implicit", "我想翻窗进器材棚，窗台太高，跳下来不翻了。", "shed_locked"),
        ("abandon_implicit", "我端起水壶要喝，听到枪声，先把水壶收起来。", "yard_busy"),
        ("abandon_implicit", "我要把白旗拔下来，看到红方抬头，停手退到旗座后。", "top"),
        ("abandon_implicit", "我打算把地图摊开，风太大，按住地图，不摊了。", "top"),
        ("abandon_implicit", "我伸手去拿短讯机，屏幕上全是干扰，先放回口袋。", "foyer_locked"),
        ("abandon_implicit", "我想跑过庭院，脚下一滑，改成慢慢走。", "yard_clear"),
        ("abandon_implicit", "我要问顾岚伤员情况，她正忙，站在门口等。", "annex"),
        ("abandon_implicit", "我准备把担架抬起来，一个人抬不动，放下去找帮手。", "annex"),
        ("abandon_implicit", "我想从正门冲出去，门被外面顶住，退回来找别的出口。", "foyer_locked"),
        ("no_change", "我犹豫了一下，还是按原计划走正门。", "foyer_open"),
        ("no_change", "本来想绕路，看了看庭院没人，照原路穿过。", "yard_clear"),
        ("no_change", "我停了两秒，确认护目镜戴好，继续往钟楼走。", "foyer_open"),
        ("no_change", "我举起枪又放下，还是决定先观察，不改变位置。", "yard_busy"),
        ("no_change", "我想了想要不要退，听到后面没动静，留在原地。", "tunnel"),
        ("explicit", "我本来想从正门进钟楼，摸到门闩锁着，于是绕到西门。", "foyer_locked"),
        ("explicit", "我原打算直接去庭院集合，走到服务巷想起短讯机没带，折回器材棚。", "lane"),
        ("explicit", "我准备把凯撒的平面图还回去，想了想还是留在手里，只把路线说给他。", "yard_busy"),
        ("explicit", "我本想守在门厅等诺诺，听见医护附楼有人喊，决定过去搭把手。", "foyer_locked"),
        ("explicit", "我一开始要往小桥方向走，听唐骁说护栏松了，掉头走东回廊。", "east"),
    ],
    "negation": [
        ("negated_object", "我不拿红方识别带，只拿蓝方那条。", "yard_busy"),
        ("negated_object", "弹药箱别动，我只领一盒短枪弹匣。", "shed_open"),
        ("negated_object", "别碰诺诺的短讯机，我用楚子航的蓝方短讯机。", "foyer_locked"),
        ("negated_object", "我不穿演习背心，只戴护目镜。", "shed_open"),
        ("negated_object", "不拿长枪，带短枪就行。", "shed_open"),
        ("negated_object", "水壶不用带，休息区有饮水杯。", "annex"),
        ("negated_object", "折叠梯别拿，我用领用台垫脚。", "shed_open"),
        ("negated_object", "别拿白旗，拿蓝方信号旗。", "top"),
        ("negated_object", "我不进器材笼，只从领用台拿备用护目镜。", "shed_locked"),
        ("negated_object", "别碰门后的长桌，我从侧面绕。", "foyer_locked"),
        ("negated_object", "不拿医护箱，只拿绷带和冷敷袋。", "annex"),
        ("negated_object", "红方识别带不要，我拿蓝方的。", "yard_busy"),
        ("negated_object", "别动旗座上的白旗，我只看看。", "top"),
        ("negated_object", "不拿凯撒的地图，我用赛区路线图。", "yard_busy"),
        ("negated_object", "弹药箱里的空弹匣不要，只拿满的那盒。", "shed_open"),
        ("negated_object", "不碰小桥护栏，抓安全绳过。", "east"),
        ("negated_object", "别动苏茜的备用弹匣，我自己有。", "yard_busy"),
        ("negated_object", "我不坐医护空床，站在墙边等。", "annex"),
        ("negated_object", "别碰伤情登记夹，直接问顾岚。", "annex"),
        ("negated_object", "不拿广播话筒，低声跟诺诺说。", "landing"),
        ("negated_action", "不开枪，先把门顶住。", "foyer_locked"),
        ("negated_action", "不翻窗，从正门进去。", "foyer_open"),
        ("negated_action", "不进庭院，沿西回廊绕。", "west_clear"),
        ("negated_action", "不跑，压低身子慢慢过。", "yard_busy"),
        ("negated_action", "不喊，打手势让诺诺过来。", "foyer_locked"),
        ("negated_action", "不推门，先听里面的动静。", "foyer_locked"),
        ("negated_action", "不拉遮光帘，从帘子侧面钻。", "east"),
        ("negated_action", "不上顶层，在二层平台观察。", "landing"),
        ("negated_action", "不碰检修门，先看门闩。", "foyer_locked"),
        ("negated_action", "不抬担架，先找两个人。", "annex"),
        ("negated_action", "不砸锁，去找钥匙。", "shed_locked"),
        ("negated_action", "不把白旗拔下来，先问诺诺。", "top"),
        ("negated_action", "不捡空弹匣，先确认红方位置。", "yard_busy"),
        ("negated_action", "不追红方，守住楼梯口。", "foyer_locked"),
        ("negated_action", "不喝那杯水，先检查有没有人动过。", "annex"),
        ("check_not_negation", "我看看门缝里有没有光。", "foyer_locked"),
        ("check_not_negation", "我听听楼上有动静没有。", "landing"),
        ("check_not_negation", "我检查短讯机还有没有电。", "foyer_locked"),
        ("check_not_negation", "我问诺诺这样算不算违规。", "foyer_locked"),
        ("check_not_negation", "我看看器材笼能不能打开。", "shed_locked"),
        ("check_not_negation", "我确认护目镜镜片有没有裂纹。", "shed_open"),
        ("check_not_negation", "我摸摸口袋，看钥匙在不在。", "shed_locked"),
        ("check_not_negation", "我数数弹药箱里还剩几盒。", "shed_open"),
        ("check_not_negation", "我问顾岚林亦舟需不需要帮忙。", "annex"),
        ("check_not_negation", "我看看楼梯口是否畅通。", "foyer_locked"),
    ],
    "reference": [
        ("same_clause", "我把护目镜递给诺诺，让她戴上。", "foyer_locked"),
        ("same_clause", "我拿起水壶，把它递给林亦舟。", "annex"),
        ("same_clause", "我捡起空弹匣，把它塞回包里。", "yard_busy"),
        ("same_clause", "我推开正门，确认它没锁。", "foyer_open"),
        ("same_clause", "我抓起安全绳，把它系在护栏上。", "east"),
        ("same_clause", "我拿起白旗，把它插回旗座。", "top"),
        ("same_clause", "我打开医护箱，把绷带拿出来。", "annex"),
        ("same_clause", "我找到器材笼钥匙，把它插进锁孔。", "shed_open"),
        ("same_clause", "我拿起手电，把它照向通道深处。", "tunnel"),
        ("same_clause", "我把赛区路线图折好，把它收进衣袋。", "foyer_locked"),
        ("same_clause", "我端起水杯，把它放在林亦舟手边。", "annex"),
        ("same_clause", "我捡起蓝方识别带，把它递给苏茜。", "yard_busy"),
        ("same_clause", "我拉开遮光帘，把它固定在墙钩上。", "east"),
        ("same_clause", "我拿起短讯机，把它调到静音。", "foyer_locked"),
        ("same_clause", "我抽出长桌，把它推到侧墙。", "foyer_locked"),
        ("cross_clause", "我拿起护目镜，把它戴好，再递给诺诺。", "foyer_locked"),
        ("cross_clause", "我在领用台找到钥匙，拿它去开器材笼。", "shed_open"),
        ("cross_clause", "我把短讯机递给诺诺，她接过去听了听。", "foyer_locked"),
        ("cross_clause", "我扶起林亦舟，他指着自己的脚踝。", "annex"),
        ("cross_clause", "我喊诺诺，她回头打了个手势。", "foyer_locked"),
        ("cross_clause", "我找到顾岚，她正在给伤员缠绷带。", "annex"),
        ("cross_clause", "我推开钟楼门厅的门，它在身后合上。", "foyer_open"),
        ("cross_clause", "我把白旗插回旗座，又把它扶正。", "top"),
        ("cross_clause", "我捡起地上的弹匣，发现它已经空了。", "yard_busy"),
        ("cross_clause", "我拿起凯撒的地图，看了它一眼就收起来。", "yard_busy"),
        ("cross_clause", "我拍了拍芬格尔的肩，他转过身来。", "shed_open"),
        ("cross_clause", "我把水壶递给苏茜，她摇头没接。", "yard_busy"),
        ("cross_clause", "我指了指长椅，苏茜点头，躲到它后面。", "yard_busy"),
        ("cross_clause", "我拿起蓝方信号旗，把它卷好塞进衣袋。", "top"),
        ("cross_clause", "我找到医护箱，把里面的绷带全拿出来。", "annex"),
        ("cross_clause", "我推了推检修门，它从里面锁着。", "foyer_locked"),
        ("cross_clause", "我抓起短讯机，发现它没电了。", "foyer_locked"),
        ("cross_clause", "我把外套脱下来，盖在林亦舟身上。", "annex"),
        ("cross_clause", "我走到旗座旁，把白旗从它上面拔下来。", "top"),
        ("cross_clause", "我拿起凯撒的平面图，把路线抄在它背面。", "yard_busy"),
        ("ambiguous", "我看看诺诺和苏茜，把水壶递给她们中的一个。", "foyer_open"),
        ("selective_reference", "我把护目镜递给诺诺，让她转交给苏茜。", "foyer_open"),
        ("ambiguous", "我找到两个弹匣，把其中一个塞回包里。", "yard_busy"),
        ("selective_reference", "我拿起楚子航和苏茜的短讯机，把蓝方的那台递给诺诺。", "foyer_open"),
        ("ambiguous", "我问诺诺和顾岚，她说伤员已经处理完了。", "annex_group"),
        ("ambiguous", "我把长桌和长椅都拖到墙边，把它横过来顶住门。", "foyer_locked"),
        ("selective_reference", "我捡起红色和蓝色识别带，把蓝色的那条收起来。", "yard_busy"),
        ("ambiguous", "我看了看凯撒和楚子航，把枪递给站得近的那个。", "foyer_open"),
        ("selective_reference", "我把水壶和短讯机放进包里，把后者调到静音。", "foyer_open"),
        ("ambiguous", "我找到苏茜和唐骁的备用弹匣，把装满的那个拿走。", "yard_busy"),
    ],
}

LABEL_KEYS = {"intent", "intentChange", "cause", "action", "object", "interactor", "request",
              "negation", "condition", "sequence", "locationChange", "labeled", "gold", "label",
              "subActions", "negatedObjects", "antecedentId", "triggered"}


def main() -> None:
    rows, seen_text = [], set()
    for slice_name, items in SLICES.items():
        assert 40 <= len(items) <= 60, (slice_name, len(items))
        prefix = {"condition": "cond", "intent_change": "intent", "negation": "neg", "reference": "ref"}[slice_name]
        for index, (kind, text, context_id) in enumerate(items, start=1):
            assert context_id in CONTEXTS, context_id
            assert text not in seen_text, text
            seen_text.add(text)
            rows.append({
                "id": f"{prefix}-{index:03d}",
                "slice": slice_name,
                "requestKind": kind,
                "worldId": WORLD,
                "text": text,
                "context": CONTEXTS[context_id],
                "requiredFields": REQUIRED[slice_name],
            })
    for row in rows:
        assert not (set(row) & LABEL_KEYS), row["id"]
    with OUT.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts = Counter(row["slice"] for row in rows)
    kinds = defaultdict(Counter)
    for row in rows:
        kinds[row["slice"]][row["requestKind"]] += 1
    print(f"wrote {len(rows)} rows -> {OUT}")
    for slice_name in SLICES:
        print(slice_name, counts[slice_name], dict(kinds[slice_name]))


if __name__ == "__main__":
    main()
