#!/bin/bash
# stop this builder's own queue and simulator runs (nobody else's)
pkill -f "salt-probe.sh" ; pkill -f "salt-grip.sh"; pkill -f "salt-q.sh"
pkill -f "demo.py task.py /home/ubuntu/salt22/"
sleep 2; pgrep -af "salt22|salt-" | grep -v pgrep | grep -v salt-stop | cut -c1-100
echo stopped
