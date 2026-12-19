#!/bin/bash
# push the task folder and the remote scripts to the instance
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
B=pin-two-drilled-sheets-with-cleco-fasteners
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "$SSH" /Users/felixwang1020/wt-cleco/tasks/$B/ yam-eval-launchable-5a3064:$B/
rsync -a -e "$SSH" /Users/felixwang1020/benchmark-tasks/notes/tools/cleco/cleco-run.sh /Users/felixwang1020/benchmark-tasks/notes/tools/cleco/clecosum.py yam-eval-launchable-5a3064: 2>/dev/null
$SSH yam-eval-launchable-5a3064 'chmod +x ~/cleco-*.sh 2>/dev/null; mkdir -p ~/cleco'
