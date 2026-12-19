"""Fill README.md from README.tmpl.md and the copied run records.
    python fill.py <task folder> <evidence folder> <tests> <dig mm> "<dream note>"  """
import json, pathlib, re, sys
task, ev = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); tests, digmm, dream_note = sys.argv[3], sys.argv[4], sys.argv[5]
sys.path.insert(0, str(task))
import task as T
def res(name):
    p = ev / name / "result.json"
    return json.loads(p.read_text()) if p.exists() else None
def cuts(r):
    out = []
    for s, j, t, f in r.get("cuts", []):
        out.append(f"{'near' if s == '0' else 'far'} strap parted at {float(t):.1f} s with {f} N on the blade")
    return "; ".join(out) if out else "no strap cut"
def held(name):
    log = (ev / name / "cuts.txt")
    return log.read_text().strip().replace("\n", " ") if log.exists() else ""
rows = [("fA", "Scripted demo, layout A", "full score at step {steps} of 1,500; {cuts}; {held}"),
        ("fB", "The same script, layout B (carton, boards and straps 12 mm nearer)", "full score at step {steps}; {cuts}; {held}"),
        ("c_still", "Control: nothing moves", "carton strapped, cutter between its guides"),
        ("c_lift", "Control: the cutter is picked up and put back", "{cuts}"),
        ("c_one", "Control: the far strap only", "{cuts}; {held}"),
        ("c_keep", "Control: both straps cut, the cutter kept in the hand", "{cuts}; {held}; cutter never put down"),
        ("c_nohold", "Control: both straps cut with the left arm still", "{cuts}; {held}"),
        ("c_dig", f"Control: the sole sent {digmm} mm into the carton's top", "{extra}"),
        ("dream", "Dream-1, 1,500 steps", dream_note)]
lines = []
for name, label, what in rows:
    r = res(name)
    if r is None:
        lines.append(f"| {label} | not run | |"); continue
    extra = (ev / name / "note.txt").read_text().strip() if (ev / name / "note.txt").exists() else ""
    lines.append(f"| {label} | {r['task_score']} | " + what.format(steps=r.get("total_steps"), cuts=cuts(r), held=held(name), extra=extra) + " |")
a = res("fA")
s = (pathlib.Path(__file__).parent / "README.tmpl.md").read_text()
s = s.replace("@@INSTRUCTION@@", T.INSTRUCTION).replace("@@TESTS@@", tests).replace("@@DIGMM@@", digmm)
s = s.replace("@@RESULTS@@", "\n".join(lines)).replace("@@ASTEPS@@", str(a["total_steps"]) if a else "?").replace("@@ASEC@@", f"{a['total_steps'] / 20:.0f}" if a else "?")
assert "@@" not in s, re.findall(r"@@\w+@@", s)
(task / "README.md").write_text(s); print("wrote README.md", len(s))
