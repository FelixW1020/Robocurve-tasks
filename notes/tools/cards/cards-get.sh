#!/bin/bash
# cards-get.sh: copy the evidence from the instance to the Mac (demo runs, controls, Dream-1 with its videos)
SSH="ssh -F $HOME/.brev/ssh_config -o StrictHostKeyChecking=no -o ConnectTimeout=20 -o LogLevel=ERROR"
H=yam-eval-launchable-5a3064
D=/Users/felixwang1020/benchmark-tasks/notes/submission/deal-playing-cards-off-a-deck
mkdir -p $D/controls $D/dream $D/dream200
for r in A B; do rsync -a -e "$SSH" $H:cards/$r/ $D/$r/ 2>/dev/null; done
for m in order skip double shallow heap still; do rsync -a -e "$SSH" $H:cards/c_$m/ $D/controls/$m/ 2>/dev/null; done
$SSH $H 'source /data/IsaacLab-Arena/yam.env; for n in dream dream200; do if ls ~/cards/$n/adhoc_*.json >/dev/null 2>&1 && [ ! -d ~/cards/$n/video ]; then inspect-robots video ~/cards/$n/adhoc_*.json --out ~/cards/$n/video > ~/cards/$n/video.log 2>&1; fi; done; ls ~/cards/dream/video 2>/dev/null | head -5'
rsync -a -e "$SSH" --exclude "*.json" $H:cards/dream/video/ $D/dream/video/ 2>/dev/null
rsync -a -e "$SSH" $H:cards/dream.log $D/dream/dream.log 2>/dev/null
rsync -a -e "$SSH" $H:cards/dream200.log $D/dream200/dream200.log 2>/dev/null
rsync -a -e "$SSH" $H:cards/pytest.txt $D/pytest_sim.txt 2>/dev/null
ls $D $D/controls $D/dream/video 2>/dev/null | tr '\n' ' '
