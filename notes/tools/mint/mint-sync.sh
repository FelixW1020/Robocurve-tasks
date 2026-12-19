#!/bin/bash
# push the task folder and the remote scripts to the instance
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "$SSH" /Users/felixwang1020/wt-mint/tasks/shake-two-mints-out-of-a-flip-top-box/ yam-eval-launchable-5a3064:shake-two-mints-out-of-a-flip-top-box/
rsync -a -e "$SSH" /Users/felixwang1020/benchmark-tasks/notes/tools/mint/mint-run.sh /Users/felixwang1020/benchmark-tasks/notes/tools/mint/mint-q.sh /Users/felixwang1020/benchmark-tasks/notes/tools/mint/mint-dream.sh /Users/felixwang1020/benchmark-tasks/notes/tools/mint/mintsum.py yam-eval-launchable-5a3064: 2>/dev/null
$SSH yam-eval-launchable-5a3064 'chmod +x ~/mint-*.sh 2>/dev/null; mkdir -p ~/mint'
