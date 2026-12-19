#!/bin/bash
# chain-wait.sh <out> [seconds]: wait until ~/chain/<out>/done exists (or the time is up), then print the log's tail
SSH="ssh -T -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
o=$1; t=${2:-540}
$SSH yam-eval-launchable-5a3064 "for i in \$(seq 1 $((t/5))); do [ -f ~/chain/$o/done ] && break; sleep 5; done; echo done: \$(cat ~/chain/$o/done 2>/dev/null); grep -E 'Traceback|Error|error:' ~/chain/$o/log.txt | head -5; grep '^step' ~/chain/$o/log.txt | tail -${3:-3} | cut -c1-900"
