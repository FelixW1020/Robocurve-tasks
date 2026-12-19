#!/bin/bash
# sash-wait.sh <out> [<out> ...]: wait (up to 9 min) for runs to finish, then print each result line
R=/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/remote.sh
for i in $(seq 1 52); do
  n=$($R run "for o in $*; do [ -f ~/sash/\$o/done ] && echo x; done | wc -l" 2>/dev/null | tr -d ' ')
  [ "$n" = "$#" ] && break
  python3 -c "import time; time.sleep(10)"
done
for o in "$@"; do echo "== $o exit $($R run "cat ~/sash/$o/done 2>/dev/null")"; $R run "grep -E '^\{\"lot\"|Traceback|Error' ~/sash/$o/log.txt | tail -3 | cut -c1-900"; done
