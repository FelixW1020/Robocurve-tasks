"""cardsum.py <run dir> [every]: a short account of a demo run from its log (works while it runs)."""
import re, sys, os, json
d = sys.argv[1]; every = int(sys.argv[2]) if len(sys.argv) > 2 else 1
p = os.path.join(d, "log.txt")
rows = [l for l in open(p, errors="ignore") if l.startswith("step ")]
for l in rows[::every]:
    m = re.match(r"step (\d+) (.*?) score (\S+) (\{.*?\}) cards (\{.*?\}) L (\{.*?\}) R (\{.*\})", l)
    if not m:
        print(l[:200]); continue
    task = eval(m.group(4)); cards = eval(m.group(5)); L = eval(m.group(6)); R = eval(m.group(7))
    top = {k: v for k, v in cards.items() if k != "pile"}
    moved = {k: v[:3] + [v[4]] for k, v in top.items()}
    print(f"{m.group(1):>5} {m.group(2):16s} sc {m.group(3)} at {task['at']} deck {task['deck']} stray {task['stray']} up {task['face_up']} ex {task['excess_mm']} | "
          f"{moved} pile {cards.get('pile')} | Lz {L['tool_mm'][2]}/{L['want_mm'][2]} Rz {R['tool_mm'][2]}/{R['want_mm'][2]}")
tail = [l for l in open(p, errors="ignore") if l.startswith("{") or "Traceback" in l or "Error" in l]
for l in tail[-3:]:
    print(l[:600])
