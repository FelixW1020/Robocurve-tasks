"""Parts for the nasal-cannula task: a training head with nostrils and ears, a board the cannula lies on, and the
cannula itself.

What a task file can list in ``OBJECTS`` (all are Box subclasses so the loader accepts them):

``Solid``    A rigid thing made of convex pieces: ``kind`` "head" (fixed: the training head on its neck, facing the
             robot; ``pos`` is the point on the table under its axis; the face looks along -x) or "board" (fixed: a
             length of lumber; ``pos`` is the point on the table under its middle, ``size`` its x, y, z) or "slider"
             (free: the cannula's slide ring; ``pos`` is its middle).
``Lariat``   The cannula's head loop and the first part of its supply tube, one articulation: the nosepiece (root) with its two prongs, a tube from each of
             its ends (chains of short round-ended links on joints that bend and twist but do not stretch,
             each with a spring back to the shape it starts in; twist is sprung too), and the junction the two tubes meet in. ``pos`` is the
             nosepiece's middle; its local x runs along the nosepiece toward the robot's left, its prongs point along
             local -y.

Every shape is built from numbers in NumPy when the task file is read, so the same numbers serve the scene, the
scoring and the offline checks. Isaac Sim is reached only when the scene is built.

The structure follows the kits used by tasks already in this repository (Box subclasses so the loader accepts the
parts, custom spawners, a cable as an articulation of capsule links, hooks installed through ``sys.meta_path``).
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import math
import sys
from dataclasses import dataclass, field

import numpy as np
from yam_arena.task_file import Box, ObjectState

# -- the head (m), in its own frame: origin on the table under its axis, the face looking along -x, y to its right ----------
# (z, half-width, front, back) of oval sections; every size is an estimate for a life-size adult display head.
NECK_R, NECK_TOP = 0.050, 0.125
HEAD = ((0.125, 0.036, -0.090, 0.055), (0.140, 0.052, -0.094, 0.068), (0.160, 0.064, -0.093, 0.080),
        (0.180, 0.069, -0.090, 0.090), (0.200, 0.070, -0.090, 0.097), (0.225, 0.072, -0.093, 0.100),
        (0.255, 0.070, -0.086, 0.096), (0.285, 0.060, -0.065, 0.080), (0.305, 0.036, -0.030, 0.045),
        (0.312, 0.010, -0.005, 0.010))
N_RING = 16
CHIN_Z, CHIN_X = 0.125, -0.090          # the chin's underside, and its point
CROWN = HEAD[-1][0]
# the nose: its underside, the roof of the nostrils, the tip, the bridge
NOSE_Z0, NOSE_Z1, NOSE_TOP = 0.153, 0.163, 0.203
NOSE_TIP, NOSE_BACK, NOSE_HW = -0.111, -0.093, 0.017
NOSTRIL_X = (-0.107, -0.093)            # each nostril: front to back (its back wall is the face)
NOSTRIL_Y = (0.003, 0.012)              # ... from the septum out (mirrored for the other one)
# each ear (the +y one; the other is its mirror): the root it grows from, and the pinna standing out from it
EAR_ROOT = ((-0.021, 0.003), (0.066, 0.083), (0.150, 0.197))    # x, y, z ranges
PINNA_X, PINNA_Z = (-0.021, 0.019), (0.148, 0.212)
PINNA_Y0, PINNA_Y1, PINNA_T = 0.080, 0.093, 0.006              # inner face at its front edge and at its rear edge; thickness
SKIN, WOODC, TUBE, SLIDER_C = (0.87, 0.72, 0.62), (0.78, 0.64, 0.46), (0.72, 0.90, 0.84), (0.25, 0.55, 0.50)

# -- the cannula's head loop (m): estimates for an adult curved-prong cannula ---------------------------------------------------
R_TUBE = 0.002                           # the two head tubes: 4 mm across
SEG, N_SIDE = 0.020, 27                  # each tube: 27 links of 20 mm, 54 cm from the nosepiece to the junction
SUP, N_SUP, R_SUP = 0.030, 7, 0.0025     # the first 21 cm of the supply tube: 7 links of 30 mm, 5 mm across
SUP_DIR = (-0.862, -0.506)               # the way it leaves the junction as the loop lies (nosepiece frame)
CLIP = 4                                 # the supply link held by the tubing clip (its middle is 14.1 cm from the junction)
BAR = (0.040, 0.006, 0.006)              # the nosepiece: long, deep, high
PRONG_R, PRONG_L, PRONG_GAP = 0.0025, 0.010, 0.015   # each prong: 5 mm across, 10 mm proud of the nosepiece, 15 mm apart
WYE = (0.012, 0.008, 0.004)
TUBE_OFF = 0.0023                        # each tube enters the junction this far from its middle
EI = 1.6e-4                              # N m2: bending stiffness of a 4 x 2.5 mm soft PVC tube (E about 15 MPa), an estimate
BEND_K, BEND_D, ARMATURE, MAX_BEND = EI / SEG, 0.0010, 5e-6, 1.3
SEG_MASS, BAR_MASS, WYE_MASS, SUP_MASS = 0.0096 * SEG, 0.0015, 0.0010, 0.015 * SUP     # what the parts weigh (kg)
SEG_SOLVE, BAR_SOLVE, WYE_SOLVE, SUP_SOLVE = 0.0006, 0.0030, 0.0030, 0.0012       # the mass the solver is given (the extra is carried, see _carry)
SLIDER_SOLVE = 0.0030
STRAIGHT, TURN, TURN2, FINAL = 11, 2, 2, 1   # the loop as it lies: links straight out, a hairpin, the run back, a turn, and into the junction
TUBE_FRICTION = (0.9, 0.8)               # soft PVC on skin, wood and rubber (an estimate)
SMOOTH = (0.9, 0.8)                      # vinyl skin and sawn wood against soft PVC (an estimate)

SLIDER = (0.014, 0.007, 0.008)           # the slide ring: wide (across both tubes), deep, high
SLOT = (0.0092, 0.0046)                  # its slot
SLIDER_MASS = 0.0006


# -- geometry (pure) -------------------------------------------------------------------------------------------------
def hull_faces(points: np.ndarray, eps: float = 1e-7) -> list:
    """The faces of the convex hull of ``points`` (4 to about 40 of them): each a list of point indices, wound
    counter-clockwise seen from outside. Brute force over triples; coplanar triangles are merged into one polygon."""
    p = np.asarray(points, float)
    n = len(p)
    centre = p.mean(0)
    planes: dict = {}
    for i in range(n - 2):
        for j in range(i + 1, n - 1):
            e1 = p[j] - p[i]
            for k in range(j + 1, n):
                nrm = np.cross(e1, p[k] - p[i])
                size = float(np.linalg.norm(nrm))
                if size < 1e-12:
                    continue
                nrm = nrm / size
                d = (p - p[i]) @ nrm
                if d.max() > eps and d.min() < -eps:
                    continue
                if d.max() > eps:
                    nrm = -nrm
                key = tuple(np.round(np.r_[nrm, nrm @ p[i]], 5))
                planes.setdefault(key, (nrm, set()))[1].update((i, j, k))
    faces = []
    for nrm, idx in planes.values():
        idx = sorted(idx)
        c = p[idx].mean(0)
        u = p[idx[0]] - c
        u /= np.linalg.norm(u)
        v = np.cross(nrm, u)
        ang = [math.atan2((p[m] - c) @ v, (p[m] - c) @ u) for m in idx]
        order = [m for _, m in sorted(zip(ang, idx))]
        if nrm @ (c - centre) < 0:
            order = order[::-1]
        faces.append(order)
    return faces


def rotation(q) -> np.ndarray:
    """Rotation matrix of a quaternion (x, y, z, w)."""
    x, y, z, w = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def quat_of(rot) -> tuple:
    """Quaternion (x, y, z, w) of a rotation matrix."""
    m = np.asarray(rot, float)
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s)
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = (0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s)
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = ((m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s)
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = ((m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s, (m[1, 0] - m[0, 1]) / s)
    return tuple(float(v) for v in q)


def slab(lo, hi) -> np.ndarray:
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)


def ring(z: float, hw: float, xf: float, xb: float, n: int = N_RING) -> np.ndarray:
    """One oval section of the head in its own frame."""
    cx, a = (xf + xb) / 2, (xb - xf) / 2
    t = 2 * math.pi * (np.arange(n) + 0.5) / n
    return np.column_stack([cx + a * np.cos(t), hw * np.sin(t), np.full(n, z)])


def head_half_width(z: float) -> float:
    """The head's half-width at height ``z`` (between its sections)."""
    zs, hw = [r[0] for r in HEAD], [r[1] for r in HEAD]
    return float(np.interp(z, zs, hw))


