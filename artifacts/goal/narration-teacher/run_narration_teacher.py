# -*- coding: utf-8 -*-
"""T23: teacher narration for the program-constructed harbor points.
The prompt lists the action, every settlement result and the facts. Output is
one paragraph; check_freetext.py verifies it afterwards."""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SA = ROOT / 'artifacts/goal/narration-standalone'
sys.path.insert(0, str(SA))

import renderer_dataset as rd

LLAMA = ROOT / '.local/llama-cpp/llama-cli.exe'
MODEL = ROOT / '.local/models/Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
WORK = ROOT / '.local/_t23_prompts'


def build_prompt(point):
    frags = rd.fragments(point)
    action = [t for k, t in frags if k == 'action']
    results = [t for k, t in frags if k == 'result']
    facts = [t for k, t in frags if k == 'fact']
    lines = [
        '你是中文跑团游戏的叙事者。根据下面这回合的行动与结算片段，写一段 80-200 字的中文正文。',
        '要求：',
        '- 每条结算都要写到，并保留结算里的角色名和动作词（例如“周砚查看闸门”）。',
        '- 失败写成“却没有成功”，部分完成写成“只完成了一部分”，不要改成别的意思。',
        '- 不要添加片段之外的人名、数字、环境、心理活动或对话；不要解释，不要列条目。',
        '- 不要写“仿佛”“似乎”这类联想或补充景物。',
        '行动：' + ('；'.join(action) if action else '（无）'),
        '结算：',
        *['- ' + t for t in results],
        '事实：',
        *['- ' + t for t in facts],
        '正文：',
    ]
    return '\n'.join(lines)


def extract(text):
    for marker in ('正文：', '正文:'):
        idx = text.rfind(marker)
        if idx >= 0:
            body = text[idx + len(marker):].strip()
            for stop in ('[ Prompt:', 'Exiting...', 'llama_'):
                if stop in body:
                    body = body.split(stop)[0].strip()
            return body.strip()
    return ''


def wait_server():
    for _ in range(150):
        try:
            with urllib.request.urlopen('http://127.0.0.1:8123/health', timeout=5) as resp:
                if resp.status == 200:
                    return
        except Exception:
            pass
        time.sleep(2)
    raise SystemExit('server not ready')


def run_server(prompt):
    body = json.dumps({'messages': [{'role': 'user', 'content': prompt}],
                       'temperature': 0.2, 'max_tokens': 280}).encode('utf8')
    req = urllib.request.Request('http://127.0.0.1:8123/v1/chat/completions', data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode('utf8'))
    return (data.get('choices') or [{}])[0].get('message', {}).get('content', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--server', action='store_true')
    ap.add_argument('--fresh', action='store_true')
    ap.add_argument('--only', default='')
    ap.add_argument('--out', default='teacher-samples.jsonl')
    args = ap.parse_args()
    if args.server:
        wait_server()
    WORK.mkdir(parents=True, exist_ok=True)
    points = [json.loads(line) for line in open(HERE / 'synth-points.jsonl', encoding='utf8') if line.strip()]
    if args.only:
        want = set(args.only.split(','))
        points = [p for p in points if p['id'] in want]
    points = points[args.start:]
    if args.limit:
        points = points[:args.limit]
    out = open(HERE / args.out, 'w' if args.fresh else 'a', encoding='utf8')
    for i, point in enumerate(points, 1):
        prompt = build_prompt(point)
        pf = WORK / ('n%d.txt' % (args.start + i))
        pf.write_text(prompt, encoding='utf8')
        if args.server:
            text = run_server(prompt).strip()
        else:
            proc = subprocess.run([str(LLAMA), '-m', str(MODEL), '-f', str(pf), '-n', '280',
                                   '--temp', '0.4', '--no-display-prompt', '-st'],
                                  capture_output=True, text=True, encoding='utf8', errors='replace', timeout=900)
            text = extract(proc.stdout)
        out.write(json.dumps({'pointId': point['id'], 'text': text, 'chars': len(text)}, ensure_ascii=False) + '\n')
        out.flush()
        print(i, point['id'], len(text), flush=True)
    out.close()


if __name__ == '__main__':
    sys.exit(main())
