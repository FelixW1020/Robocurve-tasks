"""dronesteps.py <result.json> [...]: the steps at which things happen in a demo run, for the README's table."""
import json, sys
rows = ["right hand closed on the sides", "level turn begins", "left hand has the tail (level exchange)", "right hand has the sides again",
        "level turn done", "left hand has the tail again", "drone hanging nose down", "right hand has the middle (upright exchange)",
        "left hand has the tail again (2)", "upright turn done", "drone level again", "right hand has the sides (3)", "drone on its pad",
        "score 1.0 first reported", "trial ends", "largest tilt from level in the level turn", "largest tilt from plumb in the upright turn",
        "lowest point while held (mm)", "drone off where the script expects it, at most (mm)"]
cols = []
for p in sys.argv[1:]:
    r = json.load(open(p)); tr = r["trace"]; out = {}
    def first(cond, after=0):
        for t in tr:
            if t["step"] > after and cond(t):
                return t["step"]
        return None
    holds = [(t["step"], tuple(t["hold"])) for t in tr]
    ch = [(s, h) for i, (s, h) in enumerate(holds) if i == 0 or h != holds[i - 1][1]]
    seq = [s for s, h in ch]
    def nth(h, n):
        k = [s for s, hh in ch if hh == h]
        return k[n] if len(k) > n else None
    out[rows[0]] = nth(("right",), 0)
    out[rows[1]] = first(lambda t: t["phase"] == "level turn")
    out[rows[2]] = nth(("left",), 0)
    out[rows[3]] = nth(("right",), 1)
    out[rows[4]] = r["end"]["task"]["level_at"]
    out[rows[5]] = nth(("left",), 1)
    out[rows[6]] = first(lambda t: t["phase"] == "upright turn")
    out[rows[7]] = nth(("right",), 2)
    out[rows[8]] = nth(("left",), 2)
    out[rows[9]] = r["end"]["task"]["both_at"]
    out[rows[10]] = first(lambda t: t["phase"] == "put down")
    out[rows[11]] = nth(("right",), 3)
    out[rows[12]] = first(lambda t: t["phase"] == "put down" and not t["hold"] and t["task"]["stands"])
    out[rows[13]] = first(lambda t: (t["score"] or 0) >= 1.0)
    out[rows[14]] = r["steps"]
    la, ba = out[rows[4]] or 10 ** 9, out[rows[9]] or 10 ** 9
    lev = [t["drone"][3] for t in tr if t["hold"] and out[rows[1]] and out[rows[1]] <= t["step"] <= la]
    upr = [t["drone"][4] for t in tr if t["hold"] and out[rows[6]] and out[rows[6]] <= t["step"] <= ba]
    out[rows[15]] = max(lev) if lev else None
    out[rows[16]] = max(upr) if upr else None
    held = [t["task"]["low_mm"] for t in tr if t["hold"] and t["phase"] not in ("pick", "put down")]
    out[rows[17]] = min(held) if held else None
    off = [max(abs(a - b) for a, b in zip(t["drone"][:3], t["expected"][:3])) for t in tr if t["hold"] and t["expected"]]
    out[rows[18]] = round(max(off), 1) if off else None
    cols.append((r["lot"], r["mode"], r["task_score"], out))
print("| | " + " | ".join(f"{c[0]} {c[1]} ({c[2]})" for c in cols) + " |")
for row in rows:
    print(f"| {row} | " + " | ".join(str(c[3][row]) for c in cols) + " |")
