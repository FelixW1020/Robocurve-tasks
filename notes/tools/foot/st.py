import numpy as np
from yam_arena import station
print("BASES", station.BASES, "TABLE_TOP", station.TABLE_TOP, "SIZE", station.TABLE_SIZE, "CENTER", station.TABLE_CENTER)
c = station.top_camera("calibrated"); print("top cam pos", c.pos if hasattr(c,'pos') else c)
print(station.camera_stand(c))
from yam_arena.ik import quat_xyzw_to_matrix
