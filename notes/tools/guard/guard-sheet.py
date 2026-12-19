"""guard-sheet.py <run> <cams,comma> <steps,comma> [tile width]: frames of a demo run's videos side by side."""
import imageio, numpy as np, sys
out, cams, steps = sys.argv[1], sys.argv[2].split(","), [int(v) for v in sys.argv[3].split(",")]
rows = []
for cam in cams:
    r = imageio.get_reader(f"/home/ubuntu/guard/{out}/demo_{cam}.mp4"); n = r.count_frames()
    rows.append(np.hstack([r.get_data(min(s, n - 1)) for s in steps]))
imageio.imwrite(f"/home/ubuntu/guard/{out}/sheet.png", np.vstack(rows))
print("ok", n)
