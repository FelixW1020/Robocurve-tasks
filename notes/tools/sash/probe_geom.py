"""On the instance: start the scene and print where the latch's collision boxes really are, in the sash's frame."""
import sys, json, math
from pathlib import Path
import numpy as np
task_path = str(Path(sys.argv[1]).resolve()); sys.path.insert(0, str(Path(task_path).parent))
from inspect_robots import Scene
from yam_arena.inspect_embodiment import yam_arena_embodiment
emb = yam_arena_embodiment(task=task_path, object_jitter=0, control_hz=20, cam_width=64, cam_height=48)
emb.reset(Scene(id="probe", instruction="probe"))
from isaaclab.sim.utils.stage import get_current_stage
from pxr import Usd, UsdGeom, UsdPhysics, Gf
stage = get_current_stage()
out = {}
sash_body = None
for prim in stage.Traverse():
    p = str(prim.GetPath())
    if "/env_0/" not in p: continue
    if p.endswith("/sash/body"): sash_body = prim
for prim in stage.Traverse():
    p = str(prim.GetPath())
    if "/env_0/" not in p or "/sash/" not in p: continue
    if prim.GetTypeName() not in ("Cube", "Cylinder"): continue
    if "latch_l" not in p and "body/box_3" not in p: continue
    xf = UsdGeom.Xformable(prim)
    M = np.array(xf.ComputeLocalToWorldTransform(Usd.TimeCode.Default()))          # row-vector convention
    B = np.array(UsdGeom.Xformable(sash_body).ComputeLocalToWorldTransform(Usd.TimeCode.Default()))
    rel = M @ np.linalg.inv(B)                                                     # prim -> sash body frame
    corners = np.array([[sx, sy, sz, 1.0] for sx in (-.5, .5) for sy in (-.5, .5) for sz in (-.5, .5)]) @ rel
    ops = [(op.GetOpName(), str(op.Get())) for op in xf.GetOrderedXformOps()]
    has_col = prim.HasAPI(UsdPhysics.CollisionAPI)
    out[p.split("/env_0/")[1]] = {"ops": ops, "collision": has_col,
        "corners_xy_mm": sorted({(round(float(c[0]) * 1000, 1), round(float(c[1]) * 1000, 1)) for c in corners}),
        "z_mm": [round(float(corners[:, 2].min()) * 1000, 1), round(float(corners[:, 2].max()) * 1000, 1)]}
print("PROBE " + json.dumps(out), flush=True)
import os; os._exit(0)
