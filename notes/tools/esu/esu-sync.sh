#!/bin/bash
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache -e "ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR" /Users/felixwang1020/wt-esu/tasks/holster-an-electrosurgical-pencil/ yam-eval-launchable-5a3064:holster-an-electrosurgical-pencil/
