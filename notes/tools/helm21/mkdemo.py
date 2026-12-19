src=open('/Users/felixwang1020/wt-tube/tasks/send-a-medication-by-pneumatic-tube/demo.py').read().split('\n')
infra1='\n'.join(src[38:156])            # from __future__ ... TOOL
infra2='\n'.join(src[185:244])           # ROT ... glide
tail='\n'.join(src[413:])                # _write_mp4, run, main
head='''"""Demo for the bike-helmet task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 1650] [--no-record]
                                   [--mode full|still|helmet|held|askew|apart|hold|probe]

1. The left arm swings aside. The right hand goes round by the front of the head to the helmet on its stand and takes
   it by its front right rim: one pad in the vent slot above the rim, the other under the rim, pointing at the helmet's
   middle and 20 degrees down, so that the helmet's weight is carried by the length of the pads.
2. It lifts the helmet, brings it round by the front of the head (one strap passes on each side of the head) and
   lowers it until its rim is where it sits; holds it there a second, lets go and draws back.
3. One hand at a time (the right, then the left), from its rest pose by a point out to the side: to its hanging
   buckle half from the robot's side, pads on the half's flat faces; out from beside the neck; up under the chin,
   turning the half to lie flat there. The strap is too short to go round by the front of the face.
4. Both hands push the halves together. Each is sent to where its half is when the buckle is fastened and leans on it
   until it gets there, while the plug is moved to and fro across the socket's mouth (10 mm sideways, 3 mm through
   its thickness) to find it. Then both let go, draw back and go home.

Controls: ``--mode still`` keeps both arms still (0); ``--mode held`` puts the helmet on and keeps hold of it (0);
``--mode askew`` sets it down turned 30 degrees (0.25); ``--mode helmet`` stops with the helmet on and level, buckle
open (0.5); ``--mode apart`` brings both halves under the chin and lets them go without pushing them together (0.5);
``--mode hold`` fastens the buckle and keeps hold of it (0.75). ``--mode probe`` is for the test rig (``HELM_RIG=probe``).

Every target comes from the layout constants in the task file and the sizes in ``helmkit.py``. The only feedback is
each hand's own measured position (the robot's proprioception), used to correct for the arm's sag. The demo never
reads a part's state.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

CONTROL_HZ = 20
FULL_OPEN = 0.0939                 # m between the pads at grip command 1.0

'''
mid='''

GAIN, BIAS_MAX = 0.25, 0.100             # how fast, and how far, a hand corrects for its own sag
HOME: dict = {}
TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)

'''
script=open('script_part.py').read()
tail=tail.replace('tube-demo','helmet-demo').replace('from tubekit import','from helmkit import').replace('names = [T.CARRIER, T.LID, T.VIAL]','names = list(T.TRACE)')
tail=tail.replace('max_steps: int = 1300','max_steps: int = 1500').replace('default=1300','default=1500')
tail=tail.replace('choices=("full", "vial", "lid", "open", "empty", "loose", "held", "still", "look")','choices=MODES')
open('demo.py','w').write(head+infra1+mid+infra2+'\n\n'+script+'\n'+tail)
