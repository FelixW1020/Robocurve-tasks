import json, sys
for run in sys.argv[1:]:
    r = json.load(open(f"/home/ubuntu/guard/{run}/result.json"))
    first = {}
    grip = {}
    for t in r["trace"]:
        sc = t["score"]; k = t["task"]; h = t["hands"]
        for key, cond in (("score0.25", sc is not None and sc >= 0.25), ("score0.5", sc is not None and sc >= 0.5), ("score0.75", sc is not None and sc >= 0.75), ("score1.0", sc is not None and sc >= 1.0),
                          ("right closed on guard", h["right"]["gap_mm"] < 7), ("right flat (lean>84)", h["right"]["lean_deg"] > 84 and h["right"]["gap_mm"] < 7),
                          ("left closed on handle", h["left"]["gap_mm"] < 31), ("knife carried (z>100)", t["places"]["knife"][2] > 100),
                          ("right let go", sc is not None and sc >= 0.75 and h["right"]["gap_mm"] > 25), ("left let go", sc is not None and sc >= 0.75 and h["left"]["gap_mm"] > 50)):
            if cond and key not in first:
                first[key] = t["step"]
    e = r["end"]
    print(run, r["lot"], r["mode"], "score", r["task_score"], "success", r["success"], "steps", r["steps"], first)
    print("   end", e["task"]["edge_covered"], e["task"]["edge_from_slot_bottom_mm"], e["task"]["nearest_to_bare_edge_mm"], e["places"]["guard_on_knife_mm"], e["places"]["guard_yaw_deg"], e["task"]["why"])
