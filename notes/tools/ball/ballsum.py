"""Summarise demo runs: score changes, what the demo found, ball drift after the drop, final places."""
import json, sys, os
for name in sys.argv[1:]:
    p = os.path.expanduser(f"~/ball/{name}/result.json")
    if not os.path.exists(p):
        print(name, "no result"); continue
    d = json.load(open(p))
    print(f"== {name}: lot {d['lot']} mode {d['mode']} score {d['task_score']} success {d['success']} steps {d['steps']} script {d['script_steps']} ik {d['worst_ik']}")
    print("   notes", {k: v for k, v in d["notes"].items()})
    last = None
    for t in d["trace"]:
        if t["score"] != last:
            print("   step", t["step"], "score", t["score"], t["task"]["where"]); last = t["score"]
    print("   end", d["end"]["places"], d["end"]["task"]["free"])
