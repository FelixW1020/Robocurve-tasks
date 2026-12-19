"""shade-sheet.py <run> <camera> <step,step,...>: a row of frames from a demo video, saved as sheet_<camera>.png."""
import sys, imageio, numpy as np
run, cam, steps = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(",")]
r = imageio.get_reader(f"/home/ubuntu/shade/{run}/demo_{cam}.mp4")
frames = [np.asarray(r.get_data(s)) for s in steps]
rows = [np.hstack(frames[i:i + 3]) for i in range(0, len(frames), 3)]
w = max(x.shape[1] for x in rows)
rows = [np.pad(x, ((0, 0), (0, w - x.shape[1]), (0, 0))) for x in rows]
imageio.imwrite(f"/home/ubuntu/shade/{run}/sheet_{cam}.png", np.vstack(rows))
