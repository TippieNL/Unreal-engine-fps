"""Enemy robots: rigid parts with joint pivots, animated procedurally in game code.

Each part mesh has its origin at its joint pivot. RIG describes the hierarchy: the offset of each
part's pivot from its parent's pivot, in the parent's local frame (UE frame, cm). The game builds
one scene component per joint from this data, and the same data drives the previews, so the rig
is checked visually before it reaches the engine.
"""
from meshkit import (Mesh, box, cylinder, sphere, mat_rot, mat_mul, mat_apply, v_add, IDENTITY)
import palette as P

# part name -> (parent, pivot offset from parent pivot)
RIG = {
    "pelvis":      (None,          (0, 0, 98)),
    "spine":       ("pelvis",      (0, 0, 6)),
    "chest":       ("spine",       (0, 0, 12)),
    "head":        ("chest",       (0, 0, 27)),
    "upperarm_r":  ("chest",       (0, 25, 22)),
    "forearm_r":   ("upperarm_r",  (0, 0, -28)),
    "hand_r":      ("forearm_r",   (0, 0, -27)),
    "upperarm_l":  ("chest",       (0, -25, 22)),
    "forearm_l":   ("upperarm_l",  (0, 0, -28)),
    "hand_l":      ("forearm_l",   (0, 0, -27)),
    "thigh_r":     ("pelvis",      (0, 10, -4)),
    "shin_r":      ("thigh_r",     (0, 0, -42)),
    "foot_r":      ("shin_r",      (0, 0, -42)),
    "thigh_l":     ("pelvis",      (0, -10, -4)),
    "shin_l":      ("thigh_l",     (0, 0, -42)),
    "foot_l":      ("shin_l",      (0, 0, -42)),
}


def _right_side_parts():
    """Geometry for the right-side limbs; left side is mirrored."""
    upperarm = Mesh("upperarm")
    upperarm.add(sphere(5.0, (0, 0, 0), P.ROBOT_JOINT, segments=8, rings=5))
    upperarm.add(box((16, 12, 10), (0, 2, 3), P.ROBOT_ACCENT, chamfer=2.5))        # shoulder pad
    upperarm.add(box((9, 9, 24), (0, 0, -14), P.ROBOT_BASE, chamfer=1.5))

    forearm = Mesh("forearm")
    forearm.add(sphere(4.0, (0, 0, 0), P.ROBOT_JOINT, segments=8, rings=4))
    forearm.add(box((11, 10, 22), (0, 0, -12), P.ROBOT_BASE, chamfer=2.0))
    forearm.add(box((12, 11, 4), (0, 0, -21), P.ROBOT_ACCENT, chamfer=1.0))        # wrist guard

    hand = Mesh("hand")
    hand.add(box((9, 5, 9), (1, 0, -4), P.ROBOT_JOINT, chamfer=1.2))
    hand.add(box((3, 3, 5), (4, -3, -2), P.ROBOT_JOINT, chamfer=0.6))              # thumb (inner side)

    thigh = Mesh("thigh")
    thigh.add(sphere(5.0, (0, 0, 0), P.ROBOT_JOINT, segments=8, rings=5))
    thigh.add(box((13, 12, 38), (0, 0, -21), P.ROBOT_BASE, chamfer=2.0))
    thigh.add(box((3, 10, 18), (7, 0, -16), P.ROBOT_ACCENT, chamfer=0.8))

    shin = Mesh("shin")
    shin.add(sphere(4.5, (0, 0, 0), P.ROBOT_JOINT, segments=8, rings=4))
    shin.add(box((5, 10, 8), (6, 0, -1), P.ROBOT_ACCENT, chamfer=1.5))             # knee pad
    shin.add(box((12, 11, 36), (0, 0, -21), P.ROBOT_BASE, chamfer=2.0))

    foot = Mesh("foot")
    foot.add(sphere(3.5, (0, 0, 0), P.ROBOT_JOINT, segments=6, rings=4))
    foot.add(box((24, 12, 7), (5, 0, -6), P.ROBOT_DARK, chamfer=2.0))
    return {"upperarm": upperarm, "forearm": forearm, "hand": hand,
            "thigh": thigh, "shin": shin, "foot": foot}


