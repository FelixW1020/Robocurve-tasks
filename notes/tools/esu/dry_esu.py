"""Dry run of the pencil demo on the Mac: layout facts, the whole arm plan with ideal tracking, IK errors, joint steps."""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-esu/tasks/holster-an-electrosurgical-pencil"
sys.path.insert(0, TASK)
from yam_arena import station, task_file

def main(lot, mode):
    os.environ["ESU_LOT"] = lot
    T = task_file.load(TASK + "/task.py").module
    K = T.K
    import demo as D
    nose, quat = T.pencil_start()
    tip, rear = K.place(nose, quat, (-K.EXPOSED, 0, 0)), K.place(nose, quat, (K.HANDLE, 0, 0))
    keyn = K._rotation(quat) @ np.array([0, 0, 1.0])
    print(f"lot {lot}: nose {nose.round(3)} tip {tip.round(3)} rear {rear.round(3)} keys face {keyn.round(2)} low {1000*T.lowest(nose, quat):.1f} mm")
    cs = T.cord_start()
    pts = np.array([p for p, _ in cs])
    print(f"  cord: {len(cs)} links, x {pts[:,0].min():.3f}..{pts[:,0].max():.3f} y {pts[:,1].min():.3f}..{pts[:,1].max():.3f}; last link ends {K.place(*cs[-1], (K.PITCH,0,0)).round(4)}")
    bends = [math.degrees(math.acos(np.clip((K._rotation(a[1])[:, 0] @ K._rotation(b[1])[:, 0]), -1, 1))) for a, b in zip(cs, cs[1:])]
    gaps = [np.linalg.norm(K.place(*a, (K.PITCH, 0, 0)) - b[0]) for a, b in zip(cs, cs[1:])]
    print(f"  cord: worst bend {max(bends):.1f} deg, worst joint gap {1000*max(gaps):.3f} mm")
    p = D.plan(T)
    print("  plan:", {k: (np.round(v, 3).tolist() if hasattr(v, 'shape') and v.ndim == 1 else None) for k, v in p.items() if k not in ("take", "give")}, "nose_in", round(p["nose_in"], 4))
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    steps, worst_step, qprev = 0, 0.0, right.q.copy()
    lo, hi = np.full(6, 9.0), np.full(6, -9.0)
    for _ in D.script(T, left, right, mode, idle_s=5.0):
        steps += 1
        D.TOOL["right"] = right.pos.copy()          # ideal tracking
        worst_step = max(worst_step, float(np.abs(right.q - qprev).max()))
        qprev = right.q.copy()
        lo, hi = np.minimum(lo, right.q), np.maximum(hi, right.q)
    print(f"  {mode}: {steps} steps ({steps/20:.1f} s), worst IK {right.worst_mm:.2f} mm {right.worst_deg:.2f} deg, biggest joint step {math.degrees(worst_step):.1f} deg")
    print("   joint ranges deg:", np.degrees(lo).round(0), np.degrees(hi).round(0))

if __name__ == "__main__":
    for lot in ("A", "B"):
        for mode in (sys.argv[1:] or ["full", "pinch", "tray"]):
            main(lot, mode)
