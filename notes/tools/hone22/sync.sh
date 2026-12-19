#!/bin/bash
R=~/benchmark-tasks/notes/tools/remote.sh
D=~/wt-hone22/tasks/hone-a-chefs-knife-on-a-steel
for f in honekit.py task.py demo.py test_scoring.py; do $R put $D/$f '~/hone22/task/'; done
$R put ~/benchmark-tasks/notes/tools/hone22/inst/ '~/hone22/inst/'
