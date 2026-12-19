#!/bin/bash
# push the task folder and the remote scripts to the instance
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
D=/Users/felixwang1020/benchmark-tasks/notes/tools/drone
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "$SSH" /Users/felixwang1020/wt-drone/tasks/calibrate-a-drones-compass-by-turning-it/ yam-eval-launchable-5a3064:calibrate-a-drones-compass-by-turning-it/
rsync -a -e "$SSH" $D/drone-run.sh $D/drone-q.sh $D/drone-dream.sh $D/dronesum.py yam-eval-launchable-5a3064: 2>/dev/null
$SSH yam-eval-launchable-5a3064 'chmod +x ~/drone-*.sh 2>/dev/null; mkdir -p ~/drone'
