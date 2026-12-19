"""Rescore a run's recorded strokes with the task file's current limits (for runs made before the scale limit changed).
    PYTHONPATH=<yam_arena parent> python rescore.py <task dir> <result.json>..."""
import json, os, sys
from yam_arena import task_file
td = sys.argv[1]
for p in sys.argv[2:]:
    r = json.load(open(p)); e = r["end"]["task"]
    os.environ["HONE_LOT"] = r["lot"]
    T = task_file.load(os.path.join(td, "task.py")).module
    counted, last, worst = 0, 0, 0.0
    for s in e["strokes"]:
        ok = s["valid"] and s["rise_g"] <= T.LIGHT_G
        worst = max(worst, s["rise_g"])
        if ok and s["face"] != last:
            counted += 1; last = s["face"]
    void = bool(e["void"]) or worst >= T.HEAVY_G
    print(os.path.basename(os.path.dirname(p)), r["lot"], r["mode"], "recorded", r["task_score"], "| largest rise g", worst, "| counted under the current limit", counted,
          "| score", T.score_from(void, counted, e["knife_down"], e["steel_down"], e["edge_away"], e["let_go"], e["at_rest"]))
