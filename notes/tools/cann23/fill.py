"""fill.py <task folder> <evidence folder>: write README.md from README.tmpl.md, the task file's numbers and the runs' result.json files."""
import json, os, pathlib, sys
os.environ.setdefault("CANN_RIG", "full")
task, ev = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
sys.path.insert(0, str(task))
import cannkit as K, task as T  # noqa: E402
here = pathlib.Path(__file__).resolve().parent
s = (here / "README.tmpl.md").read_text()
parts = json.loads((here / "parts.json").read_text())          # demo_modes, demo_steps, demo_limits, runs, runtime, limit, tests
rows = ["| Run | Score | What happened |", "|---|---|---|"]
for name, label, note in parts["runs"]:
    p = ev / name / "result.json"
    if name == "dream":
        rows.append(f"| {label} | {parts['dream_score']} | {note} |")
        continue
    if not p.exists():
        rows.append(f"| {label} | not run | {note} |")
        continue
    d = json.loads(p.read_text())
    e = d["end"]["task"]
    what = f"prongs in: {sum(e['in'])} of 2; tubes over ears: {sum(e['ears'])} of 2; slide's top {e['below_chin_mm']} mm below the chin" + ("; " + note if note else "")
    if d.get("success"):
        what = f"full score at step {d['steps']} of {parts['limit']}; " + what
    rows.append(f"| {label} | {d['task_score']} | {what} |")
rep = {"@INSTRUCTION@": T.INSTRUCTION, "@TESTS@": str(parts["tests"]), "@LIMIT@": str(parts["limit"]).replace(",", ""), "@DEMO_MODES@": parts["demo_modes"],
       "@DEMO_STEPS@": parts["demo_steps"], "@DEMO_LIMITS@": parts["demo_limits"], "@S0@": f"{1000 * T.SLACK[0]:.0f}", "@S1@": f"{1000 * T.SLACK[1]:.0f}",
       "@MID@": f"{100 * T.MIDLINE:.1f}", "@CLEAR@": f"{100 * T.CLEAR:.0f}", "@DEPTH@": f"{1000 * T.DEPTH:.0f}", "@UP@": f"{T.UP_MAX:.0f}",
       "@RESULTS@": "\n".join(rows), "@RUNTIME@": parts["runtime"], "@HX@": f"{100 * T.HEAD_AT[0]:.1f}", "@BX@": f"{100 * T.BOARD_AT[0]:.1f}", "@NX@": f"{100 * T.NOSE_AT[0]:.1f}"}
for k, v in rep.items():
    s = s.replace(k, v)
assert "@" not in s.replace("@ ", ""), [w for w in s.split() if w.startswith("@")][:5]
(task / "README.md").write_text(s)
print("README", len(s))
