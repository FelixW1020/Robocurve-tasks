#!/bin/bash
# push the task folder and the tools to the instance
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "$SSH" /Users/felixwang1020/wt-ball/tasks/find-the-dead-tennis-balls-by-their-bounce/ yam-eval-launchable-5a3064:find-the-dead-tennis-balls-by-their-bounce/
rsync -a -e "$SSH" /private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/ball/remote/ yam-eval-launchable-5a3064:ball-tools/
