#!/bin/bash
# push the task folder and the remote scripts to the instance
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
D=/Users/felixwang1020/benchmark-tasks/notes/tools/chain
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "$SSH" /Users/felixwang1020/wt-chain/tasks/fasten-and-release-a-door-security-chain/ yam-eval-launchable-5a3064:fasten-and-release-a-door-security-chain/
rsync -a -e "$SSH" $D/chain-run.sh $D/chain-dream.sh $D/chain-q.sh $D/chainsum.py $D/chainfeel.py yam-eval-launchable-5a3064: 2>/dev/null
$SSH yam-eval-launchable-5a3064 'chmod +x ~/chain-*.sh 2>/dev/null; mkdir -p ~/chain'
