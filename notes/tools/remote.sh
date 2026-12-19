#!/bin/bash
# Reach the simulator instance: remote.sh run '<command>' | put <local> <remote> | get <remote> <local>
# (Rebuilt 20 Nov 2026 after the scratch copy was lost; keep this durable copy.)
H=yam-eval-launchable-5a3064
SSH="ssh -T -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
case "$1" in
  run) shift; $SSH $H "bash -lc $(printf '%q' "$*")" ;;
  put) rsync -a -e "$SSH" "$2" "$H:$3" ;;
  get) rsync -a -e "$SSH" "$H:$2" "$3" ;;
  *) echo "usage: remote.sh run|put|get ..." >&2; exit 2 ;;
esac
