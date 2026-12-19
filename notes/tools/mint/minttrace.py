"""minttrace.py <run dir> [from] [to] [every]: the trace, one line per entry: where the box is against the left tool point."""
import json, sys
import numpy as np
r = json.load(open(sys.argv[1] + "/result.json"))
a, b, n = (int(sys.argv[k]) if len(sys.argv) > k else d for k, d in ((2, 0), (3, 10**6), (4, 1)))
for t in r["trace"][::n]:
    if not a <= t["step"] <= b:
        continue
    box, L, R = np.array(t["box"][:3]), np.array(t["hands"]["left"]["tool_mm"]), np.array(t["hands"]["right"]["tool_mm"])
    k = t["task"]
    print(f"{t['step']:5d} {t['phase'][:16]:16s} box {box.round(1)} tilt {t['box'][3]:5.1f} yaw {t['box'][4] if len(t['box']) > 4 else 0:5.1f} L-box {(L - box).round(1)} |{np.linalg.norm(L - box):5.1f}| Lgap {t['hands']['left']['gap_mm']:5.1f} R {R.round(1)} off {t['hands']['left'].get('off_deg')} {t['hands']['right'].get('off_deg')} lid {k['lid_deg']:6.1f} box {k['in_box']} dish {k['in_dish']} sp {k['spilled']} sc {t['score']}")
