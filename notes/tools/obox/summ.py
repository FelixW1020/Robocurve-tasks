"""summ.py <run folder>...: one summary per run from its result.json."""
import json, os, sys
for d in sys.argv[1:]:
    f = os.path.join(d, "result.json")
    if not os.path.exists(f):
        print(d, "no result.json"); continue
    j = json.load(open(f)); e = j.get("end", {}); m = j.get("measured", {})
    print(os.path.basename(d.rstrip("/")), {k: j.get(k) for k in ("mode", "task_score", "success", "steps", "first_full_score_step", "script_ended_step", "worst_ik_mm")})
    print("  end:", {k: e.get(k) for k in ("flush", "gaps_mm", "snug", "cable_fed_mm", "cable_in", "down", "still", "driven", "undriven")})
    for k in ("start", "finish", "hand_sag_mm", "start_error", "finish_error"):
        if k in m: print("  " + k + ":", m[k])
