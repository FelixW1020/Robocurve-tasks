import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/esu/{out}/result.json")) if not out.startswith("/") else json.load(open(out))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("start:", r["start"]["task"], r["start"]["cord"], r["start"]["places"])
print("step score act keys(cut,coag)mm  nose_in keys_in low  flags(hol ele tray off rel still) | R err mm gap | pencil xyz mm | cord z v gap")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h = t["task"], t["hands"]["right"]
    err = [round(x - y, 0) for x, y in zip(h["tool_mm"], h["want_mm"])]
    fl = "".join("1" if k[n] else "0" for n in ("holstered", "electrode_in", "on_tray", "off_drape", "released", "still"))
    c = t["cord"]
    cs = f"{c['z_mm']} v {c['v_max']}@{c.get('v_at')} gap {c['gap_mm']}@{c.get('gap_at')}"
    print(f"{t['step']:4d} {t['score']:.2f} {int(k['activated'])} {k['key_mm']['cut']:5.2f} {k['key_mm']['coag']:5.2f} {k['nose_in_mm']:7.1f} {k['keys_in_mm']:7.1f} {k['low_mm']:5.1f} {fl} | {err} {h['gap_mm']:.1f} tool {h['tool_mm']} | {t['places']['pencil']} | {cs}")
print("end:", r["end"]["task"], r["end"]["cord"])
