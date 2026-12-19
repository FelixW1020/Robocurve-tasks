#!/usr/bin/env python3
"""cann23-sum.py <out> [lo hi every]: compact lines from a run's result.json (or its log while it runs)."""
import json, os, re, sys, ast
out = os.path.expanduser(f"~/cann23/{sys.argv[1]}")
lo, hi, ev = (int(v) for v in (sys.argv[2:5] + ["0", "99999", "20"][len(sys.argv) - 2:]))
rows = []
p = f"{out}/result.json"
if os.path.exists(p):
    d = json.load(open(p))
    print("RESULT", {k: d[k] for k in ("mode", "task_score", "success", "steps", "script_steps", "worst_ik", "set")}, "END", d["end"]["task"])
    rows = d["trace"]
else:
    for line in open(f"{out}/log.txt", errors="ignore"):
        m = re.match(r"step (\d+) score (\S+) (\{.*?\}) (\{'left'.*\}\}) (\{'nose'.*\})$", line.strip())
        if m:
            try:
                rows.append({"step": int(m.group(1)), "score": m.group(2), "task": eval(m.group(3), {"nan": float("nan")}), "hands": eval(m.group(4), {"nan": float("nan")}), "places": eval(m.group(5), {"nan": float("nan")})})
            except Exception as e:
                print("parse", e)
for t in rows:
    s = t["step"]
    if lo <= s <= hi and s % ev == 0:
        h, pl, k = t["hands"], t["places"], t["task"]
        lag = {n: [round(a - b, 1) for a, b in zip(h[n]["tool_mm"], h[n]["want_mm"])] for n in ("left", "right")}
        print(s, "sc", t["score"], "in", k["in"], "dep", k["depth_mm"], "up", k["up_deg"], "ears", k["ears"], k["ear_links"], "clr", k["clear_mm"], "spd", k["speed_mm_s"],
              "| L tool", h["left"]["tool_mm"], "lag", lag["left"], "gap", h["left"]["gap_mm"], "| R tool", h["right"]["tool_mm"], "lag", lag["right"], "gap", h["right"]["gap_mm"],
              "| nose", pl["nose"], "wye", pl["wye"], "L5,11,14,20", pl["L"], "R", pl["R"], ("slider %s" % pl["slider"]) if "slider" in pl else "")
