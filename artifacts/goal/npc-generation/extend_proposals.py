# -*- coding: utf-8 -*-
"""Extend runtime-proposals to all captured inputs: reuse identical states, add new ones."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from author_real import BATCH  # noqa: E402
from build_seed import build_rows, proposal_issues, world_goals, world_names  # noqa: E402


def canon(row):
    return json.dumps({k: v for k, v in row.items() if k not in ('id', 'source', 'sourceTurn')},
                      ensure_ascii=False, sort_keys=True)


def main():
    world, _ = build_rows()
    goals, names = world_goals(world), world_names(world)
    inputs = [json.loads(l) for l in (HERE/'runtime-inputs.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    existing = [json.loads(l) for l in (HERE/'runtime-proposals.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    existing_by_id = {row['id']: row for row in existing}
    canon_to_proposals = {}
    for row in existing:
        canon_to_proposals[canon(row['input'])] = row['proposals']
    rows, problems, reused = [], [], 0
    for raw in inputs:
        rid = raw['id']
        if rid in existing_by_id:
            rows.append(existing_by_id[rid])
            continue
        if rid in BATCH:
            row = {'id': rid, 'input': raw, 'proposals': []}
            for text, verb, category, ids, stage, rationale in BATCH[rid]:
                proposal = {'text': text, 'verb': verb, 'category': category, **ids, 'planStage': stage, 'rationale': rationale}
                row['proposals'].append(proposal)
                problems.extend((rid, issue) for issue in proposal_issues(world, row, proposal, goals, names))
            rows.append(row)
            continue
        match = canon_to_proposals.get(canon(raw))
        if match is not None:
            rows.append({'id': rid, 'input': raw, 'proposals': [dict(p) for p in match]})
            reused += 1
            continue
        problems.append((rid, 'missing proposals'))
    (HERE/'runtime-proposals.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf-8')
    print(json.dumps({'rows': len(rows), 'proposals': sum(len(r['proposals']) for r in rows),
                      'reused': reused, 'problems': problems}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
