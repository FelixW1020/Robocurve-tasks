"""grip.py <result.json> [steps...]: where the elbow sits in the left hand and the held half in the right (from a demo's trace)."""
import json, sys, numpy as np
r = json.load(open(sys.argv[1])); want = [int(v) for v in sys.argv[2:]]
print("frames apart", r["start"].get("frames_apart_deg"), "steps", r["steps"])
def R(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
for t in r["trace"]:
    if t["step"] in want:
        p = t["places"]; h = t["hands"]
        e, c = p["elbow"], p["clamp_held"]
        le = R(e[3:]).T @ (np.array(h["left"]["tool_mm"]) - np.array(e[:3]))
        lc = R(c[3:]).T @ (np.array(h["right"]["tool_mm"]) - np.array(c[:3]))
        print(t["step"], "elbow", np.round(e[:3], 1), "its z", np.round(R(e[3:])[:, 2], 3), "| L tool in its frame", np.round(le, 1), "gap", h["left"]["gap_mm"], "off", h["left"].get("off_deg"),
              "| held", np.round(c[:3], 1), "its z", np.round(R(c[3:])[:, 2], 3), "R tool in its frame", np.round(lc, 1), "off", h["right"].get("off_deg"))
