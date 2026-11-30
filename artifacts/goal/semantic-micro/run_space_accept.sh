#!/usr/bin/env bash
# action=space arm: 20 frozen inputs + frozen 8 scenarios, micro-only page.
set -u
ROOT=/d/others/Jity-semantic
FE=$ROOT/frontend
OUT1=$ROOT/results/product/evidence/smoke-space-turns20-20261129.json
OUT2=$ROOT/results/product/evidence/smoke-space-frozen8-20261129.json
PROFILE=/tmp/jity-sem-space-profile
BASE=http://127.0.0.1:3178
cd "$FE" || exit 2

run() {
  local turns="$1" out="$2" log="$3"
  node scripts/product-acceptance/accept-world-local.mjs \
    --base "$BASE" --query "semanticArm=micro-only&action=space" \
    --turns "$turns" --header-shim --allow-page-sha-mismatch --allow-unknown-page \
    --profile "$PROFILE" --out "$out" > "$log" 2>&1
}

run scripts/product-acceptance/turns-20.json "$OUT1" /tmp/space20.log
run ../artifacts/goal/semantic-micro/turns-frozen-8.json "$OUT2" /tmp/space8.log

python - "$OUT1" "$OUT2" <<'PY'
import json, sys
def row(path):
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception as error:
        return {'file': path, 'status': 'MISSING', 'error': str(error)}
    return {
        'file': path, 'status': d.get('status'), 'turns': len(d.get('turns') or []),
        'failures': d.get('failures') or [], 'turnFailures': d.get('turnFailures') or [],
        'arm': {k: (d.get('arm') or {}).get(k) for k in ('semanticEngine', 'action', 'microOnly')},
        'semanticBlock': d.get('semanticBlock'),
        'models': d.get('models'),
    }
print(json.dumps({'runs': [row(p) for p in sys.argv[1:]]}, ensure_ascii=False, indent=1))
PY
echo "EXIT $?"
