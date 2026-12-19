#!/bin/bash
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR" /Users/felixwang1020/wt-timer/tasks/set-a-wind-up-kitchen-timer/ yam-eval-launchable-5a3064:set-a-wind-up-kitchen-timer/
