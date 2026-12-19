#!/bin/bash
# push.sh: copy the task files and instance scripts to the instance
R=~/benchmark-tasks/notes/tools/remote.sh
T=~/wt-vein/tasks/insert-a-needle-into-a-training-arms-vein
for f in task.py veinkit.py demo.py test_scoring.py; do $R put $T/$f /home/ubuntu/vein/task/$f; done
[ -f $T/task.json ] && $R put $T/task.json /home/ubuntu/vein/task/task.json
for f in run.sh dream.sh sum.py; do $R put ~/benchmark-tasks/notes/tools/vein/inst/$f /home/ubuntu/vein/$f; done
