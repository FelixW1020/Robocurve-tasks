#!/bin/bash
# push the task folder and the remote scripts to the instance
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "$SSH" /Users/felixwang1020/wt-salt22/tasks/salt-an-icy-walkway-with-a-hand-scoop/ yam-eval-launchable-5a3064:salt-an-icy-walkway-with-a-hand-scoop/
rsync -a -e "$SSH" /Users/felixwang1020/benchmark-tasks/notes/tools/salt22/salt-*.sh yam-eval-launchable-5a3064: 2>/dev/null
$SSH yam-eval-launchable-5a3064 'chmod +x ~/salt-*.sh 2>/dev/null; mkdir -p ~/salt22'
