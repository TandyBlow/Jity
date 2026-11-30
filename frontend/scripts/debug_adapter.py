# -*- coding: utf-8 -*-
"""Debug: does a fresh process load the results-SFT adapter and keep the trained behavior?"""
import json
import os
import sys
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = os.environ['MODEL']
ADAPTER = 'results-sft-out'
data = [json.loads(line) for line in Path('pilot.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
rows = {row['id']: row for row in data}
print('adapter files:', sorted(os.listdir(ADAPTER)))
tok = AutoTokenizer.from_pretrained(BASE, local_files_only=True)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
model = AutoModelForCausalLM.from_pretrained(BASE, torch_dtype=torch.bfloat16, local_files_only=True)
model = PeftModel.from_pretrained(model, ADAPTER)
model.eval()
for pid in ('rsft-dr-uo-04', 'rsft-dr-uo-01'):
    prefix = tok.apply_chat_template([{'role': 'user', 'content': rows[pid]['prompt']}],
                                     tokenize=False, add_generation_prompt=True)
    inputs = tok(prefix, return_tensors='pt', truncation=True, max_length=3896, add_special_tokens=False)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=320, do_sample=False, pad_token_id=tok.pad_token_id)
    text = tok.decode(out[0][inputs['input_ids'].shape[1]:], skip_special_tokens=True)
    print(pid, 'OUT:', repr(text[:220]))
