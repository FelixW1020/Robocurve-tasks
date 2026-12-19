"""guardsum.py <result.json> [every]: one line per trace entry of a knife edge-guard demo run."""
import json, sys
r = json.load(open(sys.argv[1])); every = int(sys.argv[2]) if len(sys.argv) > 2 else 4
print({k: v for k, v in r.items() if k not in ("trace", "start", "end")})
print("start", r["start"]["places"])
for t in r["trace"][::every]:
    k, h, p = t["task"], t["hands"], t["places"]
    print(f"{t['step']:5d} sc {t['score']} cov {k['edge_covered']} all {int(k['whole_edge_covered'])} seat {int(k['seated'])} mm {k['edge_from_slot_bottom_mm']} near {k['nearest_to_bare_edge_mm']} "
          f"| L {h['left']['tool_mm']} g{h['left']['gap_mm']} ln{h['left']['lean_deg']} | R {h['right']['tool_mm']} g{h['right']['gap_mm']} ln{h['right']['lean_deg']} "
          f"| knife {p['knife']} drop {p['knife_tip_drop_mm']} up {p['knife_edge_up_deg']} | guard {p['guard']} on {p['guard_on_knife_mm']} yaw {p['guard_yaw_deg']} roll {p.get('guard_roll_deg')} pitch {p.get('guard_pitch_deg')}")
print("end", r["end"])
