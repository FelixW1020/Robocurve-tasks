"""Head-form and helmet geometry for the offline gate (head frame: origin at the base's centre, +x = face, z up; metres)."""
import math
import numpy as np

# (z, half-width, front x, back x): a 28 cm polystyrene head, 53.4 cm round at the brow
HEAD = ((0.000, 0.058, 0.050, -0.055), (0.050, 0.048, 0.045, -0.050), (0.080, 0.055, 0.060, -0.055),
        (0.095, 0.060, 0.085, -0.062), (0.120, 0.065, 0.090, -0.070), (0.150, 0.072, 0.095, -0.085),
        (0.190, 0.076, 0.092, -0.095), (0.230, 0.072, 0.078, -0.090), (0.260, 0.055, 0.050, -0.065),
        (0.280, 0.010, -0.005, -0.015))

def ring(z, hw, xf, xb, n=24):
    cx, a = (xf + xb) / 2, (xf - xb) / 2
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.column_stack([cx + a * np.cos(t), hw * np.sin(t), np.full(n, z)])

def head_points(n=24):
    return np.vstack([ring(*s, n=n) for s in HEAD])

def to_world(p, hx, face=(-1.0, 0.0)):
    """Head frame to table frame: the head's base centre at (hx + 0.01, 0), face toward the robot (-x)."""
    q = np.array(p, float).copy()
    q[:, 0] = hx - np.asarray(p)[:, 0]
    q[:, 1] = -np.asarray(p)[:, 1]
    return q
