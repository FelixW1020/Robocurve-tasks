"""Print each run's score and facts from the result files under notes/submission/<slug>/ (A, B, controls/<name>, dream)."""
import glob, json, os, sys
root = os.path.expanduser("~/benchmark-tasks/notes/submission/hone-a-chefs-knife-on-a-steel")
def one(path):
    r = json.load(open(path)); e = r["end"]["task"]; st = e["strokes"]
    full = [s for s in st if s["steps"] >= 10]
    ang = [a for s in full for a in s["angle_deg"]]; rise = [s["rise_g"] for s in full]
    first = next((t["step"] for t in r["trace"] if t["score"] is not None and t["score"] >= 1.0), None)
    return dict(score=r["task_score"], steps=r["steps"], script=r["script_steps"], counted=e["counted_strokes"], strokes=len(full),
                valid=sum(s["valid"] for s in full), angle=(min(ang), max(ang)) if ang else None, rise=(min(rise), max(rise)) if rise else None,
                void=e["void"], hand_mm=e["nearest_to_steel_hand_mm"], down=(e["knife_down"], e["steel_down"]), let_go=e["let_go"],
                why=sorted(set(s["why"] for s in full if s["why"])))
for name in ["A", "B"] + sorted(os.path.basename(p) for p in glob.glob(root + "/controls/*")):
    p = os.path.join(root, name if name in ("A", "B") else "controls/" + name, "result.json")
    if os.path.exists(p):
        print(name, one(p))
for p in glob.glob(root + "/dream/*.json"):
    j = json.load(open(p))
    print("dream", os.path.basename(p), {k: j[k] for k in j if k in ("results", "status")} if isinstance(j, dict) else type(j))
