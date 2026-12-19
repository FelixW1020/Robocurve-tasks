import imageio, numpy as np, sys, glob
d = "/home/ubuntu/timer/dream/video/"
steps = [int(v) for v in sys.argv[1].split(",")]
rows = []
for cam in ("top_cam", "left_cam", "right_cam"):
    f = glob.glob(d + f"*{cam}.mp4")[0]
    r = imageio.get_reader(f); n = r.count_frames()
    rows.append(np.hstack([r.get_data(min(s, n - 1)) for s in steps]))
imageio.imwrite("/home/ubuntu/timer/dream/sheet.png", np.vstack(rows)); print("ok", n)
