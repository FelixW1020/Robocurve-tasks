"""fansum.py <out>...: one summary per fan run in ~/fan/<out>: score, steps and the step at which each thing first happened
(read from result.json's trace, written every 5 steps)."""
import json, os, sys

for out in sys.argv[1:]:
    p = os.path.expanduser("~/fan/%s/result.json" % out)
    if not os.path.exists(p):
        print(out, "no result.json; done:", open(os.path.expanduser("~/fan/%s/done" % out)).read().strip() if os.path.exists(os.path.expanduser("~/fan/%s/done" % out)) else "running")
        continue
    d = json.load(open(p))
    tr = d["trace"]
    def first(f):
        for r in tr:
            try:
                if f(r):
                    return r["step"]
            except Exception:
                pass
        return None
    z0 = {k: tr[0]["places"][k][2] for k in ("blade", "cap", "grille")}
    ev = {
        "blade off its towel": first(lambda r: r["places"]["blade"][2] > z0["blade"] + 10),
        "blade seated": first(lambda r: r["task"]["blade_seated"]),
        "cap off the table": first(lambda r: r["places"]["cap"][2] > z0["cap"] + 10),
        "thread caught": first(lambda r: r["task"]["thread"]["on"]),
        "cap tight": first(lambda r: r["task"]["cap_tight"]),
        "grille off the rack": first(lambda r: r["places"]["grille"][2] > z0["grille"] + 10),
        "grille down": first(lambda r: r["task"]["grille_down"]),
        "clip 90 shut": first(lambda r: r["task"]["clips_deg"][0] <= 6),
        "clip 180 shut": first(lambda r: r["task"]["clips_deg"][1] <= 6),
        "clip 270 shut": first(lambda r: r["task"]["clips_deg"][2] <= 6),
        "score 0.25": first(lambda r: r["score"] >= 0.25), "score 0.5": first(lambda r: r["score"] >= 0.5),
        "score 0.75": first(lambda r: r["score"] >= 0.75), "score 1.0": first(lambda r: r["score"] >= 1.0),
    }
    e = tr[-1]["task"]
    print("==", out, "lot", d["lot"], "mode", d["mode"], "score", d["task_score"], "success", d["success"], "steps", d["steps"], "script", d["script_steps"], "worst ik", d["worst_ik"])
    print("   events:", ev)
    print("   end: seated", e["blade_seated"], "tight", e["cap_tight"], "down", e["grille_down"], "shut", e["shut"], "released", e["released"], "still", e["still"], "near_mm", e["near_mm"],
          "pin", e["pin_deg"], "clips", e["clips_deg"], "blade", e["blade"], "cap", e["cap"], "grille", e["grille"], "thread", e["thread"])
    pins = [r["task"]["pin_deg"] for r in tr]
    print("   pin: last 5", pins[-5:], "max turns", max(r["task"]["thread"]["turns"] for r in tr), "max |tool error| mm:",
          {h: round(max(max(abs(a - b) for a, b in zip(r["hands"][h]["tool_mm"], r["hands"][h]["want_mm"])) for r in tr), 1) for h in ("left", "right")})
