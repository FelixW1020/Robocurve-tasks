import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def rx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])

if __name__ == "__main__":
    for arm, clos in (("right", (0,-1,0)), ("right", (0,1,0)), ("left", (0,1,0)), ("left", (0,-1,0))):
        R0 = F.frame((0,0,-1), clos)
        for z in (0.13, 0.15, 0.17):
            print(f"\n{arm} closing {clos} z={z}  rows x 0.10..0.35, cols y -0.25..0.25 (o ok, r ok with roll +-15, . no)")
            for x in np.arange(0.10, 0.36, 0.05):
                row = ""
                for y in np.arange(-0.25, 0.26, 0.05):
                    r = F.reach(arm, (x, y, z), R0)
                    if not F.ok(r): row += " ."; continue
                    r1 = F.reach(arm, (x, y, z), rx(math.radians(15)) @ R0); r2 = F.reach(arm, (x, y, z), rx(math.radians(-15)) @ R0)
                    row += " r" if (F.ok(r1) and F.ok(r2)) else " o"
                print(f"x={x:.2f}", row)
