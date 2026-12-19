"""mintsteps.py <run dir>...: the steps at which things happen in a demo run (read from the 5-step trace)."""
import json, sys
for d in sys.argv[1:]:
    r = json.load(open(d + "/result.json"))
    tr = r["trace"]
    def first(pred, after=0):
        return next((t["step"] for t in tr if t["step"] >= after and pred(t)), None)
    closed = first(lambda t: t["hands"]["left"]["gap_mm"] < 48.5)
    opened = first(lambda t: t["task"]["lid_deg"] >= 100)
    over = first(lambda t: t["phase"].startswith("pour ") )
    left = r["end"]["task"]["left_at"]
    back = first(lambda t: t["phase"] in ("close", "leave"))
    shut = first(lambda t: t["task"]["shut"], after=opened or 0)
    full = first(lambda t: (t["score"] or 0) >= 1.0)
    e = r["end"]["task"]
    tilts = [t["box"][3] for t in tr if t["phase"].startswith("pour ")]
    gaps = [t["hands"]["left"]["gap_mm"] for t in tr if closed and (back or 10**6) > t["step"] > closed + 20]
    print(f"{d.split('/')[-1]}: lot {r['lot']} mode {r['mode']} score {r['task_score']} success {r['success']} steps {r['steps']} script {r['script_steps']}")
    print(f"   closed on box {closed}; lid open {opened}; first stroke {over}; mints left at {left}; box back (phase) {back}; lid shut {shut}; full score {full}")
    print(f"   end: dish {e['in_dish']} box {e['in_box']} spilled {e['spilled']} lid {e['lid_deg']} down {e['down']} near {e['near_mm']} box end {r['end']['box']} out {e.get('out_mm')}")
    print(f"   tilt while pouring {min(tilts) if tilts else None}..{max(tilts) if tilts else None}; pad gap while holding {min(gaps) if gaps else None}..{max(gaps) if gaps else None}; worst ik {r['worst_ik']}; pour {r['pour']}")
