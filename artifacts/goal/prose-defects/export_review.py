# -*- coding: utf-8 -*-
"""Export T46 in the narration lane's review format: (facts, prose) -> accept /
reject, violated fact ids, problem type. Controlled and real rows share the
same fact ids."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-teacher'))
sys.path.insert(0, str(ROOT / 'artifacts/goal/narration-standalone'))
import renderer_dataset as rd
import check_natural as cn
import check_freetext as cf
cn.NAMES = cf.NAMES

CATEGORY = {
    'result_missing': '未结算动作',
    'wrong_actor': '归属错',
    'contradiction': '结果矛盾',
    'invented_name': '新增事实',
    'invented_number': '新增事实',
    'low_grounding': '无依据复述',
    'length': '长度不合格',
    'metadata': '元数据',
    'result_unbound': '未结算动作',
    'low_grounding_sentence': '无依据复述',
}
RESULT_TYPES = {'result_missing', 'wrong_actor', 'contradiction'}


def facts_of(point):
    out = []
    seen = Counter()
    for kind, text in rd.fragments(point):
        out.append({'id': f'{kind}-{seen[kind]}', 'kind': kind, 'text': text})
        seen[kind] += 1
    return out


def result_ids(point, text, defect_type=None):
    """Result fact ids the prose fails to bind, same rule as check_freetext."""
    import check_freetext as cf
    ids, rindex = [], 0
    sents = cf.sentences(text)
    for kind, frag in rd.fragments(point):
        if kind != 'result':
            continue
        fid = f'result-{rindex}'
        rindex += 1
        parsed = cn.parse_fragment_result(frag)
        if not parsed:
            continue
        cue = cn.CUE if parsed['outcome'] in ('没有成功', '无法完成', '失败', '只完成一部分', '部分成功') else None
        ok = any(parsed['actor'] in sent
                 and cf.ev.coverage(parsed['action'], cf.ev.bigrams(sent)) >= 0.35
                 and (not cue or cue.search(sent))
                 for sent in sents)
        if not ok:
            ids.append(fid)
    return ids


def export(rows_path, out_path):
    points = {r['id']: r for r in (json.loads(line) for line in open(
        ROOT / 'artifacts/goal/narration-teacher/synth-points.jsonl', encoding='utf8') if line.strip())}
    out = []
    for line in open(rows_path, encoding='utf8'):
        row = json.loads(line)
        point = points[row['pointId']]
        if row['label'] == 'ok':
            types, violated = [], []
        elif 'labels' in row:
            types = [CATEGORY[t] for t in row['labels']]
            violated = [fid for fid in result_ids(point, row['text'], None)] if 'result_unbound' in row['labels'] else []
            if 'violated' in row:
                violated = row['violated']
        else:
            types = [CATEGORY[row['defectType']]]
            violated = row.get('violated') or (result_ids(point, row['text'], row['defectType'])
                                                if row['defectType'] in RESULT_TYPES else [])
        out.append({'id': row['id'], 'pointId': row['pointId'],
                    'facts': facts_of(point), 'prose': row['text'],
                    'label': 'accept' if row['label'] == 'ok' else 'reject',
                    'types': types, 'violated': violated,
                    'defectType': row.get('defectType'), 'source': row['source']})
    (HERE / out_path).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out), encoding='utf8')
    return out


def main():
    controlled = export(HERE / 'rows.jsonl', 'review-pairs.jsonl')
    real = export(HERE / 'real-rows.jsonl', 'review-pairs-real.jsonl')
    summary = {}
    for name, rows in (('controlled', controlled), ('real', real)):
        summary[name] = {'rows': len(rows),
                         'accept': sum(1 for r in rows if r['label'] == 'accept'),
                         'reject': sum(1 for r in rows if r['label'] == 'reject'),
                         'hardNegatives': sum(1 for r in rows if r['defectType'] in ('wrong_actor', 'result_missing')),
                         'types': dict(Counter(t for r in rows for t in r['types'])),
                         'rejectWithoutViolatedId': sum(1 for r in rows if r['label'] == 'reject' and not r['violated'])}
    (HERE / 'review-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
