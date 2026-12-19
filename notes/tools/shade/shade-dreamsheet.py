"""shade-dreamsheet.py <video.mp4> <out.png> <step,step,...>: a grid of frames from a rendered Dream-1 video."""
import sys, imageio, numpy as np
r = imageio.get_reader(sys.argv[1]); n = r.count_frames()
steps = [min(int(v), n - 1) for v in sys.argv[3].split(",")]
frames = [np.asarray(r.get_data(s)) for s in steps]
rows = [np.hstack(frames[i:i + 4]) for i in range(0, len(frames), 4)]
w = max(x.shape[1] for x in rows)
imageio.imwrite(sys.argv[2], np.vstack([np.pad(x, ((0, 0), (0, w - x.shape[1]), (0, 0))) for x in rows]))
print("frames", n)