def nostril_box(side: float) -> tuple:
    """(low corner, high corner) of the nostril on the +y (side 1) or -y (side -1) half, in the head's frame."""
    ys = sorted((side * NOSTRIL_Y[0], side * NOSTRIL_Y[1]))
    return np.array([NOSTRIL_X[0], ys[0], NOSE_Z0]), np.array([NOSTRIL_X[1], ys[1], NOSE_Z1])


def ear_pieces(side: float) -> list:
    (x0, x1), (y0, y1), (z0, z1) = EAR_ROOT
    root = slab((x0, y0, z0), (x1, y1, z1))
    pinna = np.array([[x, y, z] for x, ya in ((PINNA_X[0], PINNA_Y0), (PINNA_X[1], PINNA_Y1))
                      for y in (ya, ya + PINNA_T) for z in PINNA_Z], float)
    out = []
    for pts in (root, pinna):
        p = pts.copy()
        p[:, 1] *= side
        out.append((p, SKIN))
    return out


def head_pieces() -> list:
    """The head as (points, colour) convex pieces in its own frame."""
    out = [(np.vstack([ring(0.0, NECK_R, -NECK_R, NECK_R), ring(NECK_TOP + 0.01, NECK_R, -NECK_R, NECK_R)]), SKIN)]
    for lo, hi in zip(HEAD[:-1], HEAD[1:]):
        out.append((np.vstack([ring(*lo), ring(*hi)]), SKIN))
    hw = NOSE_HW
    dorsum = np.array([[NOSE_TIP + 0.001, -hw, NOSE_Z1], [NOSE_TIP + 0.001, hw, NOSE_Z1], [NOSE_BACK + 0.002, -hw, NOSE_Z1],
                       [NOSE_BACK + 0.002, hw, NOSE_Z1], [NOSE_BACK - 0.0015, -0.004, NOSE_TOP], [NOSE_BACK - 0.0015, 0.004, NOSE_TOP],
                       [NOSE_BACK + 0.002, -0.004, NOSE_TOP], [NOSE_BACK + 0.002, 0.004, NOSE_TOP]])
    out.append((dorsum, SKIN))
    out.append((slab((NOSE_TIP, -hw, NOSE_Z0), (NOSTRIL_X[0], hw, NOSE_Z1)), SKIN))                       # the tip
    out.append((slab((NOSTRIL_X[0], -NOSTRIL_Y[0], NOSE_Z0), (NOSE_BACK + 0.002, NOSTRIL_Y[0], NOSE_Z1)), SKIN))   # the septum
    for s in (1.0, -1.0):
        ys = sorted((s * NOSTRIL_Y[1], s * hw))
        out.append((slab((NOSTRIL_X[0], ys[0], NOSE_Z0), (NOSE_BACK + 0.002, ys[1], NOSE_Z1)), SKIN))   # the wings
        out.extend(ear_pieces(s))
    return out


