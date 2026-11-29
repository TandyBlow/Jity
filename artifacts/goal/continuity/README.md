# 连续叙事（T54 batch 1）

8 个会话 × 8 回合 = 64 行，带完整正文、已介绍/变化信息与跨回合衔接。助手撰写；程序
只校验结构与会话切分。

## 格式

`{"id","session","turn","action","facts":[],"prose","introduced":{places,people,items},"changed":{places,people,items},"links":[{kind,fromTurn,toTurn,note}]}`

- introduced：本会话首次出现的地点/人物/物品。
- changed：本回合状态发生变化的对象。
- links：callback / contrast / consequence，指向本会话更早回合，note 写明具体回扣。

## 计数与切分

64 行、8 会话、每会话 8 回合；links 73 条，56 行至少一条。按 session 哈希 40 train /
24 test（3 个会话留出）。

## 核验

- `pipeline/validate.py`：0 problems。
- 独立检查：turns 1–8 各 8 条；links 的 fromTurn/toTurn 均在 1..当前回合且 fromTurn 更早。
- 盲标抽样 24 行：introduced/changed/links 24/24 accept，无错误标签。评审对语义较宽松，
  仍需更严格的“漏标变化”检查。

## 缺口

单参考；introduced 是否真的“首次”只靠作者自检；未做跨会话检索评价。下一批补同会话
两个视角的正文与更长的 12 回会话。
