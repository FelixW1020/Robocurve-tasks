#!/bin/bash
# push the task folder to the instance
H=yam-eval-launchable-5a3064
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR" /Users/felixwang1020/wt-guard/tasks/fit-an-edge-guard-on-a-chefs-knife/ $H:fit-an-edge-guard-on-a-chefs-knife/
