"""chainsteps.py <A result.json> <B result.json>: the README's table of when things happen in the demo."""
import json, sys
cols = []
for p in sys.argv[1:]:
    r = json.load(open(p)); tr = r["trace"]; e = r["end"]["task"]
    def first(cond):
        for t in tr:
            if cond(t):
                return t["step"]
        return None
    ph = lambda name: first(lambda t: t["phase"] == name)
    o = {}
    g = lambda t: t["hands"]["left"]["gap_mm"]
    o["Hand closed on the parked stud"] = first(lambda t: t["phase"] == "take" and g(t) < 10)
    o["Stud out of the holder"] = first(lambda t: not t["task"]["parked"])
    o["Head through the plate's keyhole"] = first(lambda t: t["task"]["in_track"])
    o["Chain on (0.25)"] = e["at"].get("on")
    o["Stud at the slot's closed end, hand lets go"] = first(lambda t: t["phase"] == "slide" and g(t) > 15)
    o["Hand closed on the bar pull"] = first(lambda t: t["phase"] == "pull" and g(t) < 20)
    o["Door opened 8 cm against the chain (0.5)"] = e["at"].get("opened")
    o["Door shut again"] = first(lambda t: t["phase"] == "push" and abs(t["task"]["door_deg"]) <= 2.0)
    o["Hand closed on the stud again"] = first(lambda t: t["phase"] == "retake" and g(t) < 10)
    o["Stud out of the plate, door shut (0.75)"] = e["at"].get("off")
    o["Head through the holder's keyhole"] = first(lambda t: t["phase"] == "park" and t["task"]["parked"])
    o["Hand clear, nothing moving: score 1.0"] = first(lambda t: t["score"] is not None and t["score"] >= 1.0)
    o["Trial ends with full score"] = r["steps"]
    o["Door's widest opening"] = f"{max(t['task']['door_deg'] for t in tr):.1f} degrees ({max(t['task']['edge_mm'] for t in tr):.0f} mm)"
    o["Door's angle at the end"] = f"{e['door_deg']:.1f} degrees"
    held = [t["task"]["tilt_deg"] for t in tr if g(t) < 10 and t["phase"] not in ("pull", "push", "to pull", "from pull")]
    o["Stud's axis off the door's normal while held, at most"] = f"{max(held):.0f} degrees"
    cols.append(o)
print("| | " + " | ".join(f"Layout {c}" for c in "AB"[:len(cols)]) + " |")
print("|---|" + "---|" * len(cols))
for k in cols[0]:
    cells = [(f"step {c[k]:,}" if isinstance(c[k], int) else str(c[k])) for c in cols]
    print(f"| {k} | " + " | ".join(cells) + " |")
