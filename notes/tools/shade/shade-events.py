"""shade-events.py <run>...: the first trace step at which each stage of a demo run shows, and its end state."""
import json, sys
for out in sys.argv[1:]:
    r = json.load(open(f"/home/ubuntu/shade/{out}/result.json"))
    tr = r["trace"]
    def first(test, after=0):
        return next((t["step"] for t in tr if t["step"] >= after and test(t)), None)
    k = lambda t: t["task"]   # noqa: E731
    seated = first(lambda t: k(t)["seated"])
    ev = {"left closed on the stem": first(lambda t: t["hands"]["left"]["gap_mm"] < 21),
          "right closed on the shade": first(lambda t: t["hands"]["right"]["gap_mm"] < 83),
          "shade 1 cm off the table": first(lambda t: t["places"]["lamp_shade"][2] > 10),
          "shade at its highest (mm, step)": max((t["places"]["lamp_shade"][2], t["step"]) for t in tr),
          "tool point at its highest (mm, step)": max((t["hands"]["right"]["tool_mm"][2], t["step"]) for t in tr),
          "bulb's tip inside the shade (0.25)": first(lambda t: k(t)["over"]),
          "loops begin to open": first(lambda t: max(k(t)["loops_deg"]) > 1.0),
          "on the bulb": first(lambda t: k(t)["on"]),
          "ring home": seated,
          "right let go": first(lambda t: t["hands"]["right"]["gap_mm"] > 91, seated or 0),
          "left let go": first(lambda t: t["hands"]["left"]["gap_mm"] > 39, seated or 0),
          "score 0.5 first": first(lambda t: t["score"] == 0.5), "score 0.75 first": first(lambda t: t["score"] == 0.75),
          "score 1.0 first": first(lambda t: t["score"] >= 1.0),
          "lamp lean max": max(k(t)["lamp_lean_deg"] for t in tr), "lamp moved max mm": max(k(t)["lamp_moved_mm"] for t in tr),
          "fell": r["end"]["task"]["fell"], "fell_step": r["end"]["task"]["fell_step"]}
    print(out, {x: r[x] for x in ("lot", "mode", "task_score", "success", "steps", "script_steps")})
    for a, b in ev.items():
        print(f"   {a}: {b}")
    print("   end:", r["end"]["task"])
