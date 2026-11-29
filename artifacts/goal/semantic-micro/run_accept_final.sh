#!/usr/bin/env bash
# Final micro-only acceptance: 20 frozen inputs + 6 extra free-interaction inputs.
# Run from anywhere; paths are absolute inside the worktree.
set -u
ROOT=/d/others/Jity-semantic
FE=$ROOT/frontend
OUT1=$ROOT/results/product/evidence/smoke-micro-only-final-turns20-20261129.json
OUT2=$ROOT/results/product/evidence/smoke-micro-only-final-extra6-20261129.json
PROFILE=/tmp/jity-sem-accept-profile
BASE=http://127.0.0.1:3178
cd "$FE" || exit 2

run_turns() {
  local turns="$1" out="$2" log="$3" resume="${4:-}"
  node scripts/product-acceptance/accept-world-local.mjs \
    --base "$BASE" --query "semanticArm=micro-only" \
    --turns "$turns" --header-shim --allow-page-sha-mismatch --allow-unknown-page \
    --profile "$PROFILE" ${resume:+--resume} --out "$out" > "$log" 2>&1
}

status_of() {
  python - "$1" <<'PY'
import json,sys
try:
    d=json.load(open(sys.argv[1],encoding='utf-8'))
    print(d.get('status') or 'MISSING')
except Exception:
    print('MISSING')
PY
}

run_turns scripts/product-acceptance/turns-20.json "$OUT1" /tmp/accept20.log
st=$(status_of "$OUT1")
if [ "$st" = "MISSING" ] || [ "$st" = "IN_PROGRESS" ]; then
  run_turns scripts/product-acceptance/turns-20.json "$OUT1" /tmp/accept20-resume.log --resume
fi

run_turns scripts/product-acceptance/turns-extra-6.json "$OUT2" /tmp/accept-extra6.log
st2=$(status_of "$OUT2")
if [ "$st2" = "MISSING" ] || [ "$st2" = "IN_PROGRESS" ]; then
  run_turns scripts/product-acceptance/turns-extra-6.json "$OUT2" /tmp/accept-extra6-resume.log --resume
fi

python - "$OUT1" "$OUT2" <<'PY'
import json,sys
def row(path):
    try:
        d=json.load(open(path,encoding='utf-8'))
    except Exception as error:
        return {'file': path, 'status': 'MISSING', 'error': str(error)}
    models=d.get('models') or {}
    return {
        'file': path,
        'status': d.get('status'),
        'turns': len(d.get('turns') or []),
        'failures': d.get('failures') or [],
        'turnFailures': d.get('turnFailures') or [],
        'models': models,
        'semanticBlock': d.get('semanticBlock'),
        'microAssets': ((d.get('network') or {}).get('microAssets') or []),
        'refreshRestore': {k:(d.get('refreshRestore') or {}).get(k) for k in ('entriesBefore','entriesAfter','pageSaysRestored','ms')},
        'arm': {k:(d.get('arm') or {}).get(k) for k in ('semanticEngine','semanticArm','microOnly','taskJudge','targets','action')},
    }
summary={'runs':[row(p) for p in sys.argv[1:]]}
with open('/tmp/accept-final-summary.json','w',encoding='utf-8') as handle:
    json.dump(summary,handle,ensure_ascii=False,indent=1)
print(json.dumps(summary,ensure_ascii=False,indent=1))
PY
echo "EXIT-CODE $?"