def minimal_turn(a, b) -> np.ndarray:
    """The smallest rotation taking unit vector ``a`` onto unit vector ``b``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    v = np.cross(a, b)
    s, c = float(np.linalg.norm(v)), float(a @ b)
    if s < 1e-12:
        return np.eye(3)
    k = v / s
    kx = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + s * kx + (1.0 - c) * (kx @ kx)


def _side_headings(delta: float, drop: float) -> list:
    """Unit headings of one tube's links as the loop lies (in the nosepiece's frame, for the +x tube): straight out,
    a hairpin turning ``delta`` rad a link toward +y, the run back, a turn the other way, and the last links along +y
    into the junction beside the other tube. Past the board's end the links slope down by ``drop`` in all."""
    n_down = N_SIDE - STRAIGHT
    phi = math.asin(drop / (n_down * SEG))
    alpha_max = delta * TURN
    back = (alpha_max - math.pi / 2) / TURN2
    out, alpha = [], 0.0
    for i in range(N_SIDE):
        if STRAIGHT <= i < STRAIGHT + TURN:
            alpha += delta
        elif N_SIDE - FINAL - TURN2 <= i < N_SIDE - FINAL:
            alpha -= back
        elif i >= N_SIDE - FINAL:
            alpha = math.pi / 2
        p = phi if i >= STRAIGHT else 0.0
        out.append(np.array([math.cos(alpha) * math.cos(p), math.sin(alpha) * math.cos(p), -math.sin(p)]))
    return out


def _side_end(delta: float, drop: float) -> np.ndarray:
    p = np.array([BAR[0] / 2, 0.0, 0.0])
    for h in _side_headings(delta, drop):
        p = p + SEG * h
    return p


def lariat_layout(drop: float) -> dict:
    """Where every part of the head loop starts, in the nosepiece's frame: name -> (position, rotation matrix). The
    two tubes run straight out along the nosepiece's line, turn back toward +y and come into the junction side by
    side, ``drop`` lower than the nosepiece. ``L0`` .. are the links of the +x tube from the nosepiece on, ``R0`` ..
    of the -x tube."""
    lo, hi = math.radians(46.0), math.radians(100.0)
    for _ in range(60):                                # the turn a link that brings the tube's end back to the middle
        mid = (lo + hi) / 2
        if _side_end(mid, drop)[0] > TUBE_OFF:
            lo = mid
        else:
            hi = mid
    delta = (lo + hi) / 2
    out = {"nose": (np.zeros(3), np.eye(3))}
    for tag, mirror in (("L", 1.0), ("R", -1.0)):
        p = np.array([BAR[0] / 2, 0.0, 0.0])
        rot, prev = np.eye(3), np.array([1.0, 0.0, 0.0])
        for i, h in enumerate(_side_headings(delta, drop)):
            rot = minimal_turn(prev, h) @ rot
            prev = h
            c = p + SEG / 2 * h
            p = p + SEG * h
            if mirror > 0:
                out[f"{tag}{i}"] = (c, rot.copy())
            else:                                          # the mirror image in the plane x = 0, turned so that its x runs along the tube
                m = np.diag([-1.0, 1.0, 1.0])
                r = m @ rot @ m @ np.diag([-1.0, -1.0, 1.0])
                out[f"{tag}{i}"] = (m @ c, r)
        if mirror > 0:
            out["wye"] = (np.array([0.0, p[1] + WYE[1] / 2, p[2]]), np.eye(3))
            hs = np.array([SUP_DIR[0], SUP_DIR[1], 0.0]) / math.hypot(*SUP_DIR)      # the supply tube runs to its clip
            turn = np.column_stack([hs, [-hs[1], hs[0], 0.0], [0.0, 0.0, 1.0]])
            for k in range(N_SUP):
                out[f"S{k}"] = (out["wye"][0] + hs * (WYE[0] / 2 + SUP * (k + 0.5)), turn.copy())
            out["slider"] = (np.array([0.0, p[1] - SEG / 2, p[2]]), np.column_stack([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]))
    return out


def prong_tips(nose_pos, nose_quat) -> list:
    """World positions of the two prongs' tips (+x one first) and the direction the prongs point."""
    r = rotation(nose_quat)
    reach = BAR[1] / 2 + PRONG_L
    return [np.asarray(nose_pos, float) + r @ np.array([s * PRONG_GAP / 2, -reach, 0.0]) for s in (1.0, -1.0)], -r[:, 1]


