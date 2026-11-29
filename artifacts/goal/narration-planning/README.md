# 篇章规划（T49 batch 1+2）

30 个会话 × 8 回合 = 240 行（首批 10 会话 + 追加 20 会话）。每回合给出完整事实单位、
选中单位、事件顺序、段落划分、句子职责、叙事焦点与详略。标签由助手撰写，不是程序规则。

## 格式

`{"id","session","turn","action","units":[...],"selected":[...],"order":[...],"paragraphs":[[...]],"functions":[{id,function}],"focus":{type,target},"detail":[{id,level}]}`

- `order` 是 `selected` 的排列；`paragraphs` 是 `order` 的连续非空分组。
- `functions`：action / reaction / discovery / closure，覆盖每个选中单位。
- `detail`：brief / normal / detailed，覆盖每个选中单位。

## 计数与切分

240 行、30 会话、每会话 8 回合；按 session 分组 184 train / 56 test（7 个会话留出）。
追加批 focus：result 55 / item 48 / npc 24 / environment 17 / relationship 10 / time 6；
detail：brief 243 / normal 436 / detailed 161。

## 核验

- `pipeline/validate.py`：0 problems。
- 独立检查：order 是 selected 的排列；paragraphs 展平等于 order；functions/detail 与
  selected 一一对应；每会话 8 回合；0 problems。

## 缺口

盲标抽样 20 回合：selected 平均 Jaccard 0.769；order exact 5/20、paragraphs exact
4/20。选择较稳定，顺序与分段主观性更强，必须补第二参考。

只有 10 个会话；焦点类型与详略分布未做配额。下一批扩到 30 会话并补“同一回合多种
合理分组”的第二参考。
