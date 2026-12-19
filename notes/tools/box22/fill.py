"""Fill README's RESULTS_TABLE / RUNTIME_LINE and task.json's scores from the result files in notes/submission/<slug>/.
usage: fill.py <dream score> "<dream note>" """
import json, pathlib, subprocess, sys
S = pathlib.Path("/Users/felixwang1020/benchmark-tasks/notes/submission/fold-a-pizza-box-from-its-flat-blank")
T = pathlib.Path("/Users/felixwang1020/wt-box22/tasks/fold-a-pizza-box-from-its-flat-blank")
dream_score, dream_note = sys.argv[1], sys.argv[2]
def r(p):
    j = json.loads((S / p / "result.json").read_text()); return j, j["end"]["task"]
def shape(e):
    f = e["folds"]; p = e["plumb"]
    return (f"side walls {abs(p['wall_l']):.1f} and {abs(p['wall_r']):.1f} degrees off plumb, front {abs(p['front']):.1f}, back {abs(p['back']):.1f}; "
            f"lid's front edge {e['lid_gap_mm']:+.1f} mm from the walls' tops, {e['lid_tilt']:.1f} degrees off level; flaps inside: {sum(e['flaps_in'])} of 3")
rows = []
jB, eB = None, None
for label, p in (("Scripted demo, layout A", "A"), ("The same script, layout B (blank and board 6 mm to the right)", "B")):
    j, e = r(p)
    if j["task_score"] >= 1.0:
        rows.append((label, j["task_score"], f"full score at step {j['steps']} of 4,000; " + shape(e)))
    else:
        rows.append((label, j["task_score"], f"not full score: ran to the limit of 4,000 steps; front locked, lid shut, the lid's front flap left outside the front wall (box slid {e['base_mm'][0] / 10:.1f} cm when the flap was pushed); " + shape(e)))
def lockline(e):
    p = e["plumb"]; f = e["folds"]
    return (f"tabs under the roll-over: {sum(e['tabs_under'])} of 2; feet in slots: {sum(e['feet_in'])} of 2; walls at {f['wall_l']:.0f}, {f['wall_r']:.0f} and front {f['front']:.0f} degrees")
ctl = (("Control: nothing moves", "still", lambda e: "blank flat, as it started"),
       ("Control: side walls folded just to upright (88 degrees), no pre-break; the rest of the lock as in the demo", "noprebreak", lockline),
       ("Control: side walls pre-broken, their tabs left unfolded, front wall rolled over", "notabs", lockline),
       ("Control: the demo up to the lock, lid left open", "lock", lambda e: lockline(e) + "; lid flat behind the box"),
       ("Control: the whole demo, but the lid's front flap is not folded under", "noflap", lambda e: shape(e)))
for label, p, note in ctl:
    j, e = r(f"controls/{p}")
    rows.append((label, j["task_score"], note(e)))
rows.append(("Dream-1, 4,000 steps", float(dream_score), dream_note))
table = "| Run | Score | What happened |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows)
readme = pathlib.Path("/Users/felixwang1020/benchmark-tasks/notes/tools/box22/README.tmpl.md").read_text()
assert "RESULTS_TABLE" in readme
jA, _ = r("A")
readme = readme.replace("RESULTS_TABLE", "Scores are read from each run's `result.json` (the scorer's own report at the end of the run).\n\n" + table)
readme = readme.replace("RUNTIME_LINE", f"The scripted demo reaches full score after {jA['steps']} steps ({jA['steps'] / 20:.0f} s of robot time).")
(T / "README.md").write_text(readme)
scores = f"Dream-1 run: {dream_score} ({dream_note}); demo: 1.0 on layout A (video: overhead beside right wrist camera); the same script on layout B: 0.75 (front flap left outside)"
assert len(scores) <= 300, len(scores)
subprocess.run([sys.executable, "/Users/felixwang1020/benchmark-tasks/notes/tools/box22/mkjson.py", scores], cwd=T, check=True)
print(table); print(scores, len(scores))
