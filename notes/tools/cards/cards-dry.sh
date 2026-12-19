#!/bin/bash
# cards-dry.sh <lot> [mode]: offline dry run of the demo
cd /Users/felixwang1020/benchmark-tasks/notes/tools/cards
CARDS_LOT=$1 PYTHONPATH=/private/tmp/claude-501/-Users-felixwang1020/52d5903b-a593-40af-b731-8a230d07dd6b/scratchpad/yampkg uv run --offline --python 3.12 --with numpy python cards-dry.py ${2:-full} 2>&1 | tail -40
