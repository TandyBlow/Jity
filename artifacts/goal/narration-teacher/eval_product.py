# -*- coding: utf-8 -*-
"""T24: baseline evaluation of the existing product narration GGUF on the
held-out harbor eval prompts. Reports free-text check passes and char F1
against the teacher targets."""
import argparse
import json
import time
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def wait_server(port):
    for _ in range(150):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(2)
    raise SystemExit('server not ready')


def generate(port, prompt):
    body = json.dumps({'messages': [{'role': 'user', 'content': prompt}],
                       'temperature': 0.2, 'max_tokens': 280}).encode('utf8')
    req = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode('utf8'))
    return (data.get('choices') or [{}])[0].get('message', {}).get('content', '').strip()


def char_f1(a, b):
    ca, cb = Counter(a), Counter(b)
    common = sum((ca & cb).values())
    if not common:
        return 0.0
    p = common / max(1, len(a))
    r = common / max(1, len(b))
    return 2 * p * r / (p + r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8124)
    args = ap.parse_args()
    wait_server(args.port)
    sys_path = HERE.parents[2] / 'artifacts/goal/narration-teacher'
    import sys
    sys.path.insert(0, str(sys_path))
    import check_freetext as cf
    points = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'synth-points.jsonl',
                                                                    encoding='utf8') if line.strip())}
    sft = [json.loads(line) for line in open(HERE / 'sft-teacher.jsonl', encoding='utf8') if line.strip()]
    evl = [r for r in sft if r['split'] == 'eval']
    out, scores = [], []
    for row in evl:
        text = generate(args.port, row['prompt'])
        problems = cf.check(points[row['id']], text)
        score = char_f1(text, row['target'])
        scores.append(score)
        out.append({'id': row['id'], 'text': text, 'chars': len(text), 'charF1': round(score, 3),
                    'problems': problems})
        print(row['id'], len(text), round(score, 3), len(problems), flush=True)
    (HERE / 'product-eval.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out), encoding='utf8')
    summary = {'items': len(out), 'checkPass': sum(1 for r in out if not r['problems']),
               'meanCharF1': round(sum(scores) / max(1, len(scores)), 3),
               'meanChars': round(sum(r['chars'] for r in out) / max(1, len(out)), 1)}
    (HERE / 'product-eval-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                                    encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
