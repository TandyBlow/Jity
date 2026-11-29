# Structured-action realization seed (T04)

A small, validated bridge between the semantic lane's `StructuredAction` and
natural NPC action text. Starts from the action structure, not from the
model's goal-shaped output (T03 shows 61/124 recorded actions copy task goals).

## Files

| file | purpose |
| --- | --- |
| `structures.jsonl` | 13 scenes/characters from `behavior-data.jsonl`; each row has actor/location/category/verb/object/target/task/purpose, the recorded baseline text, and 3 hand-written realizations. |
| `templates.json` | 27 templates over 10 `category/verb` keys; slots `{actor}`, `{object}`, `{target}`, `{location}`. |
| `validate_realizations.py` | Renders templates with slot preservation and checks every text: actor/object/target coverage, third person, length <=60, and the T03 guard (no 8 consecutive characters from any world task goal). |
| `summary.json` | Last validation numbers. |

## Result

- 39 hand realizations, 39 unique, 0 failures; length mean 19.9, max 26.
- 31 rendered template texts, 31 unique, 0 failures; best-match to the hand
  set 0.553 (templates are guard-clean but more mechanical).
- The 13 recorded baseline texts violate the 8-character guard in 12 cases;
  the seed set violates it in 0.

## Schema

```json
{"id":"ar01","source":"behavior-data:four","actor":"凯撒","actorId":"caesar",
 "location":"红方集结点","locationId":"red_rally","category":"communicate",
 "verb":"示意","object":"凯撒的庭院平面图","objectId":"caesar_map",
 "target":"唐骁","targetId":"tang","taskId":"task_caesar_bridge",
 "purpose":"<world task goal>","recorded":"<baseline text>",
 "recordedRole":"baseline-not-gold","realizations":["...","...","..."]}
```

## Use

- Merge `templates.json` into the `action=space` text layer; slot-preserving
  selection gives 2 guard-clean variants per structure.
- Treat `realizations` as references, not gold; they are single-annotator
  texts. Run `validate_realizations.py` on any newly generated text before it
  enters training.
- Scale: this is 13 structures in one world. The semantic lane should add
  structures from real turns and keep the same validator.

## Real-run corpus (T12)

`extract_real.py` scans 186 `evidence-*.json` files and extracts every
non-protagonist `task=action` record with its `value.structured` fields.

| metric | value |
| --- | --- |
| action rows / unique texts | 8,946 / **258** (97.12% duplicate) |
| unique texts per evidence file (median) | **3** |
| clean texts / with category | 251 / 166 |
| goal copy >=8 / starts with 让 / first person | 1 / 21 / 0 |

Files: `real-actions.jsonl` (unique, all), `real-actions-clean.jsonl` (251
filtered), `real-actions-structured.jsonl` (166 with a category). The real
corpus is a distribution-faithful, deduped view; it has no long tail. Pair it
with the hand seed above; more runs add duplicates, not diversity.

## Boundaries

Hand-written in one session; single world; no model training; the recorded
baseline may predate the current acceptance guard. `templateBestMatchMean`
0.553 is a style-gap indicator, not a quality score.
