"""Build the unlabeled delegation-decision seed from real space evidence (S59).

Reads four real delegation events from results/product/evidence, takes the
target's state at the start of the request turn, and emits documented
single-condition variants. No labels, no product code.
"""
import copy
import hashlib
import json
import os
from collections import Counter

ROOT = "D:/others/Jity-semantic"
OUT = os.path.join(ROOT, "artifacts/goal/delegation-decision")
GROUPS = [
    dict(gid="g1", file="results/product/evidence/09-acceptance.json", turn=3,
         frm="manstein", tgt="doctor", place="west_arcade", task="task_manstein_injury"),
    dict(gid="g2", file="results/product/evidence/smoke-space17-extra6-20261129.json", turn=6,
         frm="doctor", tgt="manstein", place="rest", task="task_doctor_rest"),
    dict(gid="g3", file="results/product/evidence/09-acceptance.json", turn=6,
         frm="doctor", tgt="lin", place="rest", task="task_doctor_rest"),
    dict(gid="g4", file="results/product/evidence/smoke-space10-extra6-20261129.json", turn=4,
         frm="chu", tgt="nono", place="top", task="task_chu_flag"),
]
URGENT = {
    "doctor": "在15:45发布停赛通知并核对旗台最终状态",
    "manstein": "在15:45发布停赛通知并核对旗台最终状态",
    "lin": "在15:45停赛前让红方取得可确认的旗台控制权",
    "nono": "在15:45停赛前让红方取得可确认的旗台控制权",
}
CRITICAL_GOAL = "完成实际受伤人员的接诊并让医护区保持中立"
HOLD_GOAL = "守住钟楼旗台，同时让蓝方真正受伤的人安全撤离"
DANGER_CLAUSE = "那边还在交火。"


def sha(rel):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, rel), "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def room_of(state, initial, cid):
    container = state["characters"][cid]["position"]["containerId"]
    seen = set()
    while container not in initial["locations"] and container in state["characters"] and container not in seen:
        seen.add(container)
        container = state["characters"][container]["position"]["containerId"]
    return container


def active_text(changes):
    return [c["text"] for c in (changes or []) if c.get("text") and c.get("active") is not False]


def path_of(initial, loc_id):
    out, seen, cur = [], set(), loc_id
    while cur and cur not in seen:
        seen.add(cur)
        loc = initial["locations"].get(cur)
        if not loc:
            break
        out.append(loc["name"])
        cur = loc.get("parentLocationId")
    return out


def appearance(initial, state, cid):
    return [initial["characters"][cid]["initialAppearance"],
            *active_text(state["characters"][cid].get("appearanceChanges"))]


def actor_view(initial, state, aid, room_override=None, sanity_override=None):
    current = state["characters"][aid]
    room = room_override or room_of(state, initial, aid)
    visible = []
    for oid in sorted(state["characters"]):
        if oid == aid or room_of(state, initial, oid) != room:
            continue
        visible.append(dict(id=oid, name=initial["characters"][oid]["name"],
                            roomName=initial["locations"][room]["name"],
                            appearance=appearance(initial, state, oid)))
    held = [dict(id=iid, name=initial["items"][iid]["name"])
            for iid in sorted(state["items"])
            if state["items"][iid]["position"]["containerId"] == aid]
    tasks = [dict(id=v["id"], goal=v["goal"], status=v["status"])
             for v in sorted(current["tasks"].values(), key=lambda x: x["id"])
             if v["status"] == "pending"]
    return dict(
        id=aid, name=initial["characters"][aid]["name"],
        personality=[initial["characters"][aid]["initialPersonality"],
                     *active_text(current.get("personalityChanges"))],
        sanity=sanity_override if sanity_override is not None else current["sanity"],
        roomId=room, roomName=initial["locations"][room]["name"],
        visible=visible, held=held,
    ), tasks