def in_head(point, head_pos) -> np.ndarray:
    return np.asarray(point, float) - np.asarray(head_pos, float)


def prong_fit(nose_pos, nose_quat, head_pos) -> dict:
    """How the prongs sit: for each nostril (+y first) whether a prong's tip is inside it and how deep (m above the
    nose's underside), and the angle (deg) between the way the prongs point and straight up."""
    tips, way = prong_tips(nose_pos, nose_quat)
    out = {"up_deg": math.degrees(math.acos(max(-1.0, min(1.0, float(way[2]))))), "back": float(way[0]), "in": [], "depth": []}
    for side in (1.0, -1.0):
        lo, hi = nostril_box(side)
        best, deep = False, 0.0
        for t in tips:
            q = in_head(t, head_pos)
            if lo[0] <= q[0] <= hi[0] and lo[1] <= q[1] <= hi[1] and q[2] >= lo[2]:
                best, deep = True, max(deep, float(q[2] - lo[2]))
        out["in"].append(best)
        out["depth"].append(deep)
    return out


OVER = ((-0.026, 0.008), (0.062, 0.092), (EAR_ROOT[2][1] - 0.001, EAR_ROOT[2][1] + 0.013))     # on top of the ear's root
BEHIND = ((0.003, 0.050), (0.050, 0.099), (0.110, EAR_ROOT[2][1] - 0.008))                    # down behind it


def _inside(q, box, side: float) -> bool:
    y = side * q[1]
    return box[0][0] <= q[0] <= box[0][1] and box[1][0] <= y <= box[1][1] and box[2][0] <= q[2] <= box[2][1]


def ear_fit(points, head_pos, side: float) -> dict:
    """Is a tube (its links' middles in order from the nosepiece) over this ear: some link on top of the ear's root,
    inside the pinna, and a later link down behind the ear."""
    over = behind = None
    for i, p in enumerate(points):
        q = in_head(p, head_pos)
        if over is None and _inside(q, OVER, side):
            over = i
        if over is not None and i > over and _inside(q, BEHIND, side):
            behind = i
            break
    return {"over": over, "behind": behind, "on": over is not None and behind is not None}


# -- task-file objects -------------------------------------------------------------------------------------------------
class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")

    @property
    def free(self) -> bool:
        return False


@dataclass(frozen=True)
class Solid(_Part):
    kind: str = "head"
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Lariat(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    drop: float = 0.0                    # how far below the nosepiece the junction starts
    clip: bool = True                    # the supply tube is held by a tubing clip 14 cm from the junction
    meta: dict = field(default_factory=dict, compare=False, hash=False)


@dataclass(frozen=True)
class KitState(ObjectState):
    pass


@dataclass(frozen=True)
class LariatState(ObjectState):
    """``pos``/``quat_xyzw`` are the nosepiece's; ``left`` and ``right`` the links' middles of the +y and -y tube at the
    start, in order from the nosepiece; ``wye`` the junction; ``speed`` the fastest part (m/s)."""

    left: np.ndarray = None
    right: np.ndarray = None
    wye: np.ndarray = None
    supply: np.ndarray = None
    speed: float = 0.0


# -- authoring helpers -----------------------------------------------------------------------------------------------
def _material(sim_utils, sf, df, combine="average"):
    try:
        return sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df, friction_combine_mode=combine)
    except TypeError:
        return sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df)


