import math, os, sys, time
import numpy as np
TASK = "/Users/felixwang1020/wt-esu/tasks/holster-an-electrosurgical-pencil"
sys.path.insert(0, TASK)
from yam_arena import task_file
for lot in ("A", "B"):
    os.environ["ESU_LOT"] = lot
    t0 = time.time()
    T = task_file.load(TASK + "/task.py").module
    K = T.K
    cs = T.cord_start()
    bends = [math.degrees(math.acos(np.clip((K._rotation(a[1])[:, 0] @ K._rotation(b[1])[:, 0]), -1, 1))) for a, b in zip(cs, cs[1:])]
    gaps = [1000 * np.linalg.norm(K.place(*a, (K.PITCH, 0, 0)) - b[0]) for a, b in zip(cs, cs[1:])]
    end = K.place(*cs[-1], (K.PITCH, 0, 0))
    nose, quat = T.pencil_start()
    first = math.degrees(math.acos(np.clip(K._rotation(quat)[:, 0] @ K._rotation(cs[0][1])[:, 0], -1, 1)))
    print(lot, "load s", round(time.time() - t0, 1), "bends", np.round(bends, 0).astype(int).tolist(), "first", round(first, 1))
    print("   gaps mm max", round(max(gaps), 3), "end gap mm", round(1000 * np.linalg.norm(end[:2] - np.array(T.CLIP_XY)), 3))
    print("   pts", [(round(p[0], 3), round(p[1], 3)) for p, _ in cs][::3])