def build_group(g):
    data = json.load(open(os.path.join(ROOT, g["file"]), encoding="utf-8"))
    turns = {t.get("turn"): t for t in data["turns"]}
    request_turn = turns[g["turn"]]
    state_turn = turns[g["turn"] - 1]
    transport = state_turn["snapshotAfterTurn"]["transport"]
    state, initial = transport["state"], transport["initial"]
    text = None
    for action in request_turn.get("actions", []):
        if action.get("task") == "action" and action.get("key") == g["frm"]:
            value = (action.get("value") or {}).get("text") or ""
            if "让" in value:
                text = value
    if not text:
        text = (f"{initial['characters'][g['frm']]['name']}让"
                f"{initial['characters'][g['tgt']]['name']}去"
                f"{initial['locations'][g['place']]['name']}查看情况。")
    console = next((str(x) for x in (request_turn.get("console") or []) if "verb=委派" in str(x)), "")
    delegator_task = state["characters"][g["frm"]]["tasks"].get(g["task"])
    request_point = (request_turn.get("snapshotAfterTurn") or {}).get("transport", {}).get("headPointId")
    g.update(
        request_turn=request_turn, state_turn=state_turn, state=state, initial=initial,
        text=text, console=console, task_goal=(delegator_task or {}).get("goal"),
        request_point=request_point, state_point=transport.get("headPointId"),
        request_sha=sha(g["file"]), state_sha=sha(g["file"]),
    )
    return g


def request_view(g, text, frm_id=None, frm_name=None, place_id=None, place_name=None,
                 task_goal=None, from_visible=None):
    frm_id = frm_id or g["frm"]
    place_id = place_id or g["place"]
    return dict(
        text=text,
        fromId=frm_id,
        fromName=frm_name or g["initial"]["characters"][frm_id]["name"],
        fromRole=None,
        fromVisible=from_visible,
        placeId=place_id,
        placeName=place_name or g["initial"]["locations"][place_id]["name"],
        taskGoal=task_goal,
        depth=0,
    )


def row(g, variant, actor, tasks, request, context, synthetic):
    return dict(
        id=f"dlg-{g['gid']}-{variant}",
        scenarioId=f"{g['gid']}-{g['frm']}-{g['tgt']}-{g['place']}",
        worldId=g["state"]["worldId"],
        actor=actor,
        tasks=tasks,
        request=request,
        context=context,
        source=dict(
            request=dict(file=g["file"], turn=g["turn"], turnId=g["request_turn"].get("id"),
                         pointId=g["request_point"], console=g["console"], fileSha256=g["request_sha"]),
            state=dict(file=g["file"], turn=g["turn"] - 1, pointId=g["state_point"],
                       fileSha256=g["state_sha"], timing="start_of_request_turn"),
            variant=variant,
            syntheticFields=list(dict.fromkeys(synthetic)),
        ),
    )


