#!/bin/bash
# salt-probe.sh <tag> <steps> <plan> [<tag> <steps> <plan> ...]: left-hand-only runs with the given plans, one after another, no video
while [ $# -ge 3 ]; do
  SALT_PLAN="$3" ~/salt-run.sh "$1" A half --max-steps "$2" --no-record
  shift 3
done
touch ~/salt22/probe.done