class _Author:
    def __init__(self, prim_path, translation, orientation):
        import isaaclab.sim as sim_utils
        from isaaclab.sim.utils.stage import get_current_stage
        from pxr import Gf, UsdGeom

        self.sim_utils, self.Gf, self.UsdGeom = sim_utils, Gf, UsdGeom
        self.stage = get_current_stage()
        self.path = prim_path
        double = UsdGeom.XformOp.PrecisionDouble
        root = UsdGeom.Xform.Define(self.stage, prim_path)
        root.AddTranslateOp(precision=double).Set(Gf.Vec3d(*(translation or (0.0, 0.0, 0.0))))
        x, y, z, w = orientation if orientation is not None else (0.0, 0.0, 0.0, 1.0)
        root.AddOrientOp(precision=double).Set(Gf.Quatd(w, x, y, z))
        self.root = root.GetPrim()
        self.looks, self.mats = {}, {}

    def look(self, color, rough=0.6, metal=0.0) -> str:
        from yam_arena.station import linear_rgb

        key = (tuple(color), rough, metal)
        if key not in self.looks:
            path = f"{self.path}/Looks/v{len(self.looks)}"
            vis = self.sim_utils.PreviewSurfaceCfg(diffuse_color=linear_rgb(color), roughness=rough, metallic=metal)
            vis.func(path, vis)
            self.looks[key] = path
        return self.looks[key]

    def mat(self, key, sf, df, combine="average") -> str:
        if key not in self.mats:
            path = f"{self.path}/Looks/phys_{key}"
            pm = _material(self.sim_utils, sf, df, combine)
            pm.func(path, pm)
            self.mats[key] = path
        return self.mats[key]

    def body(self, path, mass, lin_damp=0.05, ang_damp=0.1, iterations=None, fixed=False, pose=None):
        from pxr import PhysxSchema, UsdPhysics

        xf = self.UsdGeom.Xform.Define(self.stage, path)
        if pose is not None:
            double = self.UsdGeom.XformOp.PrecisionDouble
            p, r = pose
            x, y, z, w = quat_of(r)
            xf.AddTranslateOp(precision=double).Set(self.Gf.Vec3d(*(float(v) for v in p)))
            xf.AddOrientOp(precision=double).Set(self.Gf.Quatd(w, x, y, z))
        prim = xf.GetPrim()
        rigid = UsdPhysics.RigidBodyAPI.Apply(prim)
        if fixed:
            rigid.CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(float(mass))
        rb = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
        rb.CreateMaxDepenetrationVelocityAttr(0.5)
        rb.CreateLinearDampingAttr(lin_damp)
        rb.CreateAngularDampingAttr(ang_damp)
        rb.CreateSleepThresholdAttr(0.0)
        if iterations:
            rb.CreateSolverPositionIterationCountAttr(int(iterations))
            rb.CreateSolverVelocityIterationCountAttr(4)
        return prim

    def _collide(self, prim, mat, offset):
        from isaaclab.sim.utils import bind_physics_material
        from pxr import PhysxSchema, UsdPhysics

        UsdPhysics.CollisionAPI.Apply(prim)
        cp = PhysxSchema.PhysxCollisionAPI.Apply(prim)
        cp.CreateContactOffsetAttr(offset)
        cp.CreateRestOffsetAttr(0.0)
        bind_physics_material(str(prim.GetPath()), mat, stage=self.stage)

    def hull(self, path, points, look, mat=None, offset=0.001):
        """A convex piece: drawn as its hull's faces, and a convex-hull collider if ``mat`` is given."""
        from isaaclab.sim.utils import bind_visual_material
        from pxr import UsdPhysics, Vt

        pts = np.asarray(points, float)
        faces = hull_faces(pts)
        mesh = self.UsdGeom.Mesh.Define(self.stage, path)
        mesh.CreatePointsAttr(Vt.Vec3fArray([self.Gf.Vec3f(*(float(v) for v in p)) for p in pts]))
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray([len(f) for f in faces]))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray([int(i) for f in faces for i in f]))
        mesh.CreateSubdivisionSchemeAttr("none")
        mesh.CreateDoubleSidedAttr(True)
        prim = mesh.GetPrim()
        if look:
            bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset)
            UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr("convexHull")
        return prim

    def box(self, path, lo, hi, look, mat, offset=0.001):
        from isaaclab.sim.utils import bind_visual_material

        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        cube = self.UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        cube.AddTranslateOp().Set(self.Gf.Vec3f(*(float(v) for v in (lo + hi) / 2)))
        cube.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in (hi - lo))))
        prim = cube.GetPrim()
        bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset)
        return prim

    def capsule(self, path, axis, length, radius, look, mat, at=(0.0, 0.0, 0.0), offset=0.001):
        from isaaclab.sim.utils import bind_visual_material

        cap = self.UsdGeom.Capsule.Define(self.stage, path)
        cap.CreateAxisAttr(axis)
        cap.CreateHeightAttr(float(length))
        cap.CreateRadiusAttr(float(radius))
        if any(at):
            cap.AddTranslateOp().Set(self.Gf.Vec3f(*(float(v) for v in at)))
        prim = cap.GetPrim()
        bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset)
        return prim


_SPECS: dict = {}
_PATHS: dict = {}


def slider_boxes() -> list:
    """The slide ring as four (low, high) boxes round its slot, in its own frame (tubes pass along z)."""
    w, d, h = SLIDER
    sw, sd = SLOT
    return [((-w / 2, -d / 2, -h / 2), (w / 2, -sd / 2, h / 2)), ((-w / 2, sd / 2, -h / 2), (w / 2, d / 2, h / 2)),
            ((-w / 2, -sd / 2, -h / 2), (-sw / 2, sd / 2, h / 2)), ((sw / 2, -sd / 2, -h / 2), (w / 2, sd / 2, h / 2))]


