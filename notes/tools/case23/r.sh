#!/bin/bash
# r.sh '<remote command>': run a command on the instance
exec ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR yam-eval-launchable-5a3064 "$@"
