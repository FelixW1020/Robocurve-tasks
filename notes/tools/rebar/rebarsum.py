"""Summarise a demo run's result.json trace: per trace entry, score, bar states, the first job's cap pose and fins, the hand."""
import json, sys
d = json.load(open(sys.argv[1]))
every = int(sys.argv[2]) if len(sys.argv) > 2 else 4
print({k: d[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps")})
caps = ("cap_a", "cap_b")
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
for t in d["trace"][::every]:
    if not lo <= t["step"] <= hi:
        continue
    k = t["task"]; h = t["hands"]["right"]; p = t["places"]
    print(f"{t['step']:5d} sc {k['score']:.2f} {[b[:2] for b in k['bars']]} dep {k['depth_mm'][:2]} tilt {k['tilt_deg'][:2]} off {k['off_mm'][:2]} a {p['cap_a']} b {p['cap_b']} fa {k['fins_mm']['cap_a']} fb {k['fins_mm']['cap_b']} tool {h['tool_mm']} want {h['want_mm']} gap {h['gap_mm']} lean {h.get('lean_deg')}")
print("end", d["end"]["task"])