def _spawn_solid(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    if spec.kind == "slider":
        a.body(prim_path, SLIDER_SOLVE, iterations=32, lin_damp=0.3, ang_damp=1.0)
        m, look = a.mat("part", *TUBE_FRICTION), a.look(SLIDER_C, rough=0.4)
        for n, (lo, hi) in enumerate(slider_boxes()):
            a.box(f"{prim_path}/b{n}", lo, hi, look, m, offset=0.0006)
        return a.root
    a.body(prim_path, 1.0, fixed=True)
    m = a.mat("part", *SMOOTH)
    if spec.kind == "head":
        for n, (pts, color) in enumerate(head_pieces()):
            a.hull(f"{prim_path}/p_{n}", pts, a.look(color, rough=0.8), m)
    else:
        sx, sy, sz = spec.size
        a.hull(f"{prim_path}/p_0", slab((-sx / 2, -sy / 2, 0.0), (sx / 2, sy / 2, sz)), a.look(WOODC, rough=0.8), m)
    return a.root


def _spawn_lariat(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    """Author the head loop as one articulation under ``prim_path``."""
    from pxr import Gf, PhysxSchema, Sdf, UsdPhysics

    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    stage = a.stage
    look, m = a.look(TUBE, rough=0.3), a.mat("tube", *TUBE_FRICTION)
    lay = lariat_layout(spec.drop)
    lay.pop("slider")

    def body(name, mass):
        return a.body(f"{prim_path}/{name}", mass, lin_damp=0.4, ang_damp=1.5, iterations=32, pose=lay[name])

    body("nose", BAR_SOLVE)
    a.box(f"{prim_path}/nose/bar", (-BAR[0] / 2, -BAR[1] / 2, -BAR[2] / 2), (BAR[0] / 2, BAR[1] / 2, BAR[2] / 2), look, m, offset=0.0008)
    for k, s in enumerate((1.0, -1.0)):
        a.capsule(f"{prim_path}/nose/prong{k}", "Y", PRONG_L - PRONG_R, PRONG_R, look, m,
                  at=(s * PRONG_GAP / 2, -(BAR[1] / 2 + (PRONG_L - PRONG_R) / 2), 0.0), offset=0.0008)
    for tag in ("L", "R"):
        for i in range(N_SIDE):
            body(f"{tag}{i}", SEG_SOLVE)
            a.capsule(f"{prim_path}/{tag}{i}/geom", "X", SEG - 2 * R_TUBE + 1.8 * R_TUBE, R_TUBE, look, m)
    body("wye", WYE_SOLVE)
    a.box(f"{prim_path}/wye/geom", tuple(-v / 2 for v in WYE), tuple(v / 2 for v in WYE), a.look(SLIDER_C, rough=0.4), m)
    for k in range(N_SUP):
        body(f"S{k}", SUP_SOLVE)
        a.capsule(f"{prim_path}/S{k}/geom", "X", SUP - 2 * R_SUP + 1.8 * R_SUP, R_SUP, look, m)

    def joint(parent, child, name, pos0, pos1, bend=True, loop=False):
        jp = f"{prim_path}/{child}/{name}"
        j = UsdPhysics.SphericalJoint.Define(stage, jp) if loop else (UsdPhysics.Joint.Define(stage, jp) if bend else UsdPhysics.FixedJoint.Define(stage, jp))
        j.CreateBody0Rel().SetTargets([Sdf.Path(f"{prim_path}/{parent}")])
        j.CreateBody1Rel().SetTargets([Sdf.Path(f"{prim_path}/{child}")])
        rel = lay[parent][1].T @ lay[child][1]                 # the child's attitude in the parent at the start: the joint's zero
        x, y, z, w = quat_of(rel)
        j.CreateLocalPos0Attr(Gf.Vec3f(*(float(v) for v in pos0)))
        j.CreateLocalRot0Attr(Gf.Quatf(float(w), float(x), float(y), float(z)))
        j.CreateLocalPos1Attr(Gf.Vec3f(*(float(v) for v in pos1)))
        j.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        prim = j.GetPrim()
        if loop:
            j.CreateAxisAttr("X")
            j.CreateExcludeFromArticulationAttr(True)
            j.CreateCollisionEnabledAttr(False)
            return
        if not bend:
            return
        for dof in ("transX", "transY", "transZ"):                  # no stretch
            lim = UsdPhysics.LimitAPI.Apply(prim, dof)
            lim.CreateLowAttr(1.0)
            lim.CreateHighAttr(-1.0)
        for dof in ("rotX", "rotY", "rotZ"):                        # twists and bends against a spring
            lim = UsdPhysics.LimitAPI.Apply(prim, dof)
            lim.CreateLowAttr(-math.degrees(MAX_BEND))
            lim.CreateHighAttr(math.degrees(MAX_BEND))
            drv = UsdPhysics.DriveAPI.Apply(prim, dof)
            drv.CreateTypeAttr("force")
            drv.CreateStiffnessAttr(BEND_K * math.pi / 180)
            drv.CreateDampingAttr(BEND_D * math.pi / 180)
            drv.CreateTargetPositionAttr(0.0)

    half = np.array([SEG / 2, 0.0, 0.0])
    for tag, s in (("L", 1.0), ("R", -1.0)):
        joint("nose", f"{tag}0", "bend", (s * BAR[0] / 2, 0.0, 0.0), tuple(-half))
        for i in range(1, N_SIDE):
            joint(f"{tag}{i - 1}", f"{tag}{i}", "bend", tuple(half), tuple(-half))
    joint(f"L{N_SIDE - 1}", "wye", "weld", tuple(half), (TUBE_OFF, -WYE[1] / 2, 0.0), bend=False)
    hs = lay["S0"][1][:, 0]
    joint("wye", "S0", "bend", tuple(float(v) for v in hs * WYE[0] / 2), (-SUP / 2, 0.0, 0.0))
    for k in range(1, N_SUP):
        joint(f"S{k - 1}", f"S{k}", "bend", (SUP / 2, 0.0, 0.0), (-SUP / 2, 0.0, 0.0))
    joint(f"R{N_SIDE - 1}", "wye", "loop", tuple(half), (-TUBE_OFF, -WYE[1] / 2, 0.0), loop=True)

    if spec.clip:                                        # the tubing clip: one supply link held where it starts, free to turn
        from pxr import UsdGeom

        held = stage.GetPrimAtPath(f"{prim_path}/S{CLIP}")
        world = UsdGeom.Xformable(held).ComputeLocalToWorldTransform(0)
        t, q = world.ExtractTranslation(), world.ExtractRotationQuat()
        cj = UsdPhysics.SphericalJoint.Define(stage, f"{prim_path}/clip")
        cj.CreateBody1Rel().SetTargets([Sdf.Path(f"{prim_path}/S{CLIP}")])
        cj.CreateLocalPos0Attr(Gf.Vec3f(*t))
        cj.CreateLocalRot0Attr(Gf.Quatf(q.GetReal(), *q.GetImaginary()))
        cj.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
        cj.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
        cj.CreateAxisAttr("X")
        cj.CreateExcludeFromArticulationAttr(True)
    root_link = stage.GetPrimAtPath(f"{prim_path}/nose")
    UsdPhysics.ArticulationRootAPI.Apply(root_link)
    art = PhysxSchema.PhysxArticulationAPI.Apply(root_link)
    art.CreateEnabledSelfCollisionsAttr(False)
    art.CreateSolverPositionIterationCountAttr(32)
    art.CreateSolverVelocityIterationCountAttr(4)
    art.CreateSleepThresholdAttr(0.0)
    return a.root


def _rigid_object(spec):
    from isaaclab.sim.spawners.spawner_cfg import RigidObjectSpawnerCfg
    from isaaclab.sim.utils import clone
    from isaaclab.utils import configclass
    from isaaclab_arena.assets.object import Object
    from isaaclab_arena.assets.object_type import ObjectType
    from isaaclab_arena.utils.pose import Pose

    @configclass
    class KitSpawnerCfg(RigidObjectSpawnerCfg):
        func: object = clone(_spawn_solid)
        kit_name: str = ""

    _SPECS[spec.name] = spec
    return Object(name=spec.name, object_type=ObjectType.RIGID, spawner_cfg=KitSpawnerCfg(kit_name=spec.name),
                  initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos), rotation_xyzw=tuple(float(v) for v in spec.quat)))


