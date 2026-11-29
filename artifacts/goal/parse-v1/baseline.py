#!/usr/bin/env python3
"""Coverage, field distribution and baselines for the 50-row parse annotation set.

Heuristic = regex + closed lexicon. Supervised = char 1-3 gram TF-IDF +
logistic regression, leave-one-out over the same 50 rows.
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V0 = ROOT / "artifacts/goal/semantic-micro/parse-annotations.v0.jsonl"
V1 = ROOT / "artifacts/goal/parse-v1/parse-annotations.v1.jsonl"
OUT = ROOT / "artifacts/goal/parse-v1/baseline-report.json"

FIELDS = ["intent", "intentChange", "cause", "action", "object", "interactor", "request",
          "negation", "condition", "sequence", "locationChange"]
PHENOMENA = {
    "negation": r"没有|没|不|未|别|无法|拒绝",
    "condition": r"如果|若|要是|的话|等[^，。]{1,6}(?:再|后)",
    "intent_change": r"本来|原打算|改为|于是|结果|只好|决定不|放弃|转而",
    "request": r"请|让|帮|替我|代我",
    "pronoun": r"她|他|它|自己|这样|那样|那边|这里|那里",
    "explicit_goal": r"想|为了|以便|好让|打算",
}
VERBS = sorted("""走进 走到 推开 打开 拿起 拿上 递给 拖到 拖开 拉下 掀开 插回 垫住 退回
穿过 上到 下来 起来 进去 出来 蹲下 站住 查看 翻看 检查 确认 打听 询问 搭话 攻击 休息 等待
估算 核对 刷卡 让出 拔剑 问话 戴好 戴上 穿好 记下 推到 蹲 站 走 去 进 收 数 看 读 翻 听 问
找 等""".split(), key=len, reverse=True)
NOUNS = sorted("""护目镜 镜片 演习背心 演习枪 识别带 红方控制方向 图书馆的传闻 旧笔记 校徽 书架
暗门 门缝 长椅 长桌 白旗 旗座 弹药箱 领用台 遮光帘 低窗软垫 铜钥匙 铁门钥匙 短讯机 故障短讯机
规则牌 演习规则牌 赛区路线图 赛区图 领用簿 器材领用簿 折叠梯 楼梯口 楼梯 栏杆 中央庭院 庭院
喷泉池 脚伤 脚步声 枪声 地面 墙根 脚印 擦痕 医护白线条款 地下检修通道 电池说明 退出者规定
时间 天色 资料 剑 水壶 器材 掩体 通道 盖子 伤势 控制区域 中立规则 伤员情况 剩余时间
联络请求 字迹 大门""".split(), key=len, reverse=True)
PEOPLE = sorted("诺诺 林亦舟 顾岚 芬格尔 路明非 执行部学生".split(), key=len, reverse=True)
LOCATIONS = {"中央庭院": "yard", "庭院": "yard", "钟楼门厅": "foyer", "器材棚": "shed",
             "东回廊": "east_arcade", "医护附楼": "annex", "二层平台": "landing",
             "西回廊": "west_arcade"}
CLAUSE = re.compile(r"[^，。；;！？!?]+")
LEAD = re.compile(r"^(然后|接着|再|先|并|又|顺便|随后)")
NEG_CHECK = re.compile(r"(?:确认|检查|看|听|查看|核对)[^，。]*(?:没有|有没有)")
NEG_Q = re.compile(r"有没有|能不能|是否|算不算|需不需要|写了什么|哪几样|哪些|多少|多久|怎么样")
NEG_TRUE = re.compile(r"不帮|别动|别去|不要|无法|拒绝")
COND = re.compile(r"如果|若|要是|的话")
CAUSE = re.compile(r"因为|由于|既然")
CHANGE = re.compile(r"本来|原打算|改为|于是|结果|只好|决定不|放弃|转而")
MOVE = re.compile(r"走进|走到|往|去|上到|退回|进|下来")
GENERIC_LOC = re.compile(r"(?:去|上到|退回|走进|往|进)([^，。；]{0,6}(?:平台|楼梯|门厅|庭院|室|楼|厅|廊|棚))")
NOUN_PATTERN = re.compile("|".join(map(re.escape, NOUNS)).replace("门", "门(?!厅)").replace("器材", "器材(?!棚)"))
ACTION_PATTERN = re.compile("|".join(map(re.escape, VERBS)).replace("去", "(?<!想)去").replace("走", "(?<!能)走")
                               .replace("进", "进(?!门)"))
VERB_CANON = {"问": "询问"}


def load(path):
    return [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]


def clauses(text):
    return [c.strip() for c in CLAUSE.findall(text) if c.strip()]


def split_set(value):
    return {part.strip() for part in value.split(";") if part.strip()} if value else set()


def extract_actions(text):
    found = list(dict.fromkeys(VERB_CANON.get(m.group(0), m.group(0)) for m in ACTION_PATTERN.finditer(text)))
    return "; ".join(found)


def extract_objects(text):
    found = list(dict.fromkeys(m.group(0) for m in NOUN_PATTERN.finditer(text)))
    return "; ".join(found)


def extract_people(text):
    found = list(dict.fromkeys(m.group(0) for m in re.finditer("|".join(map(re.escape, PEOPLE)), text)))
    if found == ["诺诺"] and re.search(r"诺诺的[^，。]*短讯机", text):
        return "诺诺（持有者）"
    return "; ".join(found)


def extract_request(text):
    match = re.search(r"(?:问(?!话)|打听|请(?!求)|让(?!出))([^，。；;！？?]+)", text)
    return match.group(1).strip() if match else ""


def extract_negation(text):
    if re.search(r"两边都不帮|不帮任何", text):
        return True
    if NEG_CHECK.search(text) or NEG_Q.search(text):
        return False
    return bool(NEG_TRUE.search(text))


def extract_location(text):
    for name, location_id in sorted(LOCATIONS.items(), key=lambda item: -len(item[0])):
        if re.search(r"(?:往|走进|走到|上到|去|退回|进)" + re.escape(name), text):
            return location_id
    match = GENERIC_LOC.search(text)
    if match:
        return match.group(1)
    present = [name for name in LOCATIONS if name in text]
    if MOVE.search(text) and present:
        return LOCATIONS[present[0]]
    return "none"


def extract(text):
    return {
        "action": extract_actions(text),
        "object": extract_objects(text),
        "interactor": extract_people(text),
        "request": extract_request(text),
        "negation": extract_negation(text),
        "condition": COND.search(text).group(0) if COND.search(text) else "",
        "cause": CAUSE.search(text).group(0) if CAUSE.search(text) else "",
        "intentChange": "switch" if CHANGE.search(text) else "none",
        "sequence": [LEAD.sub("", clause) for clause in clauses(text)],
        "locationChange": extract_location(text),
    }


def jaccard(pred, gold):
    a, b = set(pred), set(gold)
    return len(a & b) / len(a | b) if a | b else 1.0


def loo_predict(texts, labels):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    preds = []
    for index in range(len(texts)):
        train_text = [text for j, text in enumerate(texts) if j != index]
        train_label = [label for j, label in enumerate(labels) if j != index]
        if len(set(train_label)) == 1:
            preds.append(train_label[0])
            continue
        vector = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), min_df=1, sublinear_tf=True)
        matrix = vector.fit_transform(train_text)
        model = LogisticRegression(max_iter=1000, class_weight="balanced")
        model.fit(matrix, train_label)
        preds.append(model.predict(vector.transform([texts[index]]))[0])
    return preds


def main():
    v0, v1 = load(V0), load(V1)
    assert len(v0) == len(v1) == 50
    assert all(row["labeled"] for row in v1)
    assert [row["id"] for row in v0] == [row["id"] for row in v1]
    assert all(a["text"] == b["text"] and a["stratum"] == b["stratum"] for a, b in zip(v0, v1))

    per_stratum = defaultdict(lambda: [0, 0])
    for row in v0:
        per_stratum[row["stratum"]][1] += 1
        if row.get("labeled"):
            per_stratum[row["stratum"]][0] += 1
    coverage_before = {"labeled": sum(bool(row.get("labeled")) for row in v0), "total": len(v0),
                       "per_stratum": {name: f"{hit}/{total}" for name, (hit, total) in per_stratum.items()}}
    fields_missing = {field: sum(row[field] in ("", [], False, None) for row in v0) for field in FIELDS}
    phenom = {}
    for name, pattern in PHENOMENA.items():
        ids = [row["id"] for row in v1 if re.search(pattern, row["text"])]
        labeled = [i for i in ids if next(r for r in v0 if r["id"] == i).get("labeled")]
        phenom[name] = {"rows": len(ids), "labeled_before": len(labeled)}
    compound_ids = [row["id"] for row in v1 if len(row["sequence"]) >= 2]
    phenom["compound"] = {"rows": len(compound_ids),
                          "labeled_before": sum(1 for i in compound_ids
                                                if next(r for r in v0 if r["id"] == i).get("labeled"))}
    nonempty_after = {field: sum(row[field] not in ("", [], False, None) for row in v1) for field in FIELDS}
    nonempty_after["locationChange"] = sum(row["locationChange"] != "none" for row in v1)
    nonempty_after["intentChange"] = sum(row["intentChange"] != "none" for row in v1)
    nonempty_after["negation"] = sum(bool(row["negation"]) for row in v1)

    preds = {row["id"]: extract(row["text"]) for row in v1}
    set_fields = {"action", "object", "interactor", "request"}
    exact = {}
    for field in FIELDS:
        if field == "intent":
            continue
        hits = 0
        for row in v1:
            pred, gold = preds[row["id"]][field], row[field]
            if field in set_fields:
                hits += split_set(pred) == split_set(gold)
            elif field == "negation":
                hits += bool(pred) == bool(gold)
            else:
                hits += pred == gold
        exact[field] = f"{hits}/50"
    seq_jaccard = sum(jaccard(preds[row["id"]]["sequence"], row["sequence"]) for row in v1) / len(v1)
    seq_exact = sum(preds[row["id"]]["sequence"] == row["sequence"] for row in v1)

    texts = [row["text"] for row in v1]
    targets = {
        "compound": [len(row["sequence"]) >= 2 for row in v1],
        "has_interactor": [bool(row["interactor"]) for row in v1],
        "has_request": [bool(row["request"]) for row in v1],
        "has_location": [row["locationChange"] != "none" for row in v1],
        "has_negation": [bool(row["negation"]) for row in v1],
    }
    supervised = {}
    for name, labels in targets.items():
        pred = loo_predict(texts, labels)
        majority = Counter(labels).most_common(1)[0][1] / len(labels)
        supervised[name] = {"loo_accuracy": round(sum(p == g for p, g in zip(pred, labels)) / len(labels), 3),
                            "majority": round(majority, 3),
                            "positives": sum(labels)}
        if name == "compound":
            heuristic = [len(preds[row["id"]]["sequence"]) >= 2 for row in v1]
            supervised[name]["heuristic_accuracy"] = round(
                sum(p == g for p, g in zip(heuristic, labels)) / len(labels), 3)
        if name == "has_interactor":
            heuristic = [bool(preds[row["id"]]["interactor"]) for row in v1]
            supervised[name]["heuristic_accuracy"] = round(
                sum(p == g for p, g in zip(heuristic, labels)) / len(labels), 3)
        if name == "has_request":
            heuristic = [bool(preds[row["id"]]["request"]) for row in v1]
            supervised[name]["heuristic_accuracy"] = round(
                sum(p == g for p, g in zip(heuristic, labels)) / len(labels), 3)
        if name == "has_location":
            heuristic = [preds[row["id"]]["locationChange"] != "none" for row in v1]
            supervised[name]["heuristic_accuracy"] = round(
                sum(p == g for p, g in zip(heuristic, labels)) / len(labels), 3)
        if name == "has_negation":
            heuristic = [bool(preds[row["id"]]["negation"]) for row in v1]
            supervised[name]["heuristic_accuracy"] = round(
                sum(p == g for p, g in zip(heuristic, labels)) / len(labels), 3)

    result = {
        "coverage_before": coverage_before,
        "v0_fields_missing": fields_missing,
        "phenomena_in_50": phenom,
        "nonempty_after": nonempty_after,
        "heuristic_exact_match": exact,
        "sequence_exact": f"{seq_exact}/50",
        "sequence_mean_jaccard": round(seq_jaccard, 3),
        "supervised_loo": supervised,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
