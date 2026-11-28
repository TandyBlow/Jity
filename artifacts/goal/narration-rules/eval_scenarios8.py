# -*- coding: utf-8 -*-
"""N39: rubric evaluation of the eight-scenario texts, rules arm vs 1.7B arm.
Per settlement result: actor + action coverage + outcome cue. Per fact:
bigram coverage and negation preservation. Plus invented numbers and repeats."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTCOMES = {'没有成功': '却没有成功', '只完成一部分': '只完成了一部分', '部分成功': '只完成了一部分',
            '无法完成': '没能完成', '失败': '失败了'}
CH_NUM = re.compile(r'[0-9]+|[两三四五六七八九十百千万]')


def grams(text):
    chars = re.sub(r'[^一-鿿]', '', text)
    return {chars[i:i + 2] for i in range(len(chars) - 1)}


def sentences(text):
    return [s for s in re.split(r'[。]', text) if s.strip()]


def facts_of(turn):
    prod = turn.get('product') or {}
    out = []
    for p in prod.get('pointPrompts') or []:
        text = p.get('prompt') or ''
        if '事实：\n' not in text:
            continue
        part = text.split('事实：\n')[-1].split('\n正文：')[0]
        for s in re.split(r'[。；]', part):
            s = s.strip()
            if len(s) >= 6 and not s.startswith('玩家这回合') and not s.startswith('时间到了') and '本组结算结果' not in s:
                out.append(s)
    return out


def results_of(turn):
    snap = turn.get('snapshotAfterTurn') or {}
    ni = snap.get('narrationInputs') or {}
    rows = []
    for entry in ni.values():
        for part in (entry.get('resultsText') or '').split('；'):
            part = part.strip()
            m = re.match(r'^([^：:]{1,8})[：:](.+)$', part)
            if not m:
                continue
            actor, body = m.group(1).strip(), m.group(2).strip()
            outcome = next((k for k in OUTCOMES if k in body), None)
            action = re.sub(r'[（(][^）)]*[）)]', '', body).strip()
            rows.append({'actor': actor, 'action': action, 'outcome': outcome})
    return rows


def best_sentence(fact, sents):
    fg = grams(fact)
    best, score = '', 0.0
    for s in sents:
        sg = grams(s)
        if not fg:
            continue
        v = len(fg & sg) / len(fg)
        if v > score:
            best, score = s, v
    return best, score


def evaluate(turn):
    text = turn.get('text') or ''
    sents = sentences(text)
    facts = turn.get('__facts') or facts_of(turn)
    results = turn.get('__results') or results_of(turn)
    stat = {'results': len(results), 'bound': 0, 'outcomeOk': 0, 'outcomeNeed': 0,
            'facts': len(facts), 'factCov': 0.0, 'negFacts': 0, 'negKept': 0,
            'invented': [], 'sentences': len(sents), 'dup': 0}
    for r in results:
        joined = r['actor'] + r['action']
        s, score = best_sentence(joined, sents)
        if r['actor'] in text and score >= 0.35:
            stat['bound'] += 1
        if r['outcome']:
            stat['outcomeNeed'] += 1
            if OUTCOMES[r['outcome']] in text:
                stat['outcomeOk'] += 1
    for f in facts:
        s, score = best_sentence(f, sents)
        stat['factCov'] += score
        if re.search(r'[没有不未]', f) and any(ch in f for ch in '没有不未'):
            stat['negFacts'] += 1
            if score >= 0.35 and re.search(r'[没有不未]', s):
                stat['negKept'] += 1
    fact_text = '；'.join(facts + [r['action'] for r in results])
    scan = re.sub(r'时间到了[^。]*。', '', text)
    for m in CH_NUM.finditer(scan):
        tok = m.group(0)
        if tok.isdigit() or len(tok) == 1:
            if tok not in fact_text:
                stat['invented'].append(tok)
    from collections import Counter
    cc = Counter(sents)
    stat['dup'] = sum(v - 1 for v in cc.values() if v > 1)
    if stat['facts']:
        stat['factCov'] /= stat['facts']
    return stat


def main():
    arms = {'rules': 'n27-scenarios8-fixed.json', '17b': 'n27-scenarios8-17b.json'}
    rule_ev = json.load(open(HERE / arms['rules'], encoding='utf8'))
    facts_by_id = {t['id']: facts_of(t) for t in rule_ev['turns']}
    results_by_id = {t['id']: results_of(t) for t in rule_ev['turns']}
    rows = {}
    for arm, name in arms.items():
        d = json.load(open(HERE / name, encoding='utf8'))
        stats = []
        for t in d['turns']:
            merged = dict(t)
            merged['__facts'] = facts_by_id[t['id']]
            merged['__results'] = results_by_id[t['id']]
            stats.append(evaluate(merged))
        rows[arm] = stats
    for arm, stats in rows.items():
        results = sum(s['results'] for s in stats)
        bound = sum(s['bound'] for s in stats)
        need = sum(s['outcomeNeed'] for s in stats)
        ok = sum(s['outcomeOk'] for s in stats)
        facts = sum(s['facts'] for s in stats)
        cov = sum(s['factCov'] * s['facts'] for s in stats) / max(1, facts)
        negf = sum(s['negFacts'] for s in stats)
        negk = sum(s['negKept'] for s in stats)
        inv = sum(len(s['invented']) for s in stats)
        dup = sum(s['dup'] for s in stats)
        print(json.dumps({'arm': arm, 'results': results, 'resultBound': round(bound / max(1, results), 3),
                          'outcomeCue': round(ok / max(1, need), 3), 'outcomeNeed': need,
                          'factCoverage': round(cov, 3), 'negationFacts': negf,
                          'negationKept': round(negk / max(1, negf), 3),
                          'inventedNumbers': inv, 'duplicateSentences': dup}, ensure_ascii=False))
        for s, t in zip(stats, json.load(open(HERE / arms[arm], encoding='utf8'))['turns']):
            print('  ', t['id'], 'bound', f"{s['bound']}/{s['results']}", 'cov', round(s['factCov'], 2),
                  'neg', f"{s['negKept']}/{s['negFacts']}", 'inv', s['invented'][:4], 'dup', s['dup'])


if __name__ == '__main__':
    main()
