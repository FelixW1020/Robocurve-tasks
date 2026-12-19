"""Write runs/<name>/result.json from the run's inspect-robots log, and print one line."""
import glob, json, os, re, sys
name = sys.argv[1]; d = os.path.expanduser(f"~/strap23/runs/{name}")
logs = glob.glob(d + "/adhoc_*.json")
out = {"name": name}
if logs:
    j = json.load(open(logs[0]))
    out["task_score"] = j.get("results", {}).get("metrics", {}).get("task_score")
    out["total_steps"] = j.get("stats", {}).get("total_steps")
    out["max_steps"] = j.get("eval", {}).get("max_steps")
    out["policy"] = j.get("eval", {}).get("policy")
    s0 = (j.get("samples") or [{}])[0]
    out["success"] = s0.get("success", None)
    out["sample_keys"] = sorted(k for k in s0.keys())[:30]
txt = open(os.path.expanduser(f"~/strap23/runs/{name}.log"), errors="ignore").read()
out["cuts"] = re.findall(r"\[strapkit\] strap (\d) cut at joint (\d+).*?t=([\d.]+)s, ([\d.]+) N", txt)
m = re.findall(r"\[strapkit\] t=.*", txt)
out["last_trace"] = m[-1] if m else None
json.dump(out, open(d + "/result.json", "w"), indent=1)
print("SUMMARY", json.dumps({k: out[k] for k in out if k not in ("sample_keys",)}))
