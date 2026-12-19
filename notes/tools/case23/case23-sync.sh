#!/bin/bash
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
$SSH yam-eval-launchable-5a3064 'mkdir -p ~/case23/task'
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "$SSH" /Users/felixwang1020/wt-case23/tasks/put-a-loose-deck-of-cards-back-in-its-tuck-box/ yam-eval-launchable-5a3064:case23/task/
rsync -a -e "$SSH" /Users/felixwang1020/benchmark-tasks/notes/tools/case23/case23-run.sh /Users/felixwang1020/benchmark-tasks/notes/tools/case23/case23-sum.py yam-eval-launchable-5a3064: 2>/dev/null
$SSH yam-eval-launchable-5a3064 'chmod +x ~/case23-*.sh 2>/dev/null; true'
