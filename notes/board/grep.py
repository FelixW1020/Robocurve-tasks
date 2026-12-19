"""grep.py 'regex' ['regex' ...]: matches on the board by status (A accepted, P pending, R held, F final, W withdrawn)."""
import json, re, sys, os, collections
prs = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/prs.json"))
order = {"A": 0, "P": 1, "R": 2, "F": 3, "W": 4}
show = int(os.environ.get("SHOW", "9"))
for pat in sys.argv[1:]:
    rx = re.compile(pat, re.I)
    hits = sorted((p for p in prs if rx.search(p["title"])), key=lambda p: (order[p["s"]], p["number"]))
    c = collections.Counter(p["s"] for p in hits)
    print(f"== /{pat}/  " + " ".join(f"{k}{c[k]}" for k in "APRFW" if c[k]) + ("" if hits else "none"))
    for p in hits[:show]:
        t = re.sub(r"^(Add|add)\s+(task:?\s+)?", "", p["title"])
        print(f"   {p['number']} {p['s']} {t[:100]}")
    if len(hits) > show: print(f"   ... {len(hits) - show} more")
