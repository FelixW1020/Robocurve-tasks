#!/bin/bash
# push the task folder and the remote scripts to the instance
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "$SSH" /Users/felixwang1020/wt-cards/tasks/deal-playing-cards-off-a-deck/ yam-eval-launchable-5a3064:deal-playing-cards-off-a-deck/
rsync -a -e "$SSH" /Users/felixwang1020/benchmark-tasks/notes/tools/cards/cards-run.sh /Users/felixwang1020/benchmark-tasks/notes/tools/cards/cards-q.sh /Users/felixwang1020/benchmark-tasks/notes/tools/cards/cards-dream.sh /Users/felixwang1020/benchmark-tasks/notes/tools/cards/cards-q2.sh /Users/felixwang1020/benchmark-tasks/notes/tools/cards/cards-q3.sh /Users/felixwang1020/benchmark-tasks/notes/tools/cards/cardsum.py /Users/felixwang1020/benchmark-tasks/notes/tools/cards/cards-trace.py yam-eval-launchable-5a3064: 2>/dev/null
$SSH yam-eval-launchable-5a3064 'chmod +x ~/cards-*.sh 2>/dev/null; mkdir -p ~/cards'
