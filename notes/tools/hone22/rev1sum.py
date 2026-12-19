"""Summarise the rev1 runs:  python rev1sum.py  (reads notes/submission/<slug>/rev1/...)"""
import glob, json, os
root = os.path.expanduser("~/benchmark-tasks/notes/submission/hone-a-chefs-knife-on-a-steel/rev1")
def one(path):
    r = json.load(open(path)); e = r["end"]["task"]; st = e["strokes"]
    ang = [a for s in st for a in s["angle_deg"]]; rise = [s["rise_g"] for s in st]; f = [x for s in st for x in s.get("force_n", [])]
    first = next((t["step"] for t in r["trace"] if t["score"] is not None and t["score"] >= 1.0), None)
    return dict(score=r["task_score"], success=r["success"], steps=r["steps"], script=r["script_steps"], counted=e["counted_strokes"],
                strokes=len(st), valid=sum(s["valid"] for s in st), angle=(min(ang), max(ang)) if ang else None,
                rise=(min(rise), max(rise)) if rise else None, force=(min(f), max(f)) if f else None,
                heel=[s["from_heel_mm"] for s in st], tip=[s["to_tip_mm"] for s in st], down=[s["down_steel_mm"] for s in st],
                back=[s.get("back_mm") for s in st], n=[s["steps"] for s in st],
                void=e["void"], hand_mm=e["nearest_to_steel_hand_mm"], ends=(e["knife_down"], e["steel_down"], e["edge_away"], e["let_go"], e["at_rest"]),
                grip=r.get("grip_per_finger"), view=r.get("contact_view"), first_full=first,
                why=sorted(set(s["why"] for s in st if s["why"])))
for p in sorted(glob.glob(root + "/*/result.json")):
    print(os.path.basename(os.path.dirname(p)), one(p), "\n")
for p in glob.glob(root + "/dream*/*.json"):
    j = json.load(open(p))
    print("dream", p.split("/rev1/")[1], j["results"]["metrics"], j["stats"].get("total_steps"), j.get("status"))
