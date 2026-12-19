#!/bin/bash
# fan-q.sh "<out> <lot> <mode> [demo args]" ...: run fan demo runs one after another; ~/fan/q-<first out>.done at the end
first=$(echo "$1" | cut -d" " -f1)
rm -f ~/fan/q-$first.done
for item in "$@"; do
  ~/fan-run.sh $item
done
date -u +%H:%M:%S > ~/fan/q-$first.done
