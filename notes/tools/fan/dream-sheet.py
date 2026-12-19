"""dream-sheet.py <video dir> <out.png> <step,...>: tile frames of the top and wrist camera videos of a Dream-1 run."""
import glob, sys
import imageio.v2 as imageio
import numpy as np

vdir, out, steps = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",")]
rows = []
for cam in ("top_cam", "left_cam", "right_cam"):
    files = sorted(glob.glob("%s/*%s*.mp4" % (vdir, cam)))
    if not files:
        continue
    rd = imageio.get_reader(files[0])
    n = rd.count_frames()
    rows.append(np.concatenate([rd.get_data(min(s, n - 1)) for s in steps], axis=1))
    print(cam, files[0].split("/")[-1], n, "frames")
imageio.imwrite(out, np.concatenate(rows, axis=0))
