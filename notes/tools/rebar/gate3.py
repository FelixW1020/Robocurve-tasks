"""Plate clearance at pickup when the hand is 10 degrees off square to the neck (5 for the level hand's rise and 5 for
the cap's turn in the fingers)."""
import math, sys
import numpy as np
from gate import *
arm = "right"
for delta in (5.0, 8.0, 10.0, 12.0):
    lean0 = 30.0 - delta
    a = math.radians(30.0)
    pick = (0.17 + GRIP * math.cos(a), -0.15, 0.0156 + GRIP * math.sin(a))
    report(f"pick delta {delta:4.1f}", arm, pick, lean0, delta)
