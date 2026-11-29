#!/usr/bin/env bash
# Detached wrapper: writes /tmp/accept-final.exit when the acceptance script finishes.
rm -f /tmp/accept-final.exit
bash /d/others/Jity-semantic/artifacts/goal/semantic-micro/run_accept_final.sh > /tmp/accept-final.log 2>&1
echo $? > /tmp/accept-final.exit
