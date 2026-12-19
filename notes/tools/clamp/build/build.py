import sys
src = open("/Users/felixwang1020/wt-rebar/tasks/cap-exposed-rebar-stubs/rebarkit.py").read().split("\n")
def L(a, b):
    return "\n".join(src[a - 1:b]) + "\n"
helpers = L(101, 165)
assert helpers.startswith("# -- geometry (pure)") and "def _obb" in helpers, helpers[:80]
yaw = '''
def _yaw_about(quat_a, quat_b) -> float:
    """How far part b is turned from part a about a's z, anticlockwise seen from a's +z (degrees, -180..180)."""
    rel = _rotation(quat_a).T @ _rotation(quat_b)
    return math.degrees(math.atan2(rel[1, 0], rel[0, 0]))


'''
state = L(323, 337)
assert "class KitState" in state and "def _material" in state, state[:200]
author = L(338, 511)
assert author.lstrip().startswith("# -- authoring helpers") and "def wire" in author
author = author.replace("def hull(self, path, points, look, mat=None, offset=0.0008):", "def hull(self, path, points, look, mat=None, offset=0.0008, patch=0.0):")
author = author.replace("def wire(self, path, p0, p1, radius, look, mat=None, offset=0.0006):", "def wire(self, path, p0, p1, radius, look, mat=None, offset=0.0006, patch=0.0):")
assert author.count("self._collide(prim, mat, offset)\n") == 2
author = author.replace("self._collide(prim, mat, offset)\n", "self._collide(prim, mat, offset, patch)\n")
runtime = L(645, 676)
assert "def write_pose" in runtime and runtime.rstrip().endswith("getattr(asset, stem)(*kw.values())"), runtime[-200:]
kitstate = L(702, 712)
assert kitstate.startswith("def _kit_state"), kitstate[:60]
hands = L(713, 778)
assert hands.startswith("def finger_points") and "def arm_points" in hands
hooks = L(779, 906)
assert hooks.startswith("# -- hooking yam_arena") and hooks.rstrip().endswith("install()")
hooks = hooks.replace("_rebarkit_patched", "_clampkit_patched").replace("[rebarkit] joints not re-armed", "[clampkit] the joints were not re-made")
assert "        _ENV[\"env\"] = self._env\n        for fn in _STEP:" in hooks
hooks = hooks.replace("        _ENV[\"env\"] = self._env\n        for fn in _STEP:", "        _ENV[\"env\"] = self._env\n        _follow(self._env)\n        for fn in _STEP:", 1)
out = (open("head.py").read() + helpers + yaw + open("geom.py").read() + open("parts.py").read() + state + "\n" + author + "\n"
       + open("spawn.py").read() + runtime + "\n\n" + open("run.py").read() + kitstate + "\n" + hands + "\n" + hooks)
out = out.replace('FINGER_THICK = 0.012\n', 'FINGER_THICK = 0.012\nFRAME = (0.36, 0.40, 0.45)\n', 1)
open(sys.argv[1], "w").write(out)
print(len(out.split("\n")), "lines")
