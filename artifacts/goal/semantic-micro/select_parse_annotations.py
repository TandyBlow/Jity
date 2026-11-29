#!/usr/bin/env python3
"""Stratified selection of 50 non-frozen real inputs for W2 parse annotation."""
import json
import re

SRC = "artifacts/goal/semantic-micro/real-inputs.v1.jsonl"
OUT = "artifacts/goal/semantic-micro/parse-annotations.v0.jsonl"

STRATA = [
    ("negation", re.compile(r"没有|没|不|未|别|无法")),
    ("condition", re.compile(r"如果|若|要是|的话|在[^，。]{1,8}(?:前|后)|等[^，。]{1,6}(?:再|后)")),
    ("intent-change", re.compile(r"本来|原打算|改为|于是|结果|只好|决定不|放弃|转而")),
    ("request", re.compile(r"请|让|帮|替我|代我")),
    ("sequence", re.compile(r"[，,]\s*(然后|接着|再|同时|并)")),
    ("long", re.compile(r".{40,}")),
]


def main() -> None:
    rows = [json.loads(line) for line in open(SRC, encoding="utf-8") if line.strip()]
    pool = [row for row in rows if not row.get("frozen")]
    picked, seen = [], set()
    per = 8
    for name, pattern in STRATA:
        count = 0
        for row in pool:
            if row["id"] in seen or not pattern.search(row["text"]):
                continue
            seen.add(row["id"])
            picked.append({"id": row["id"], "text": row["text"], "stratum": name,
                           "intent": "", "intentChange": "", "cause": "", "action": "",
                           "object": "", "interactor": "", "request": "", "negation": "",
                           "condition": "", "sequence": [], "locationChange": ""})
            count += 1
            if count >= per:
                break
    for row in pool:
        if len(picked) >= 50:
            break
        if row["id"] in seen:
            continue
        seen.add(row["id"])
        picked.append({"id": row["id"], "text": row["text"], "stratum": "plain",
                       "intent": "", "intentChange": "", "cause": "", "action": "",
                       "object": "", "interactor": "", "request": "", "negation": "",
                       "condition": "", "sequence": [], "locationChange": ""})
    with open(OUT, "w", encoding="utf-8") as handle:
        for row in picked:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"picked {len(picked)} -> {OUT}")
    for row in picked[:6]:
        print(row["stratum"], row["text"][:50])


if __name__ == "__main__":
    main()
