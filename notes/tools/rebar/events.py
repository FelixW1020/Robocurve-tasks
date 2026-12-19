"""Event steps of a demo run, from its trace (every 5 steps)."""
import json, sys
d = json.load(open(sys.argv[1]))
tr = d["trace"]
print({k: d[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps")})
def first(pred, start=0):
    for t in tr:
        if t["step"] >= start and pred(t):
            return t["step"]
    return None
cap = [c for c in ("cap_a", "cap_b")]
bare = [i for i in range(3) if i != d["end"]["task"]["capped"]]
names = {0: "cap_a", 1: "cap_b"}
t0 = 0
for n, (c, bar) in enumerate(zip(cap, bare)):
    z0 = d["start"]["places"][c][2]
    ev = {}
    ev["closed"] = first(lambda t: t["hands"]["right"]["gap_mm"] < 40 and t["step"] > t0, t0)
    ev["off table"] = first(lambda t: t["places"][c][2] > z0 + 20, t0)
    ev["mouth-down (within 8 deg)"] = first(lambda t: t["places"][c][3] < 8 and t["places"][c][2] > 100, t0)
    ev["bar in mouth"] = first(lambda t: t["task"]["depth_mm"][bar] > 1, t0)
    ev["fins spread (2 mm)"] = first(lambda t: min(sorted(t["task"]["fins_mm"][c])[2:]) >= 2.0, t0)
    ev["home (50 mm)"] = first(lambda t: t["task"]["depth_mm"][bar] >= 50, t0)
    ev["let go"] = first(lambda t: t["hands"]["right"]["gap_mm"] > 55 and t["task"]["depth_mm"][bar] >= 50, t0)
    ev["guarded"] = first(lambda t: t["task"]["bars"][bar] == "guarded", t0)
    print(c, "-> bar", bar, ev)
    t0 = ev["guarded"] or t0
print("score steps", {s: first(lambda t, s=s: t["task"]["score"] >= s) for s in (0.25, 0.5, 0.75, 1.0)})
e = d["end"]["task"]
print("end", {k: e[k] for k in ("score", "bars", "depth_mm", "tilt_deg", "off_mm", "fins_mm")})
h = [t["hands"]["right"] for t in tr]
import math
carry = [t for t in tr if t["hands"]["right"]["gap_mm"] < 40]
print("max lean while carrying", max(t["hands"]["right"]["lean_deg"] for t in carry), "highest tool z mm", max(t["hands"]["right"]["tool_mm"][2] for t in carry))
print("caps off plumb in the hand just before their bars:", [(t["step"], t["places"]["cap_a"][3]) for t in tr if t["step"] == 340], [(t["step"], t["places"]["cap_b"][3]) for t in tr if t["step"] == 875])
