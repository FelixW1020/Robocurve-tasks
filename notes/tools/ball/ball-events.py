"""Events of a demo run, read from the trace in result.json (one entry every 5 steps): for each ball, when it left the
tray, when it was let go at the drop height, how high it came back, whether the left hand held it afterwards, where it
lay when it settled, and when it reached the bin or the box.

    python ball-events.py <result.json> [...]
"""
import json, sys

for path in sys.argv[1:]:
    d = json.load(open(path))
    tr = d["trace"]
    print(f"== {path}: lot {d['lot']} mode {d['mode']} score {d['task_score']} success {d['success']} steps {d['steps']}")
    print("   found:", d["notes"].get("verdict"), "| gap after the catch (mm):", d["notes"].get("caught_gap_mm"))
    start = d["start"]["places"]
    for b in sorted(start):
        z = [(t["step"], t["places"][b][2]) for t in tr]
        xy = [(t["places"][b][0], t["places"][b][1]) for t in tr]
        where = [t["task"]["where"][b] for t in tr]
        out = next((s for s, v in z if v > start[b][2] + 20), None)
        if out is None:
            print(f"   {b}: never left the tray"); continue
        top = max(v for _, v in z)
        i_top = max(i for i, (_, v) in enumerate(z) if v > top - 3)          # last entry at the drop height
        rec = {"out of the tray": out, "highest (mm, middle)": round(top, 1)}
        if top > 300:
            rec["let go after step"] = z[i_top][0]
            after = [v for _, v in z[i_top + 3:i_top + 9]]                   # 0.75 to 2.25 s after it was let go
            held = bool(after and min(after) > 150)
            rec["held by the left hand afterwards"] = held
            if held:
                rec["... at this height (mm, middle)"] = round(sum(after) / len(after), 1)
            else:
                rest = next((i for i in range(i_top + 1, len(z) - 2) if abs(z[i][1] - 33.0) < 1.0 and abs(z[i + 2][1] - 33.0) < 1.0), None)
                if rest is not None:
                    rec["at rest on the table at step"] = z[rest][0]
                    rec["... this far from the drop spot (mm)"] = round(((xy[rest][0] - xy[i_top][0]) ** 2 + (xy[rest][1] - xy[i_top][1]) ** 2) ** 0.5, 1)
        for place in ("bin", "box"):
            s = next((tr[i]["step"] for i, w in enumerate(where) if w == place), None)
            if s is not None:
                rec[f"in the {place} at step"] = s
        rec["ends"] = (where[-1], tr[-1]["places"][b])
        print(f"   {b}: {rec}")
    last = None
    for t in tr:
        if t["score"] != last:
            print("   step", t["step"], "score", t["score"]); last = t["score"]
