import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/box22/{out}/result.json"))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("step score | wl wr tl tr | front cap leaf | back lid fl fr ff | base mm | flags | L tip(box mm) err | R tip err")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h, f = t["task"], t["hands"], t["task"]["folds"]
    fl = "".join("1" if v else "0" for v in (k["sides_up"], *k["tabs_under"], *k["feet_in"], k["locked"], k["lid_down"], k["lid_shut"], *k["flaps_in"], k["released"], k["still"]))
    g = lambda n: f"{f[n]:5.0f}"
    print(f"{t['step']:4d} {t['score']:.2f} |{g('wall_l')}{g('wall_r')}{g('tab_l')}{g('tab_r')} |{g('front')}{g('cap')}{g('leaf')} |{g('back')}{g('lid')}{g('flap_l')}{g('flap_r')}{g('flap_f')} | {k['base_mm']} | {fl} | "
          f"{[round(v) for v in h['left']['tip_box_mm']]} {[round(v) for v in h['left']['err_mm']]} | {[round(v) for v in h['right']['tip_box_mm']]} {[round(v) for v in h['right']['err_mm']]}")
e = r["end"]["task"]
print("end:", json.dumps({k: e[k] for k in e if k != "folds"}))
