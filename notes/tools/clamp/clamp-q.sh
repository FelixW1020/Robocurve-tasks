#!/bin/bash
# clamp-q.sh "<out> <lot> <mode> [demo args]" ...: run clamp demo runs one after another; ~/clamp/q-<first out>.done at the end
first=$(echo "$1" | cut -d" " -f1)
mkdir -p ~/clamp; rm -f ~/clamp/q-$first.done
for item in "$@"; do
  ~/clamp-run.sh $item
done
date -u +%H:%M:%S > ~/clamp/q-$first.done
