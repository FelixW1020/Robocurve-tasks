#!/bin/bash
# sash-sync.sh: copy the task folder to ~/sash-task/ on the instance
H=yam-eval-launchable-5a3064
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o LogLevel=ERROR" /Users/felixwang1020/wt-sash/tasks/tilt-window-sash-back-in/ $H:sash-task/
