"""dronesum.py <run dir>: a one-screen summary of a demo run's trace (result.json, or log.txt while it runs)."""
import json, os, re, sys
d = sys.argv[1]
p = os.path.join(d, "result.json")
if os.path.exists(p):
    r = json.load(open(p))
    print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik", "plan")})
    print("end", r["end"])
    last = None
    for t in r["trace"]:
        key = (t["phase"], tuple(t["hold"]))
        if key != last:
            print("%5d %-18s hold %-16s score %s bins %s/%s drone %s expected %s" % (t["step"], t["phase"], ",".join(t["hold"]), t["score"],
                  t["task"]["level_bins"], t["task"]["plumb_bins"], t["drone"], t["expected"]))
            last = key
else:
    lines = [l for l in open(os.path.join(d, "log.txt"), errors="ignore") if l.startswith("step ") or "Traceback" in l or "Error" in l]
    for l in lines[-int(sys.argv[2]) if len(sys.argv) > 2 else -6:]:
        print(l[:420].rstrip())
