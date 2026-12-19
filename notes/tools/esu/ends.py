import json, sys
for o in sys.argv[1:]:
    r = json.load(open(f"/home/ubuntu/esu/{o}/result.json"))
    e = r["end"]["task"]
    seen = {}
    for t in r["trace"]:
        k = t["task"]
        for name, cond in (("closed", t["hands"]["right"]["gap_mm"] < 18), ("off_drape", k["off_drape"]), ("electrode_in", k["electrode_in"]),
                           ("holstered", k["holstered"]), ("on_tray", k["on_tray"]), ("score1", t["score"] == 1.0), ("score.5", t["score"] == 0.5)):
            if cond and name not in seen:
                seen[name] = t["step"]
    print(o, {k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps")})
    print("   end", {k: e[k] for k in ("activated", "fired", "fired_step", "key_max_mm", "holstered", "electrode_in", "on_tray", "off_drape", "released", "still", "nose_in_mm", "keys_in_mm", "tray_up_mm", "low_mm")})
    print("   first", seen, "cord vmax end", r["end"]["cord"]["v_max"])
