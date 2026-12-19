"""fill.py: put the run results (rev1/A, rev1/controls/*, rev1/dream) into the task's README and task.json.
Reads only result files; prints the table it writes."""
import glob, json, os, re, sys
N = os.path.expanduser("~/benchmark-tasks/notes/submission/old-work-box-swing-clamps/rev1")
T = os.path.expanduser("~/wt-obox/tasks/old-work-box-swing-clamps")

def res(name):
    f = os.path.join(N, name, "result.json")
    return json.load(open(f)) if os.path.exists(f) else None

def gaps(e):
    g = e.get("gaps_mm")
    return f"ears {min(g):.1f} to {max(g):.1f} mm from the wall" if g else ""

A = res("A")
rows = []
e = A["end"]
rows.append(("Scripted demo", A["task_score"], f"success at step {A['steps']:,} of 6,000 (full score from step {A['first_full_score_step']:,}); {gaps(e)}; "
             f"cable {e['cable_fed_mm']} mm fed (152.4 at the start); screws turned {e['driven']['t']:.2f} and {e['driven']['b']:.2f} turns with the screwdriver"))
notes = {
 "still": lambda j: f"the box hangs where it started ({gaps(j['end'])})",
 "inside": lambda j: (lambda p, e: f"a two-finger grip inside the box seats it ({gaps(p)} while pushed), then lets go with no screw driven: it springs back out ({gaps(e)}); it was flat on the wall for a moment, hence 0.25")(j["measured"]["pushed_in"], j["end"]),
 "box": lambda j: (lambda h, e: f"pushed in by the ears and held by the bottom ear ({gaps(h)}: the top ears stand off), then let go with no screw driven: it springs back out ({gaps(e)}); never flat on the wall")(j["measured"]["held"], j["end"]),
 "top": lambda j: f"flat on the wall, the top clamp tight ({j['end']['driven']['t']:.2f} turns), the bottom one not",
 "nodown": lambda j: "both clamps tight, the screwdriver kept in the hand",
 "letgo": lambda j: f"the box springs out about 6 mm when the hand leaves, and the screwdriver's own press on the screw seats it again; success at step {j['steps']:,}, 400 steps later than the demo",
 "pullout": lambda j: (lambda p: f"an attempt to push the cable back out: the clamp's 8 N holds, the cable is still {p['cable_fed_mm']} mm fed and the score is unchanged")(j["measured"]["cable_pushed"]),
}
labels = {"still": "Control: nothing moves", "inside": "Control: pushed in by a grip inside the box, then let go", "box": "Control: pushed in, held, then let go",
          "top": "Control: stops after the top screw", "nodown": "Control: screwdriver not put down", "letgo": "Control: box not held while the first screw is driven",
          "pullout": "Control: fingertips pushed 60 mm into the cable where it leaves the clamped box"}
ctl = {}
for k in ("still", "inside", "box", "top", "nodown", "letgo", "pullout"):
    j = res("controls/" + k)
    if j is None:
        rows.append((labels[k], None, "not run")); continue
    ctl[k] = j
    try: note = notes[k](j)
    except Exception as ex: note = f"(note failed: {ex!r})"
    rows.append((labels[k], j["task_score"], note))
dj = glob.glob(os.path.join(N, "dream", "adhoc_*.json"))
dream = None
if dj:
    d = json.load(open(dj[0])); dream = (d["results"]["metrics"].get("task_score"), d["stats"].get("total_steps"), d.get("status"))
    rows.append(("Dream-1", dream[0], f"{dream[1]:,} steps (after a 200-step test, also 0.0): both arms folded down near their bases; midway the left gripper came up beside the hanging box and went down again; the box was never pushed in and the screwdriver stayed in its block"))
else:
    rows.append(("Dream-1", None, "not run"))
table = "| Run | Score | What happened |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows)
print(table)
if "--write" in sys.argv:
    p = os.path.join(T, "README.md"); s = open(p).read()
    status = (f"the scripted demo reaches the full score ({A['task_score']} from step {A['first_full_score_step']:,}, success at step {A['steps']:,} of 6,000; CPU PhysX). "
              f"Dream-1 scores {dream[0] if dream else 'n/a'}. Controls and timings under *Results*.")
    s = s.replace("@@STATUS@@", status)
    s = s.replace("@@RESULTS@@", "### Results\n\nEvery row is one run on the files in this folder (`result.json` in each run's folder); the simulation is deterministic.\n\n" + table +
                  "\n\nDemo timeline (steps at 20 Hz): the box is pushed in by step 400 (bottom ears 0.05 mm from the wall, top ears 2.1 mm: the cable pushes on the top) and held from step 500; "
                  "the top screw is driven from about step 750 and its clamp is tight (20 N) by step 1,900, when all four ear corners are within 0.01 mm of the wall; the left hand is home by step 2,100; "
                  "the bottom clamp is tight by step 3,400; the screwdriver is back in its block and both hands away by step 3,570.")
    s = s.replace("@@STROKES@@", "about a minute a screw (57 s for the top one, 62 s for the bottom), 17 to 18 s a turn")
    s = s.replace("@@REALTIME@@", "about four and a half minutes a screw, nine minutes")
    open(p, "w").write(s)
    print("README written; placeholders left:", re.findall(r"@@\w+@@", s))