def _lariat_object(spec):
    from isaaclab.actuators import ImplicitActuatorCfg
    from isaaclab.assets import ArticulationCfg
    from isaaclab.sim.spawners.spawner_cfg import SpawnerCfg
    from isaaclab.sim.utils import clone
    from isaaclab.utils import configclass
    from isaaclab_arena.assets.object import Object
    from isaaclab_arena.assets.object_type import ObjectType
    from isaaclab_arena.utils.pose import Pose

    @configclass
    class LariatSpawnerCfg(SpawnerCfg):
        func: object = clone(_spawn_lariat)
        kit_name: str = ""

    class LariatObject(Object):
        def _generate_articulation_cfg(self):
            cfg = ArticulationCfg(prim_path=self.prim_path, spawn=self.spawner_cfg,
                                  actuators={"bend": ImplicitActuatorCfg(joint_names_expr=[".*"], stiffness=BEND_K, damping=BEND_D, armature=ARMATURE)})
            return self._add_initial_pose_to_cfg(cfg)

    _SPECS[spec.name] = spec
    return LariatObject(name=spec.name, object_type=ObjectType.ARTICULATION, spawner_cfg=LariatSpawnerCfg(kit_name=spec.name),
                        initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos), rotation_xyzw=tuple(float(v) for v in spec.quat)))


# -- reading the simulator ---------------------------------------------------------------------------------------------
def _t(x):
    return getattr(x, "torch", x)


def _np(x) -> np.ndarray:
    if hasattr(x, "numpy") and not hasattr(x, "detach"):
        return np.asarray(x.numpy(), dtype=np.float64)
    return _t(x).detach().cpu().numpy().astype(np.float64)


def _origin(environment) -> np.ndarray:
    return _np(environment.unwrapped.scene.env_origins[0])


def _solid_state(environment, spec) -> KitState:
    asset = environment.unwrapped.scene[spec.name]
    pose = _np(asset.data.root_link_pose_w)[0]
    pos, quat = pose[:3] - _origin(environment), pose[3:7]
    vel = _np(asset.data.root_vel_w)[0] if hasattr(asset.data, "root_vel_w") else np.zeros(6)
    return KitState(pos=pos, quat_xyzw=quat, lin_vel=vel[:3], ang_vel=vel[3:6], low=pos - 0.02, high=pos + 0.02)


def _lariat_state(environment, spec) -> LariatState:
    art = environment.unwrapped.scene[spec.name]
    names = list(art.body_names)
    pos = _np(art.data.body_pos_w)[0] - _origin(environment)
    quat = _np(art.data.body_quat_w)[0]
    vel = _np(art.data.body_lin_vel_w)[0]
    ang = _np(art.data.body_ang_vel_w)[0]
    k = names.index("nose")
    left = pos[[names.index(f"L{i}") for i in range(N_SIDE)]]
    right = pos[[names.index(f"R{i}") for i in range(N_SIDE)]]
    return LariatState(pos=pos[k], quat_xyzw=quat[k], lin_vel=vel[k], ang_vel=ang[k], low=pos.min(0) - R_TUBE, high=pos.max(0) + R_TUBE,
                       left=left, right=right, wye=pos[names.index("wye")],
                       supply=pos[[names.index(f"S{k}") for k in range(N_SUP)]], speed=float(np.linalg.norm(vel, axis=1).max()))


