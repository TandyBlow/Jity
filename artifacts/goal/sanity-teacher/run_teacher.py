# -*- coding: utf-8 -*-
"""T22: bootstrap positive sanity labels with a local teacher.
Rebuilds the product sanity prompt from each T21 event (exact instruction text,
initial personality, active change, current sanity, turn input), runs a stronger
local instruct model, and checks the answer structurally. Teacher values are not
gold; the seed records product vs teacher side by side."""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVENTS = ROOT / 'artifacts/goal/sanity-recalc/events.jsonl'
EVIDENCE = ROOT / 'artifacts/goal/micro-workflow'
LLAMA = ROOT / '.local/llama-cpp/llama-cli.exe'
MODEL = ROOT / '.local/models/Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
WORK = ROOT / '.local/_t22_prompts'
INSTRUCTION = [
    '你是中文跑团游戏中的人物理智重算器。只输出 JSON，不要解释。',
    '下面这些人物在本轮发生了有效个性变化。请根据他们变化后的当前个性，重新给出 0-100 的整数理智值。',
    '规则：',
    '- 只为下面列出的人物输出；没有个性变化的人物不要输出。',
    '- 理智必须是 0 到 100 的整数；不要用小数、布尔或字符串。',
    '- 只依据变化后的个性和本轮已结算事实，不要新增任务、往事或心理原因。',
    '输出格式（尖括号里换成真实值；只为上面列出的人物各写一条）：',
    '{"sanity":[{"characterId":"<人物id>","value":<0-100 的新理智值>}]}',
]


def load_state(source):
    data = json.load(open(EVIDENCE / source, encoding='utf8'))
    return data


def build_prompt(event, state):
    turn = next((t for t in state.get('turns') or [] if t.get('id') == event['turnId']), None)
    time = (((turn or {}).get('snapshotAfterTurn') or {}).get('transport') or {}).get('state', {}).get('time', {})
    time_text = (time or {}).get('dateTime', '') if isinstance(time, dict) else ''
    initial = None
    transport = ((turn or {}).get('snapshotAfterTurn') or {}).get('transport') or {}
    chars = (transport.get('state') or {}).get('initial', {}).get('characters') or {}
    initial = chars.get(event['characterId']) or {}
    name = initial.get('name') or event['characterId']
    line = (f"- {name}（id={event['characterId']}）初始个性={initial.get('initialPersonality') or ''}；"
            f"有效个性变化=[{'；'.join(event['personality'])}]；当前理智={event['currentSanity']}")
    return '\n'.join([
        f"当前世界时间：{time_text}",
        f"本轮行动：{event.get('input') or '（无）'}",
        *INSTRUCTION[:-2],
        line,
        INSTRUCTION[-2],
        INSTRUCTION[-1],
    ])


def extract_json(text):
    idx = text.rfind('"sanity"')
    if idx < 0:
        return None
    start = text.rfind('{', 0, idx)
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except Exception:
                    return None
    return None


def run_one(prompt, prompt_file):
    prompt_file.write_text(prompt, encoding='utf8')
    proc = subprocess.run([str(LLAMA), '-m', str(MODEL), '-f', str(prompt_file), '-n', '96',
                           '--temp', '0', '--no-display-prompt', '-st'],
                          capture_output=True, text=True, encoding='utf8', errors='replace', timeout=600)
    return proc.stdout


def wait_server():
    import time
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
                       'temperature': 0, 'max_tokens': 96}).encode('utf8')
    req = urllib.request.Request('http://127.0.0.1:8123/v1/chat/completions', data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode('utf8'))
    return (data.get('choices') or [{}])[0].get('message', {}).get('content', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--server', action='store_true')
    args = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if args.server:
        wait_server()
    events = [json.loads(line) for line in open(EVENTS, encoding='utf8') if line.strip()]
    states = {}
    rows, seen = [], {}
    for ev in events:
        if ev['source'] not in states:
            states[ev['source']] = load_state(ev['source'])
        prompt = build_prompt(ev, states[ev['source']])
        if prompt in seen:
            seen[prompt]['eventIds'].append(ev['id'])
            continue
        seen[prompt] = {'eventIds': [ev['id']]}
        rows.append({'event': ev, 'prompt': prompt})
    if args.limit:
        rows = rows[:args.limit]
    print('unique prompts', len(rows), flush=True)
    out = open(HERE / 'teacher-raw.jsonl', 'w', encoding='utf8')
    parsed_ok = 0
    for i, row in enumerate(rows, 1):
        stdout = run_server(row['prompt']) if args.server else run_one(row['prompt'], WORK / ('p%d.txt' % i))
        payload = extract_json(stdout)
        value = None
        error = None
        if isinstance(payload, dict) and isinstance(payload.get('sanity'), list):
            for item in payload['sanity']:
                if isinstance(item, dict) and str(item.get('characterId')) == row['event']['characterId']:
                    value = item.get('value')
        if isinstance(value, int) and 0 <= value <= 100:
            parsed_ok += 1
        else:
            error = 'parse_or_value'
        rec = {'eventId': row['event']['id'], 'characterId': row['event']['characterId'],
               'currentSanity': row['event']['currentSanity'], 'productValue': row['event']['sanitySet'],
               'teacherValue': value, 'error': error, 'promptChars': len(row['prompt']),
               'rawTail': stdout[-200:]}
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        out.flush()
        print(i, rec['eventId'], rec['productValue'], '->', value, error or '', flush=True)
    out.close()
    print('parsed', parsed_ok, '/', len(rows))


if __name__ == '__main__':
    sys.exit(main())
