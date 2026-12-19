#!/bin/bash
# chain-peek.sh <run> [wait seconds] [first line] [last line]: short lines from a running demo's log
SSH="ssh -T -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
$SSH yam-eval-launchable-5a3064 "for i in \$(seq 1 $(( ${2:-0} / 10 ))); do [ -f ~/chain/$1/done ] && break; sleep 10; done; echo done: \$(cat ~/chain/$1/done 2>/dev/null); grep '^step' ~/chain/$1/log.txt | awk 'NR>=${3:-1} && NR<=${4:-9999}' | python3 -c '
import sys,re
for l in sys.stdin:
    m=re.match(r\"step (\d+) (\S+(?: \S+)?) score ([\d.]+)\",l); p=re.search(r\"door_deg.: ([-\d.]+).*plate_mm.: \[([^\]]+)\], .tilt_deg.: ([\d.]+), .holder_mm.: \[([^\]]+)\], .in_track.: (\w+), .parked.: (\w+), .reach_mm.: ([\d.]+)\",l); r=re.search(r\"L \{.tool_mm.: \[([^\]]+)\], .want_mm.: \[([^\]]+)\], .gap_mm.: ([\d.]+)\",l)
    if m and p and r: print(m.group(1),m.group(2)[:8],m.group(3),\"door\",p.group(1),\"plate\",p.group(2),\"tilt\",p.group(3),\"hold\",p.group(4),p.group(5)[0]+p.group(6)[0],\"rch\",p.group(7),\"| L\",r.group(1),\"g\",r.group(3))
'" < /dev/null
