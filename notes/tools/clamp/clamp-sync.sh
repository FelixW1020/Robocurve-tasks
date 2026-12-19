#!/bin/bash
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR" /Users/felixwang1020/wt-clamp/tasks/reassemble-a-sanitary-tri-clamp-joint/ yam-eval-launchable-5a3064:reassemble-a-sanitary-tri-clamp-joint/
