#!/bin/bash
# sync.sh: copy the task folder and the instance scripts to the instance
rsync -a --delete --exclude __pycache__ --exclude .pytest_cache ~/wt-box22/tasks/fold-a-pizza-box-from-its-flat-blank/ yam-eval-launchable-5a3064:~/box22/task/
rsync -a ~/benchmark-tasks/notes/tools/box22/inst/ yam-eval-launchable-5a3064:~/box22/inst/