def _carry(environment) -> None:
    """Carry the extra mass the solver was given, so that every part of the loop weighs what the real one does."""
    import torch

    for s in _SPECS.values():
        if isinstance(s, Solid) and s.kind == "slider":
            try:
                ring = environment.unwrapped.scene[s.name]
                f = torch.tensor([[[0.0, 0.0, (SLIDER_SOLVE - SLIDER_MASS) * 9.81]]], dtype=torch.float32, device=ring.device)
                ring.permanent_wrench_composer.set_forces_and_torques_index(forces=f, torques=torch.zeros_like(f), is_global=True)
            except Exception as err:                     # noqa: BLE001
                if not _ENV.get("told_ring"):
                    _ENV["told_ring"] = True
                    print(f"[cannkit] ring's weight not carried: {err!r}", file=sys.stderr, flush=True)
            continue
        if not isinstance(s, Lariat):
            continue
        try:
            art = environment.unwrapped.scene[s.name]
            names = list(art.body_names)
            f = torch.zeros((1, len(names), 3), dtype=torch.float32, device=art.device)
            for i, n in enumerate(names):
                extra = (BAR_SOLVE - BAR_MASS) if n == "nose" else (WYE_SOLVE - WYE_MASS) if n == "wye" else \
                    (SUP_SOLVE - SUP_MASS) if n.startswith("S") else (SEG_SOLVE - SEG_MASS)
                f[0, i, 2] = extra * 9.81
            art.permanent_wrench_composer.set_forces_and_torques_index(forces=f, torques=torch.zeros_like(f), is_global=True)
        except Exception as err:                     # noqa: BLE001
            if not _ENV.get("told"):
                _ENV["told"] = True
                print(f"[cannkit] weights not carried: {err!r}", file=sys.stderr, flush=True)


def hand_points(environment) -> dict:
    """Each gripper's grasp point and attitude, and the gap between its pads (from its own joints)."""
    from yam_arena.constants import TCP_OFFSET

    base = environment.unwrapped
    origin = _origin(environment)
    out = {}
    for h in ("left", "right"):
        robot = base.scene[f"{h}_robot"]
        pose = _np(robot.data.body_link_pose_w)[0][list(robot.body_names).index("gripper")]
        rot = rotation(pose[3:7])
        q, names = _np(robot.data.joint_pos)[0], list(robot.joint_names)
        out[h] = {"tool": pose[:3] + rot @ np.array(TCP_OFFSET, float) - origin, "rot": rot,
                  "gap": sum(abs(float(q[names.index(j)])) for j in ("joint7", "joint8")),
                  "q": [float(q[names.index(f"joint{i + 1}")]) for i in range(6)]}
    return out


# -- hooks ---------------------------------------------------------------------------------------------------------------
_STEP: list = []
_RESET: list = []
_ENV: dict = {"env": None}


def on_step(fn):
    _STEP.append(fn)
    return fn


def on_reset(fn):
    _RESET.append(fn)
    return fn


def env():
    return _ENV["env"]


def _patch_scene(scene) -> None:
    if getattr(scene, "_cannkit_patched", False):
        return
    stock_object, stock_states = scene.task_object, scene.object_states

    def task_object(spec):
        if isinstance(spec, Lariat):
            return _lariat_object(spec)
        if isinstance(spec, Solid):
            return _rigid_object(spec)
        return stock_object(spec)

    def object_states(environment, names):
        mine = {n for n in names if isinstance(_SPECS.get(n), (Lariat, Solid))}
        plain = [n for n in names if n not in mine]
        out = stock_states(environment, plain) if plain else {}
        for n in mine:
            s = _SPECS[n]
            out[n] = _lariat_state(environment, s) if isinstance(s, Lariat) else _solid_state(environment, s)
        return {n: out[n] for n in names}

    scene.task_object = task_object
    scene.object_states = object_states
    scene._cannkit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_cannkit_patched", False):
        return
    stock_step, stock_reset = cls._task_step, cls.reset

    def _task_step(self, *a, **k):
        _ENV["env"] = self._env
        _carry(self._env)
        for fn in _STEP:
            fn(self._env)
        return stock_step(self, *a, **k)

    def reset(self, *a, **k):
        obs = stock_reset(self, *a, **k)
        _ENV["env"] = self._env
        _carry(self._env)
        for fn in _RESET:
            fn(self._env)
        return obs

    cls._task_step, cls.reset = _task_step, reset
    cls._cannkit_patched = True


class _Finder(importlib.abc.MetaPathFinder):
    targets = {"yam_arena.scene": _patch_scene, "yam_arena.inspect_embodiment": _patch_embodiment}

    def find_spec(self, fullname, path, target=None):
        if fullname not in self.targets:
            return None
        sys.meta_path.remove(self)
        try:
            spec = importlib.util.find_spec(fullname)
        finally:
            sys.meta_path.insert(0, self)
        if spec is None or spec.loader is None:
            return None
        loader, patch = spec.loader, self.targets[fullname]
        stock_exec = loader.exec_module

        def exec_module(module):
            stock_exec(module)
            patch(module)

        loader.exec_module = exec_module
        return spec


def install() -> None:
    for name, patch in _Finder.targets.items():
        if name in sys.modules:
            patch(sys.modules[name])
    if not any(isinstance(f, _Finder) for f in sys.meta_path):
        sys.meta_path.insert(0, _Finder())


install()