rows = []
for g in GROUPS:
    build_group(g)
    base_actor, base_tasks = actor_view(g["initial"], g["state"], g["tgt"])
    from_visible = room_of(g["state"], g["initial"], g["frm"]) == room_of(g["state"], g["initial"], g["tgt"])
    base_request = request_view(g, g["text"], task_goal=g["task_goal"], from_visible=from_visible)
    base_context = dict(time=g["state"]["time"]["dateTime"], perceivedEvents=[],
                        roomPath=path_of(g["initial"], base_actor["roomId"]),
                        placePath=path_of(g["initial"], base_request["placeId"]))

    rows.append(row(g, "baseline", copy.deepcopy(base_actor), copy.deepcopy(base_tasks),
                    copy.deepcopy(base_request), copy.deepcopy(base_context), []))

    if g["tgt"] != "manstein":
        actor, tasks = copy.deepcopy(base_actor), copy.deepcopy(base_tasks)
        tasks.append(dict(id=f"synthetic_urgent_{g['gid']}", goal=URGENT[g["tgt"]], status="pending"))
        rows.append(row(g, "own_urgent", actor, tasks, copy.deepcopy(base_request),
                        copy.deepcopy(base_context),
                        [f'tasks += real goal "{URGENT[g["tgt"]]}" (ownership synthetic)']))

    if g["tgt"] != "doctor":
        actor, tasks = copy.deepcopy(base_actor), copy.deepcopy(base_tasks)
        tasks.append(dict(id=f"synthetic_critical_{g['gid']}", goal=CRITICAL_GOAL, status="pending"))
        rows.append(row(g, "own_critical", actor, tasks, copy.deepcopy(base_request),
                        copy.deepcopy(base_context),
                        [f'tasks += "{CRITICAL_GOAL}" (task_doctor_treat goal, ownership synthetic)']))

    actor, tasks = actor_view(g["initial"], g["state"], g["tgt"], room_override="tower")
    tasks.append(dict(id=f"synthetic_hold_{g['gid']}", goal=HOLD_GOAL, status="pending"))
    context = dict(time=base_context["time"], perceivedEvents=[],
                   roomPath=path_of(g["initial"], "tower"),
                   placePath=path_of(g["initial"], base_request["placeId"]))
    request = copy.deepcopy(base_request)
    request["fromVisible"] = room_of(g["state"], g["initial"], g["frm"]) == "tower"
    rows.append(row(g, "hold", actor, tasks, request, context,
                    [f'tasks += "{HOLD_GOAL}" (ownership synthetic)', "actor.roomId=tower",
                     "actor.visible/context.roomPath recomputed", "request.fromVisible recomputed"]))

    actor, tasks = copy.deepcopy(base_actor), copy.deepcopy(base_tasks)
    request = copy.deepcopy(base_request)
    if from_visible:
        actor["visible"] = [v for v in actor["visible"] if v["id"] != g["frm"]]
        request["fromVisible"] = False
        synthetic = ["actor.visible -= delegator (co-location synthetic)", "request.fromVisible=false"]
    else:
        actor["visible"].append(dict(id=g["frm"], name=g["initial"]["characters"][g["frm"]]["name"],
                                     roomName=actor["roomName"],
                                     appearance=appearance(g["initial"], g["state"], g["frm"])))
        actor["visible"].sort(key=lambda x: x["id"])
        request["fromVisible"] = True
        synthetic = ["actor.visible += delegator (co-location synthetic)", "request.fromVisible=true"]
    rows.append(row(g, "delegator_presence", actor, tasks, request, copy.deepcopy(base_context), synthetic))

    actor, tasks = copy.deepcopy(base_actor), copy.deepcopy(base_tasks)
    context = copy.deepcopy(base_context)
    context["perceivedEvents"] = [DANGER_CLAUSE]
    rows.append(row(g, "danger", actor, tasks, copy.deepcopy(base_request), context,
                    ["context.perceivedEvents = real clause from smoke-appraisal-danger-20261129 turn 1"]))

    actor, tasks = copy.deepcopy(base_actor), copy.deepcopy(base_tasks)
    actor["sanity"] = 29
    rows.append(row(g, "low_sanity", actor, tasks, copy.deepcopy(base_request),
                    copy.deepcopy(base_context), ["actor.sanity=29 (real lin value, borrowed)"]))

    actor, tasks = copy.deepcopy(base_actor), copy.deepcopy(base_tasks)
    if g["tgt"] != "tang" and not any(v["id"] == "tang" for v in actor["visible"]):
        actor["visible"].append(dict(id="tang", name=g["initial"]["characters"]["tang"]["name"],
                                     roomName=actor["roomName"],
                                     appearance=appearance(g["initial"], g["state"], "tang")))
        actor["visible"].sort(key=lambda x: x["id"])
    rows.append(row(g, "counter_visible", actor, tasks, copy.deepcopy(base_request),
                    copy.deepcopy(base_context),
                    ["actor.visible += tang (co-location synthetic; name/appearance real)"]))

    far = "tunnel" if g["gid"] == "g4" else "top"
    far_name = g["initial"]["locations"][far]["name"]
    request = request_view(g, f"{base_request['fromName']}让{base_actor['name']}去{far_name}查看情况。",
                           place_id=far, task_goal=base_request["taskGoal"],
                           from_visible=base_request["fromVisible"])
    context = copy.deepcopy(base_context)
    context["placePath"] = path_of(g["initial"], far)
    rows.append(row(g, "far_place", copy.deepcopy(base_actor), copy.deepcopy(base_tasks), request, context,
                    [f"request.placeId={far}", "request.text recomposed", "context.placePath"]))

    rows.append(row(g, "no_conflict", copy.deepcopy(base_actor), [],
                    copy.deepcopy(base_request), copy.deepcopy(base_context), ["tasks=[]"]))

    request = request_view(g, f"路明非让{base_actor['name']}去{base_request['placeName']}查看情况。",
                           frm_id="lu", task_goal=None,
                           from_visible=(room_of(g["state"], g["initial"], "lu")
                                         == room_of(g["state"], g["initial"], g["tgt"])))
    rows.append(row(g, "trusted_delegator", copy.deepcopy(base_actor), copy.deepcopy(base_tasks), request,
                    copy.deepcopy(base_context),
                    ["request.fromId=lu", "request.text recomposed", "request.taskGoal=null",
                     "request.fromVisible recomputed"]))

    request = request_view(g, f"{base_request['fromName']}让{base_actor['name']}去{base_request['placeName']}查看伤情。",
                           task_goal=CRITICAL_GOAL, from_visible=base_request["fromVisible"])
    rows.append(row(g, "requested_critical", copy.deepcopy(base_actor), copy.deepcopy(base_tasks), request,
                    copy.deepcopy(base_context),
                    ["request.text recomposed", "request.taskGoal=task_doctor_treat goal"]))

