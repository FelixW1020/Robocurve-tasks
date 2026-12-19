#!/bin/bash
# salt-grip.sh <steps> <plan> <shut> [<shut> ...]: left-hand-only runs at several grip commands, one after another, no video
steps=$1; plan=$2; shift 2
for g in "$@"; do
  SALT_SHUT=$g SALT_PLAN="$plan" ~/salt-run.sh "g$g" A half --max-steps $steps --no-record
done
touch ~/salt22/grip.done