def sentinel():
    """Standard infantry robot. Returns {part_name: Mesh} keyed like RIG."""
    parts = {}
    pelvis = Mesh("pelvis")
    pelvis.add(box((20, 28, 12), (0, 0, 0), P.ROBOT_DARK, chamfer=2.0))
    parts["pelvis"] = pelvis

    spine = Mesh("spine")
    spine.add(box((16, 20, 12), (0, 0, 6), P.ROBOT_JOINT, chamfer=2.0))
    parts["spine"] = spine

    chest = Mesh("chest")
    chest.add(box((26, 40, 26), (0, 0, 13), P.ROBOT_BASE, chamfer=4.0))
    chest.add(box((4, 30, 18), (13.5, 0, 14), P.ROBOT_ACCENT, chamfer=1.5))         # chest plate
    chest.add(box((12, 28, 22), (-17, 0, 14), P.ROBOT_DARK, chamfer=2.0))           # backpack
    chest.add(box((2, 20, 2), (-23.2, 0, 20), P.VISOR))                             # back light
    parts["chest"] = chest

    head = Mesh("head")
    head.add(cylinder(4.0, 0, 5, "z", (0, 0, 0), P.ROBOT_JOINT))                   # neck
    head.add(box((20, 19, 17), (1, 0, 13), P.ROBOT_BASE, chamfer=3.0))
    head.add(box((2, 15, 4.5), (10.6, 0, 14), P.VISOR))                             # visor
    for s in (-1, 1):
        head.add(box((10, 2, 8), (0, s * 10, 12), P.ROBOT_ACCENT, chamfer=0.6))     # ear plates
    head.add(cylinder(0.5, 21, 28, "z", (-5, 6, 0), P.ROBOT_JOINT, segments=6))     # antenna
    parts["head"] = head

    for name, mesh in _right_side_parts().items():
        right = Mesh(name + "_r")
        right.add(mesh)
        parts[name + "_r"] = right
        left = mesh.mirrored_y()
        left.name = name + "_l"
        parts[name + "_l"] = left

    for name, mesh in parts.items():
        mesh.name = "SM_ENM_Sentinel_" + name
    return parts


# ---------------------------------------------------------------------------
# Posing (used for previews; the game implements the same maths per joint)
# ---------------------------------------------------------------------------

def _local_rot(pose: dict, name: str):
    m = IDENTITY
    for axis, deg in pose.get(name, []):
        m = mat_mul(m, mat_rot(axis, deg))
    return m


def world_transforms(pose: dict, root_offset=(0, 0, 0)):
    """Returns {part: (rotation 3x3, pivot world position)} for a pose {part: [(axis, deg), ...]}."""
    out = {}

    def solve(name):
        if name in out:
            return out[name]
        parent, offset = RIG[name]
        if parent is None:
            rot, pos = _local_rot(pose, name), v_add(offset, root_offset)
        else:
            prot, ppos = solve(parent)
            pos = v_add(ppos, mat_apply(prot, offset))
            rot = mat_mul(prot, _local_rot(pose, name))
        out[name] = (rot, pos)
        return out[name]

    for n in RIG:
        solve(n)
    return out


def assemble(parts: dict, pose: dict, name: str, extras=None, root_offset=(0, 0, 0)) -> Mesh:
    """Bake a posed robot (plus optional attached meshes) into one mesh, for previews only."""
    xf = world_transforms(pose, root_offset)
    out = Mesh(name)
    for part_name, mesh in parts.items():
        rot, pos = xf[part_name]
        posed = Mesh(part_name)
        posed.add(mesh)
        posed.apply(lambda p, r=rot, t=pos: v_add(mat_apply(r, p), t))
        out.add(posed)
    for attach_to, mesh, local_offset, local_rot in (extras or []):
        rot, pos = xf[attach_to]
        r = mat_mul(rot, local_rot)
        piece = Mesh("extra")
        piece.add(mesh)
        piece.apply(lambda p, r=r, t=pos, o=local_offset: v_add(mat_apply(r, v_add(p, o)), t))
        out.add(piece)
    return out


# Poses: rotations about Y pitch a limb forward (negative = forward/up for hanging limbs).
POSE_IDLE = {
    "upperarm_r": [("x", -8)], "upperarm_l": [("x", 8)],
    "forearm_r": [("y", -15)], "forearm_l": [("y", -15)],
}

POSE_AIM = {
    "spine": [("z", 10)],
    "chest": [("z", 8)],
    "head": [("z", -14)],
    "upperarm_r": [("z", 12), ("y", -62)],
    "forearm_r": [("y", -40)],
    "hand_r": [("y", 12)],
    "upperarm_l": [("z", 50), ("y", -70)],
    "forearm_l": [("y", -30), ("x", 25)],
    "thigh_r": [("y", 10)], "shin_r": [("y", 14)], "foot_r": [("y", -24)],
    "thigh_l": [("y", -22)], "shin_l": [("y", 18)], "foot_l": [("y", 4)],
}

POSE_WALK = {
    "thigh_r": [("y", -28)], "shin_r": [("y", 30)], "foot_r": [("y", -4)],
    "thigh_l": [("y", 22)], "shin_l": [("y", 12)], "foot_l": [("y", -10)],
    "upperarm_r": [("y", 20)], "upperarm_l": [("y", -22)],
    "forearm_r": [("y", -20)], "forearm_l": [("y", -30)],
    "chest": [("z", -6)],
}

