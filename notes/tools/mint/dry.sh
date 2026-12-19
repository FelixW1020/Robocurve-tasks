#!/bin/bash
# dry.sh <lot> [mode]: offline dry run of the demo
cd /Users/felixwang1020/benchmark-tasks/notes/tools/mint
MINT_LOT=$1 PYTHONPATH=/private/tmp/claude-501/-Users-felixwang1020/52d5903b-a593-40af-b731-8a230d07dd6b/scratchpad/yampkg uv run --offline --python 3.12 --with numpy python dry_mint.py ${2:-full} 2>&1 | tail -30
