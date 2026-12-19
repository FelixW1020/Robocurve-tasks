"""cards-trace.py <run> [from] [to] [every]: the top three cards, the pile and the dealing hand through a run (on the instance)."""
import json, sys, os
r = sys.argv[1]; a = int(sys.argv[2]) if len(sys.argv) > 2 else 0; b = int(sys.argv[3]) if len(sys.argv) > 3 else 10**6
ev = int(sys.argv[4]) if len(sys.argv) > 4 else 4
d = json.load(open(os.path.expanduser("~/cards/%s/result.json" % r)))
for t in d["trace"]:
    if t["step"] < a or t["step"] > b or t["step"] % ev:
        continue
    c = t["box"]; L = t["hands"]["left"]; R = t["hands"]["right"]
    cards = " ".join(f"{k}{v[:3]}{'' if v[4] > 0.99 else '~%.2f' % v[4]}" for k, v in c.items() if k != "pile" and (abs(v[0] - 1000 * 0) > -1))
    print(t["step"], t["phase"][5:], cards[-200:] if False else " ".join(f"{k}{c[k][:3]}{'' if c[k][4] > 0.99 else '~%.2f' % c[k][4]}" for k in ("51", "50", "49", "48")), "pile", c.get("pile"),
          "L", L["tool_mm"], round(L["want_mm"][2], 1), "R", R["tool_mm"], round(R["want_mm"][2], 1), "sc", t["score"])
print({k: v for k, v in d["end"]["task"].items()})
print("end cards", {k: v for k, v in d["end"]["box"].items()})