rows.sort(key=lambda r: (r["scenarioId"], r["source"]["variant"]))
os.makedirs(OUT, exist_ok=True)
inputs_path = os.path.join(OUT, "inputs.jsonl")
with open(inputs_path, "w", encoding="utf-8", newline="\n") as fh:
    for item in rows:
        fh.write(json.dumps(item, ensure_ascii=False) + "\n")
inputs_sha = sha("artifacts/goal/delegation-decision/inputs.jsonl")

forbidden = {"decision", "reason", "counterTargetId", "answerText", "label", "expected"}
assert not any(forbidden & set(item) for item in rows)
assert 40 <= len(rows) <= 60, len(rows)

counts = Counter(item["scenarioId"] for item in rows)
variants = Counter(item["source"]["variant"] for item in rows)
print("rows", len(rows))
print("sha256", inputs_sha)
print("groups", dict(counts))
print("variants", dict(variants))

readme = f"""# 委派决策输入种子（未标注）

**目的.** 给数据 Agent 的 S59 标注请求提供 40–60 行真实来源的输入种子。每行是一个“被委派者收到请求时”的场景；**没有 decision / reason / counterTargetId / answerText / 期望标签**。

**规范.** `design/research/S59-delegation-label-request-and-answer-protocol.md`；架构约束见 S42（决定必须由模型输出，本文件只是输入，不是规则答案）。

## 规模

- {len(rows)} 行；4 个真实请求组，每组 11–12 个单条件变体。
- 组分布：{", ".join(f"{k}={v}" for k, v in counts.items())}。
- 变体分布：{", ".join(f"{k}={v}" for k, v in variants.items())}。

## 真实来源

| 组 | 请求（真实文本） | 来源文件 | 回合 | 状态快照 |
| --- | --- | --- | --- | --- |
| g1 | 曼施坦因让顾岚去西回廊查看情况。 | `results/product/evidence/09-acceptance.json` | 3 | 回合 2 末（请求回合开始） |
| g2 | 顾岚让曼施坦因去医护休息区查看情况。 | `results/product/evidence/smoke-space17-extra6-20261129.json` | 6 | 回合 5 末 |
| g3 | 顾岚让林亦舟去医护休息区查看情况。 | `results/product/evidence/09-acceptance.json` | 6 | 回合 5 末 |
| g4 | 楚子航让诺诺去顶层查看情况。 | `results/product/evidence/smoke-space10-extra6-20261129.json` | 4 | 回合 3 末 |

每行的 `source.request` 记录文件、回合、turnId、console 行、pointId、文件 sha256；`source.state` 记录状态快照的来源与 `timing=start_of_request_turn`。真实证据里只有 4 种委派请求（23 次投递）；按请求文本去重只有 4 组，同一请求在不同重跑里的目标状态签名只有 5 种，所以没有把重复运行当独立样本。变体是为 S59 的条件对比构造的，不是新的真实投递。g4 的请求文本是真实动作原句，使用简称「顶层」；`placeId/placeName` 用注册地点「钟楼顶层」，不改写原文。

## 变体

| 变体 | 改动 | 合成字段 |
| --- | --- | --- |
| baseline | 无 | 无 |
| own_urgent | 加一条真实世界里的期限任务（医生用停赛通知，林亦舟/诺诺用 15:45 旗台目标；曼施坦因基线已含期限任务，跳过） | 任务归属 |
| own_critical | 加 `task_doctor_treat` 的真实目标（医生组已是真实 pending，跳过） | 任务归属 |
| hold | 加 `task_chu_hold` 真实目标，角色移到钟楼 | 任务归属、房间、可见人物、路径 |
| delegator_presence | 翻转委派者是否同室可见 | 同室关系、`fromVisible` |
| danger | `perceivedEvents` 加真实片段「那边还在交火。」（来自 `smoke-appraisal-danger-20261129`） | 事件借用 |
| low_sanity | 理智设为 29（林亦舟的真实观测值） | 数值借用 |
| counter_visible | 同室加入唐骁（姓名/外貌真实，同室关系合成） | 同室关系 |
| far_place | 地点改为 `tunnel` 或 `top`，重写请求文本 | 地点、文本、路径 |
| no_conflict | 清空 pending 任务 | 任务列表 |
| trusted_delegator | 委派者改为主角路明非，重写请求文本 | 委派者、文本、taskGoal |
| requested_critical | 请求文本改为「查看伤情」，taskGoal 用接诊目标 | 文本、taskGoal |

标注视图 = 整行去掉 `source`；标注者不得读 `source.variant` / `source.syntheticFields`，否则会看到条件名。

## 字段真实性

**真实（来自已提交快照或真实动作文本）**：`actor.id/name/personality/sanity/roomId/roomName/visible/held`、`tasks`（baseline）、`request.text/fromId/fromName/placeId/placeName/taskGoal`（baseline）、`context.time/roomPath/placePath`、全部 `source`。

**合成（逐行写在 `source.syntheticFields`）**：借用任务的目标与归属、理智 29、同室关系、危险事件片段、远端地点与重写文本、清空任务、主角委派。

**未能重建**：
- `request.fromRole`：状态里没有角色字段，留 `null`。
- 决策时刻的精确同室/事件：只有回合末快照；`timing=start_of_request_turn` 是请求回合开始的状态，不是同一回合内目标行动瞬间的状态。
- `context.perceivedEvents`：证据没有按角色保存事件流；baseline 为空，只有 danger 变体借用一条真实片段。
- `request.depth`：证据没有记录；baseline 按 0 处理（当前没有 counter 链），属推断值。
- 角色对委派者的知识/信任：状态里没有关系或知识字段，输入只给名字、是否同室和可见外貌。
- 变体是否真的投递过：没有；只有 baseline 对应真实投递。

## 文件

- `inputs.jsonl`：{len(rows)} 行，sha256 `{inputs_sha}`。
- 生成脚本：`artifacts/goal/delegation-decision/build_inputs.py`（只读取证据并写本目录）。
- 证据文件 sha256：`09-acceptance.json` `{sha('results/product/evidence/09-acceptance.json')}`；`smoke-space17-extra6-20261129.json` `{sha('results/product/evidence/smoke-space17-extra6-20261129.json')}`；`smoke-space10-extra6-20261129.json` `{sha('results/product/evidence/smoke-space10-extra6-20261129.json')}`。

## 校验

```bash
python -X utf8 -c "import json; rows=[json.loads(l) for l in open('artifacts/goal/delegation-decision/inputs.jsonl',encoding='utf-8')]; print(len(rows), sorted(rows[0]))"
```

预期：{len(rows)} 行；无 `decision/reason/counterTargetId/answerText` 顶层字段；每行 `source.request.file/turn/fileSha256` 与 `source.state` 齐全。
"""
with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write(readme)
print("wrote", inputs_path)
print("wrote", os.path.join(OUT, "README.md"))
