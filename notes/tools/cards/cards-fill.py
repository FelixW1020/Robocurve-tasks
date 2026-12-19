"""cards-fill.py: print the numbers the README's tables need, from the evidence copied to the Mac."""
import json, os, math
D = os.path.expanduser('~/benchmark-tasks/notes/submission/deal-playing-cards-off-a-deck')
PL = {"A": ((0.330, 0.225), (0.200, -0.190), (0.345, -0.225)), "B": ((0.305, 0.205), (0.215, -0.170), (0.360, -0.205))}
for r in ("A", "B"):
    d = json.load(open(f"{D}/{r}/result.json"))
    ph, sc = {}, {}
    for t in d["trace"]:
        ph.setdefault(t["phase"], t["step"]); sc.setdefault(t["task"]["score"], t["step"])
    e = d["end"]["task"]
    off = []
    for k, (n, x, y, z) in enumerate(e["moved_mm"]):
        p = PL[r][k]
        off.append(round(math.hypot(x - 1000 * p[0], y - 1000 * p[1])))
    print(r, "steps", d["steps"], "score", d["task_score"], "phases", {k: v for k, v in ph.items() if k.endswith(" in") or k.endswith("slide") or k == "survey"},
          "score reached", sc, "left_at", e["left_at"], "mm from marks", off, "excess", e["excess_mm"], "near", e["near_mm"])
for m in ("order", "skip", "double", "heap", "still"):
    f = f"{D}/controls/{m}/result.json"
    if not os.path.exists(f):
        print(m, "missing"); continue
    d = json.load(open(f)); e = d["end"]["task"]
    print(m, d["task_score"], d["steps"], {k: e[k] for k in ("at", "good", "deck", "stray", "face_up", "excess_mm", "square", "rest", "clear")}, "left", len(e["left_at"]), e["moved_mm"][:6])
