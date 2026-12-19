#!/bin/bash
# push.sh: copy the task files and instance scripts to the instance
R=~/benchmark-tasks/notes/tools/remote.sh
T=~/wt-vein/tasks/insert-a-needle-into-a-training-arms-vein
S=/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/vein2
$R run "mkdir -p ~/vein2/task"
for f in task.py veinkit.py demo.py test_scoring.py task.json; do $R put $T/$f /home/ubuntu/vein2/task/$f; done
for f in run.sh dream.sh sum.py; do $R put $S/inst/$f /home/ubuntu/vein2/$f; done
$R run "chmod +x ~/vein2/run.sh ~/vein2/dream.sh"
