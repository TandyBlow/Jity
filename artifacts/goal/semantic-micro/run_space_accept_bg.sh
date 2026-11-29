#!/usr/bin/env bash
rm -f /tmp/space-accept.exit
bash /d/others/Jity-semantic/artifacts/goal/semantic-micro/run_space_accept.sh > /tmp/space-accept.log 2>&1
echo $? > /tmp/space-accept.exit
