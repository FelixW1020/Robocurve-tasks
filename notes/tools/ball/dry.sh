#!/bin/bash
# dry.sh <lot> [mode]: offline dry run of the demo
cd /private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/ball
BALL_LOT=$1 PYTHONPATH=/private/tmp/claude-501/-Users-felixwang1020/52d5903b-a593-40af-b731-8a230d07dd6b/scratchpad/yampkg uv run --offline --python 3.12 --with numpy python dry.py ~/wt-ball/tasks/find-the-dead-tennis-balls-by-their-bounce ${2:-full} 2>&1 | tail -40
