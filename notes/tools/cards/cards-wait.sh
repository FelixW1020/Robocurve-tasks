#!/bin/bash
# cards-wait.sh <secs> <run> [run...]: wait until every run has its done file (or the time is up), then summarise each
SSH="ssh -T -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
secs=$1; shift
$SSH yam-eval-launchable-5a3064 "t=0; while [ \$t -lt $secs ]; do ok=1; for r in $*; do [ -f ~/cards/\$r/done ] || ok=0; done; [ \$ok = 1 ] && break; sleep 5; t=\$((t+5)); done; for r in $*; do echo \"== \$r done: \$(cat ~/cards/\$r/done 2>/dev/null)\"; done"
