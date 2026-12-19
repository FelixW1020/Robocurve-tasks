"""Fill README's RESULTS_TABLE and task.json's scores from the result files in notes/submission/<slug>/."""
import json, pathlib, sys
S = pathlib.Path("/Users/felixwang1020/benchmark-tasks/notes/submission/lock-a-trailer-doors-lock-rod")
T = pathlib.Path("/Users/felixwang1020/wt-door22/tasks/lock-a-trailer-doors-lock-rod")
dream_score, dream_note = sys.argv[1], sys.argv[2]
def r(p):
    j = json.loads((S / p / "result.json").read_text()); return j, j["end"]["task"]
rows = []
for label, p in (("Scripted demo, layout A", "A"), ("Scripted demo, layout B (fixture moved, handle starting 45 degrees out)", "B")):
    j, e = r(p)
    rows.append((label, j["task_score"], f"ends at step {j['steps']} of 900; handle {e['seat_gap_mm']} mm off the hasp's face, keeper {abs(e['flip_deg']):.1f} degrees from hanging"))
ctl = (("Control: nothing moves", "still", lambda e: "handle and keeper where they started"),
       ("Control: handle swung to 10 degrees and let go", "cam", lambda e: f"handle comes to rest {e['theta_deg']:.0f} degrees out; the cam has the pin"),
       ("Control: handle swung all the way in without the lift", "nolift", lambda e: f"stops against the hasp's lip ({e['least_theta_deg']:.1f} degrees at its closest), ends {e['theta_deg']:.0f} degrees out"),
       ("Control: handle seated, keeper left up", "seat", lambda e: f"handle {e['seat_gap_mm']} mm off the hasp's face, behind the lip"),
       ("Control: everything, but the right hand stays where it pushed the keeper over", "held", lambda e: f"handle seated, keeper down, gripper {e['gripper_gap_mm']} mm from the keeper"),
       ("Control: keeper flipped down first, then the handle swung to 10 degrees", "false", lambda e: f"keeper down, handle {e['theta_deg']:.0f} degrees out: looks locked, is not"))
for label, p, note in ctl:
    j, e = r(f"controls/{p}")
    rows.append((label, j["task_score"], note(e)))
rows.append(("Dream-1, 900 steps", float(dream_score), dream_note))
table = "| Run | Score | What happened |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows)
readme = (T / "README.md").read_text()
assert "RESULTS_TABLE" in readme
(T / "README.md").write_text(readme.replace("RESULTS_TABLE", table))
tj = json.loads((T / "task.json").read_text())
tj["scores"] = f"Dream-1 run: {dream_score} ({dream_note}); demo: 1.0 (the demo video shows the overhead camera beside the right wrist camera)"
assert len(tj["scores"]) <= 300, len(tj["scores"])
(T / "task.json").write_text(json.dumps(tj, indent=2, ensure_ascii=False) + "\n")
print(table); print(tj["scores"], len(tj["scores"]))
