"""Fill the README template from the runs' result files. usage: fill.py <submission dir> <task dir> <dream minutes> <dream note>"""
import json, sys, glob, os

D, TASK, DREAM_MIN = sys.argv[1], sys.argv[2], sys.argv[3]
here = os.path.dirname(os.path.abspath(__file__))
tmpl = open(os.path.join(here, "README.tmpl")).read()


def res(r):
    return json.load(open(f"{D}/{r}/result.json"))


def marks(d):
    prev, out = None, {}
    for t in d["trace"]:
        if t["score"] != prev:
            out[t["score"]] = t["step"]
            prev = t["score"]
    return out


def first(d, key):
    for t in d["trace"]:
        if t["task"][key]:
            return t["step"]


A, B = res("A"), res("B")
ma, mb = marks(A), marks(B)
assert A["task_score"] == 1.0 and B["task_score"] == 1.0 and A["success"] and B["success"]
tiltA = max(t["task"]["tilt_deg"] for t in A["trace"] if t["step"] > 640)
tiltB = max(t["task"]["tilt_deg"] for t in B["trace"] if t["step"] > 640)
offA = [t["task"]["off_axis_mm"] for t in A["trace"] if t["task"]["in_tube"] and not t["task"]["taken"]]
demo = f"""| Step (layout A) | What happens |
|---|---|
| 120 | The left hand, leaning 30 degrees down, has closed on the vial's body. |
| {ma[0.25]} | The vial has been let go over the carrier's mouth, 12 mm to the side away from the open lid, and is in: 0.25. |
| 420 | The right hand, coming from the right and leaning 15 degrees down, has closed round the carrier's body between its rings. |
| 505 | The left hand's closed fingertip is on the lid's rim. |
| {ma[0.5]} | It has followed the rim round the pin; the lid is over its catch's bump and held: 0.5. |
| 730 | The carrier has been lifted and brought under the send tube, its top 2 cm below the collar. The left hand has moved aside and points its wrist camera at the tube's mouth. |
| {ma[0.75]} | The carrier's top is 2 cm up the send tube: 0.75. |
| {first(A, 'taken')} | Its top is 7 cm up: the station takes it. |
| {ma[1.0]} | The right hand has opened and is 3 cm clear: 1.0. |
| {A['steps']} | Full score has held for 1 s: the trial ends as a success. |

Layout B: 0.25 at step {mb[0.25]}, 0.5 at {mb[0.5]}, 0.75 at {mb[0.75]}, 1.0 at {mb[1.0]}, success at {B['steps']}. Steps are read from a
trace kept every five steps. While it was carried the carrier stayed within {max(tiltA, tiltB):.1f} degrees of upright, and its top was
{max(offA):.0f} mm or less from the tube's axis as it went in (layout A).

Three things the demo's moves are chosen for, all found in the simulator:

- A straight push on the lid's edge jams it: the rim slides along the finger and that friction turns the lid back
  against its pin. The fingertip has to follow the rim round the pin.
- The right hand comes at the carrier from the right, turned 70 degrees from straight ahead, so that the left arm
  can reach the lid across the front of the carrier (the arms pass 6.5 cm apart by the offline check; with the right
  hand straight on they came within 2 mm).
- Under the carrier's weight the right hand sags by about 2 cm and droops by 3 to 5 degrees, which would put the
  carrier's top about 2 cm off the tube's axis (a run without the correction jammed on the collar). The demo corrects both from the hand's own measured pose."""

rows = []
for r, label in (("still", "`--mode still`"), ("vial", "`--mode vial` (the vial is put in; nothing else)"),
                 ("lid", "`--mode lid` (vial in, carrier held, lid shut; the carrier is left on the counter)"),
                 ("held", "`--mode held` (everything, but the hand keeps hold of the loaded carrier)"),
                 ("open", "`--mode open` (the lid is swung only to 12 degrees from shut, short of its catch, and the carrier is loaded)"),
                 ("empty", "`--mode empty` (lid shut and carrier loaded, without the vial)"),
                 ("loose", "`--mode loose` (vial in; the lid is pushed without the other hand on the carrier)")):
    d = res(f"controls/{r}")
    e = d["end"]["task"]
    if r == "still":
        what = f"Nothing moves ({d['steps']} steps)."
    elif r == "vial":
        what = f"The vial is in the carrier from step {marks(d)[0.25]}; the lid is still open."
    elif r == "lid":
        what = f"The lid is secured from step {marks(d)[0.5]}; the carrier stands on the counter."
    elif r == "held":
        what = f"The station has the carrier (top {e['top_up_mm'] / 10:.1f} cm up the tube), but the gripper is still round it."
    elif r == "open":
        what = ("The carrier's top entered the send tube with the lid " + e["broken"].split("lid ")[1].split(" at")[0]
                + f": the trial is void from step {e['broken'].split('step ')[1]}. The station took the carrier all the same.")
    elif r == "empty":
        what = "The station takes the carrier, lid shut, but the vial is still on the counter."
    else:
        tilt = max(t["task"]["tilt_deg"] for t in d["trace"])
        low = min(t["task"]["lid_deg"] for t in d["trace"])
        what = (f"The carrier rocks under the push (up to {tilt:.1f} degrees) and the lid stops {low:.0f} degrees from shut, short of the "
                f"top of its catch's bump, and springs back to {e['lid_deg']:.0f}.")
    rows.append(f"| {label} | {d['task_score']} | {what} |")
half = res("controls/loose_half_bump")
controls = ("All on layout A.\n\n| Run | Score | What happened |\n|---|---|---|\n" + "\n".join(rows)
            + f"\n\nOne more run, made with the lid's catch set half as stiff (a bump of 0.03 N m): `--mode loose` then scored "
              f"{half['task_score']}, the lid shut on a carrier standing free. See \"What the simulation simplifies\".")

log = json.load(open(glob.glob(f"{D}/dream/adhoc_*.json")[0]))
score = log["results"]["metrics"]["task_score"]
assert log["eval"]["max_steps"] == 1300
dream = (f"One run, 1,300 steps, layout A, after a 200-step test (also 0.0): **{score}**. " + open(os.path.join(here, "dream_note.txt")).read().strip())

nt = sum(1 for line in open(f"{TASK}/test_scoring.py") if line.startswith("def test_"))
out = (tmpl.replace("{NTESTS}", str(nt)).replace("{LIMIT_RAW}", "1300").replace("{LIMIT_S}", "65").replace("{LIMIT}", "1,300")
       .replace("{TIMING}", f"about 3 minutes for the demo ({A['steps']} steps, with start-up) run alone; {DREAM_MIN} minutes for the "
                            "1,300-step Dream-1 run with three demo runs sharing the GPU.")
       .replace("{CAMERA_NOTE}", "the demo video and the setup picture show the left wrist camera beside the overhead one")
       .replace("{DEMO_TABLE}", demo).replace("{CONTROL_TABLE}", controls).replace("{DREAM}", dream))
assert "{" not in out.replace("{id}", ""), [l for l in out.split("\n") if "{" in l][:3]
open(f"{TASK}/README.md", "w").write(out)
print("README written;", nt, "tests;", "A", ma, A["steps"], "B", mb, B["steps"], "dream", score)
