"""meshkit: stdlib-only low-poly mesh construction and glTF 2.0 (.glb) export.

Authoring frame is the Unreal Engine convention: X forward, Y right, Z up, centimetres.
On export it is converted to the glTF convention: +Y up, +Z front, -X right, metres.

Every primitive is a convex solid made of planar convex faces. Faces may be given with
their points in any order; at export each face is sorted counter-clockwise around its
outward normal and fan-triangulated. That keeps primitive code short and makes winding
errors impossible.

Shading is flat: vertices are not shared between faces. Colour is per face (vertex
colour). Alpha is the accent mask: 1 means the material may replace this colour with a
per-instance tint. UV0 is a per-face planar projection (1 UV = 1 m), so UE can generate
lightmap UVs from it.
"""
from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Small vector helpers (tuples, no numpy, so the module also runs in UE's Python)
# ---------------------------------------------------------------------------

def v_add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def v_sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def v_mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def v_dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def v_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def v_len(a): return math.sqrt(v_dot(a, a))
def v_norm(a):
    length = v_len(a)
    return (0.0, 0.0, 0.0) if length < 1e-12 else (a[0] / length, a[1] / length, a[2] / length)
def v_avg(points):
    n = float(len(points))
    return (sum(p[0] for p in points) / n, sum(p[1] for p in points) / n, sum(p[2] for p in points) / n)


def mat_rot(axis: str, degrees: float):
    """3x3 rotation matrix about a principal axis (right-hand rule on the raw numbers)."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    if axis == "x":
        return ((1, 0, 0), (0, c, -s), (0, s, c))
    if axis == "y":
        return ((c, 0, s), (0, 1, 0), (-s, 0, c))
    if axis == "z":
        return ((c, -s, 0), (s, c, 0), (0, 0, 1))
    raise ValueError(axis)


def mat_mul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def mat_apply(m, p):
    return (m[0][0] * p[0] + m[0][1] * p[1] + m[0][2] * p[2],
            m[1][0] * p[0] + m[1][1] * p[1] + m[1][2] * p[2],
            m[2][0] * p[0] + m[2][1] * p[1] + m[2][2] * p[2])


IDENTITY = ((1, 0, 0), (0, 1, 0), (0, 0, 1))

# ---------------------------------------------------------------------------
# Colours
# ---------------------------------------------------------------------------

def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


@dataclass(frozen=True)
class Color:
    """Linear RGB colour plus accent mask (alpha) and emissive flag."""
    r: float
    g: float
    b: float
    accent: float = 0.0
    emissive: bool = False
    emissive_strength: float = 1.0

    @staticmethod
    def hex(code: str, accent: float = 0.0, emissive: bool = False, strength: float = 1.0) -> "Color":
        code = code.lstrip("#")
        r, g, b = (int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
        return Color(srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), accent, emissive, strength)

    def rgba(self):
        return (self.r, self.g, self.b, self.accent)

    def key(self) -> str:
        """Stable name used for emissive material slots."""
        to8 = lambda c: max(0, min(255, round((c ** (1 / 2.2)) * 255)))
        return "%02X%02X%02X" % (to8(self.r), to8(self.g), to8(self.b))


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------

@dataclass
class Prim:
    """A convex solid: faces are lists of coplanar points; one colour per face."""
    faces: list
    colors: list

    def centroid(self):
        return v_avg([p for f in self.faces for p in f])

    def transformed(self, fn) -> "Prim":
        return Prim([[fn(p) for p in f] for f in self.faces], list(self.colors))


class Mesh:
    """A collection of convex primitives that is exported as one static mesh."""

    def __init__(self, name: str):
        self.name = name
        self.prims: list[Prim] = []
        self.sockets: dict[str, dict] = {}

    # -- building -----------------------------------------------------------
    def add(self, prim_or_mesh):
        if isinstance(prim_or_mesh, Mesh):
            self.prims.extend(prim_or_mesh.prims)
        else:
            self.prims.append(prim_or_mesh)
        return self

    def socket(self, name: str, location, rotation=(0.0, 0.0, 0.0)):
        """Socket in UE frame (cm); rotation is (pitch, yaw, roll) degrees."""
        self.sockets[name] = {"location": list(location), "rotation": list(rotation)}
        return self

    # -- transforms (return self for chaining) -------------------------------
    def apply(self, fn):
        self.prims = [p.transformed(fn) for p in self.prims]
        return self

    def translate(self, offset):
        return self.apply(lambda p: v_add(p, offset))

    def rotate(self, axis: str, degrees: float, pivot=(0.0, 0.0, 0.0)):
        m = mat_rot(axis, degrees)
        return self.apply(lambda p: v_add(mat_apply(m, v_sub(p, pivot)), pivot))

    def mirrored_y(self) -> "Mesh":
        """Copy mirrored across the XZ plane (left/right). Faces are re-sorted on export."""
        out = Mesh(self.name + "_M")
        out.prims = [p.transformed(lambda q: (q[0], -q[1], q[2])) for p in self.prims]
        return out

    def bounds(self):
        pts = [p for prim in self.prims for f in prim.faces for p in f]
        lo = tuple(min(p[i] for p in pts) for i in range(3))
        hi = tuple(max(p[i] for p in pts) for i in range(3))
        return lo, hi


def box(size, center=(0.0, 0.0, 0.0), color: Color = None, chamfer: float = 0.0, top_color: Color = None) -> Prim:
    """Axis-aligned box; optional 45-degree chamfer on all edges and corners."""
    a, b, c = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    d = min(chamfer, a * 0.95, b * 0.95, c * 0.95) if chamfer > 0 else 0.0
    cx, cy, cz = center
    faces, colors = [], []
    top = top_color or color

    def P(x, y, z):
        return (cx + x, cy + y, cz + z)

    signs = (-1, 1)
    if d <= 0:
        for axis in range(3):
            for s in signs:
                pts = []
                for u in signs:
                    for w in signs:
                        q = [0.0, 0.0, 0.0]
                        q[axis] = s
                        q[(axis + 1) % 3] = u
                        q[(axis + 2) % 3] = w
                        pts.append(P(q[0] * a, q[1] * b, q[2] * c))
                faces.append(pts)
                colors.append(top if (axis == 2 and s > 0) else color)
        return Prim(faces, colors)

    # Chamfered: each corner has three vertices, one pushed out along each axis.
    def V(axis, sx, sy, sz):
        x = sx * (a if axis == 0 else a - d)
        y = sy * (b if axis == 1 else b - d)
        z = sz * (c if axis == 2 else c - d)
        return P(x, y, z)

    # 6 main faces
    for axis, s in ((0, -1), (0, 1), (1, -1), (1, 1), (2, -1), (2, 1)):
        pts = []
        for u in signs:
            for w in signs:
                sv = [0, 0, 0]
                sv[axis] = s
                sv[(axis + 1) % 3] = u
                sv[(axis + 2) % 3] = w
                pts.append(V(axis, *sv))
        faces.append(pts)
        colors.append(top if (axis == 2 and s > 0) else color)
    # 12 edge bevels: an edge along axis k at the sign pair of the other two axes
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        for si in signs:
            for sj in signs:
                pts = []
                for sk in signs:
                    sv = [0, 0, 0]
                    sv[k], sv[i], sv[j] = sk, si, sj
                    pts.append(V(i, *sv))
                    pts.append(V(j, *sv))
                faces.append(pts)
                colors.append(top if (k != 2 and ((i == 2 and si > 0) or (j == 2 and sj > 0))) else color)
    # 8 corner triangles
    for sx in signs:
        for sy in signs:
            for sz in signs:
                faces.append([V(0, sx, sy, sz), V(1, sx, sy, sz), V(2, sx, sy, sz)])
                colors.append(top if sz > 0 else color)
    return Prim(faces, colors)


def _axis_frame(axis: str):
    """Returns (axis unit, perpendicular u, perpendicular v) in UE frame."""
    if axis == "x":
        return (1, 0, 0), (0, 1, 0), (0, 0, 1)
    if axis == "y":
        return (0, 1, 0), (0, 0, 1), (1, 0, 0)
    if axis == "z":
        return (0, 0, 1), (1, 0, 0), (0, 1, 0)
    raise ValueError(axis)


def cylinder(radius: float, start: float, end: float, axis: str = "x", center=(0.0, 0.0, 0.0),
             color: Color = None, segments: int = 8, radius_end: float = None, cap_color: Color = None,
             phase: float = 0.0) -> Prim:
    """Cylinder (or frustum/cone) along a principal axis from `start` to `end`, offset by center."""
    r0, r1 = radius, (radius if radius_end is None else radius_end)
    n, u, w = _axis_frame(axis)
    ring = []
    for k in range(segments):
        ang = 2.0 * math.pi * (k + 0.5 + phase) / segments
        ring.append((math.cos(ang), math.sin(ang)))

    def pt(t, r, cs):
        return (center[0] + n[0] * t + (u[0] * cs[0] + w[0] * cs[1]) * r,
                center[1] + n[1] * t + (u[1] * cs[0] + w[1] * cs[1]) * r,
                center[2] + n[2] * t + (u[2] * cs[0] + w[2] * cs[1]) * r)

    faces, colors = [], []
    for k in range(segments):
        a, b = ring[k], ring[(k + 1) % segments]
        quad = []
        quad.append(pt(start, r0, a))
        if r0 > 1e-6:
            quad.append(pt(start, r0, b))
        quad.append(pt(end, r1, b))
        if r1 > 1e-6:
            quad.append(pt(end, r1, a))
        faces.append(quad)
        colors.append(color)
    if r0 > 1e-6:
        faces.append([pt(start, r0, cs) for cs in ring])
        colors.append(cap_color or color)
    if r1 > 1e-6:
        faces.append([pt(end, r1, cs) for cs in ring])
        colors.append(cap_color or color)
    return Prim(faces, colors)


def extrude(profile, depth0: float, depth1: float, plane: str = "xz", color: Color = None,
            side_color: Color = None) -> Prim:
    """Extrude a convex 2D polygon.

    plane "xz": profile points are (x, z), extruded along Y from depth0 to depth1 (weapon side profiles).
    plane "yz": profile points are (y, z), extruded along X.
    plane "xy": profile points are (x, y), extruded along Z.
    """
    def lift(p2, d):
        if plane == "xz":
            return (p2[0], d, p2[1])
        if plane == "yz":
            return (d, p2[0], p2[1])
        if plane == "xy":
            return (p2[0], p2[1], d)
        raise ValueError(plane)

    n = len(profile)
    faces = [[lift(p, depth0) for p in profile], [lift(p, depth1) for p in profile]]
    colors = [side_color or color, side_color or color]
    for k in range(n):
        p, q = profile[k], profile[(k + 1) % n]
        faces.append([lift(p, depth0), lift(q, depth0), lift(q, depth1), lift(p, depth1)])
        colors.append(color)
    return Prim(faces, colors)


def sphere(radius: float, center=(0.0, 0.0, 0.0), color: Color = None, segments: int = 8, rings: int = 5,
           scale=(1.0, 1.0, 1.0)) -> Prim:
    """Low-poly UV sphere (quads are planar trapezoids; poles are triangles)."""
    faces, colors = [], []

    def pt(i, j):
        theta = math.pi * i / rings
        phi = 2.0 * math.pi * (j + 0.5) / segments
        return (center[0] + radius * scale[0] * math.sin(theta) * math.cos(phi),
                center[1] + radius * scale[1] * math.sin(theta) * math.sin(phi),
                center[2] + radius * scale[2] * math.cos(theta))

    for i in range(rings):
        for j in range(segments):
            if i == 0:
                face = [pt(0, 0), pt(1, j), pt(1, j + 1)]
            elif i == rings - 1:
                face = [pt(i, j), pt(i, j + 1), pt(rings, 0)]
            else:
                face = [pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j)]
            faces.append(face)
            colors.append(color)
    return Prim(faces, colors)


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def ue_to_gltf(p):
    """UE (X fwd, Y right, Z up, cm) -> glTF (+Z front, -X right, +Y up, m)."""
    return (-p[1] * 0.01, p[2] * 0.01, p[0] * 0.01)


def _sort_face_ccw(points, outward_hint):
    """Sort a convex planar polygon CCW around its outward normal (right-handed)."""
    c = v_avg(points)
    # Plane normal (Newell), oriented away from the solid's centroid.
    nx = ny = nz = 0.0
    m = len(points)
    for k in range(m):
        p, q = points[k], points[(k + 1) % m]
        nx += (p[1] - q[1]) * (p[2] + q[2])
        ny += (p[2] - q[2]) * (p[0] + q[0])
        nz += (p[0] - q[0]) * (p[1] + q[1])
    n = v_norm((nx, ny, nz))
    if v_len(n) < 1e-9:
        # Unsorted input can cancel out Newell's sum: fall back to the largest cross product.
        best = (0.0, 0.0, 0.0)
        for k in range(1, m):
            for j in range(k + 1, m):
                cand = v_cross(v_sub(points[k], points[0]), v_sub(points[j], points[0]))
                if v_len(cand) > v_len(best):
                    best = cand
        n = v_norm(best)
    if v_dot(n, v_sub(c, outward_hint)) < 0:
        n = v_mul(n, -1.0)
    u = v_norm(v_sub(points[0], c))
    w = v_cross(n, u)
    ordered = sorted(points, key=lambda p: math.atan2(v_dot(v_sub(p, c), w), v_dot(v_sub(p, c), u)))
    # Drop duplicate points (degenerate cones etc.)
    dedup = []
    for p in ordered:
        if not dedup or v_len(v_sub(p, dedup[-1])) > 1e-7:
            dedup.append(p)
    if len(dedup) > 2 and v_len(v_sub(dedup[0], dedup[-1])) < 1e-7:
        dedup.pop()
    return dedup, n


def _planar_uv(p, n):
    """Box-projection UV in metres, using the dominant axis of the face normal."""
    ax = max(range(3), key=lambda i: abs(n[i]))
    if ax == 0:
        return (p[2], p[1])
    if ax == 1:
        return (p[0], p[2])
    return (p[0], p[1])


def triangulate(mesh: Mesh):
    """Returns {material_name: dict(pos=[], nrm=[], col=[], uv=[], emissive=Color|None)}."""
    groups: dict[str, dict] = {}
    for prim in mesh.prims:
        g_faces = [[ue_to_gltf(p) for p in f] for f in prim.faces]
        centre = v_avg([p for f in g_faces for p in f])
        for face, color in zip(g_faces, prim.colors):
            if color is None:
                raise ValueError(f"{mesh.name}: face without colour")
            pts, n = _sort_face_ccw(face, centre)
            if len(pts) < 3:
                continue
            mat = ("M_Emissive_" + color.key()) if color.emissive else "M_Standard"
            g = groups.setdefault(mat, {"pos": [], "nrm": [], "col": [], "uv": [],
                                        "emissive": color if color.emissive else None})
            for k in range(1, len(pts) - 1):
                for p in (pts[0], pts[k], pts[k + 1]):
                    g["pos"].append(p)
                    g["nrm"].append(n)
                    g["col"].append(color.rgba())
                    g["uv"].append(_planar_uv(p, n))
    return groups


def mesh_stats(mesh: Mesh):
    groups = triangulate(mesh)
    tris = sum(len(g["pos"]) // 3 for g in groups.values())
    return {"triangles": tris, "materials": sorted(groups.keys())}


def write_glb(mesh: Mesh, path: str):
    """Write one mesh as a single-node glTF 2.0 binary."""
    groups = triangulate(mesh)
    bin_parts: list[bytes] = []
    offset = 0
    buffer_views, accessors, primitives, materials = [], [], [], []

    def add_view(data: bytes, count: int, ctype: str, comp=5126, minmax=None):
        nonlocal offset
        pad = (-len(data)) % 4
        bin_parts.append(data + b"\x00" * pad)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), "target": 34962})
        offset += len(data) + pad
        acc = {"bufferView": len(buffer_views) - 1, "componentType": comp, "count": count, "type": ctype}
        if minmax:
            acc["min"], acc["max"] = minmax
        accessors.append(acc)
        return len(accessors) - 1

    for mat_name in sorted(groups.keys()):
        g = groups[mat_name]
        count = len(g["pos"])
        pos = g["pos"]
        lo = [min(p[i] for p in pos) for i in range(3)]
        hi = [max(p[i] for p in pos) for i in range(3)]
        a_pos = add_view(struct.pack("<%df" % (count * 3), *[c for p in pos for c in p]), count, "VEC3",
                         minmax=(lo, hi))
        a_nrm = add_view(struct.pack("<%df" % (count * 3), *[c for p in g["nrm"] for c in p]), count, "VEC3")
        a_col = add_view(struct.pack("<%df" % (count * 4), *[c for p in g["col"] for c in p]), count, "VEC4")
        a_uv = add_view(struct.pack("<%df" % (count * 2), *[c for p in g["uv"] for c in p]), count, "VEC2")
        material = {"name": mat_name,
                    "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 0.0,
                                             "roughnessFactor": 0.85}}
        if g["emissive"] is not None:
            e = g["emissive"]
            material["emissiveFactor"] = [min(1.0, e.r), min(1.0, e.g), min(1.0, e.b)]
            if e.emissive_strength != 1.0:
                material["extensions"] = {"KHR_materials_emissive_strength":
                                          {"emissiveStrength": e.emissive_strength}}
        materials.append(material)
        primitives.append({"attributes": {"POSITION": a_pos, "NORMAL": a_nrm, "COLOR_0": a_col,
                                          "TEXCOORD_0": a_uv},
                           "material": len(materials) - 1, "mode": 4})

    gltf = {
        "asset": {"version": "2.0", "generator": "DeckShooter meshkit"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": mesh.name, "mesh": 0}],
        "meshes": [{"name": mesh.name, "primitives": primitives}],
        "materials": materials,
        "buffers": [{"byteLength": offset}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    if any("extensions" in m for m in materials):
        gltf["extensionsUsed"] = ["KHR_materials_emissive_strength"]
    if mesh.sockets:
        gltf["nodes"][0]["extras"] = {"sockets": mesh.sockets}

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_bytes += b" " * ((-len(json_bytes)) % 4)
    bin_bytes = b"".join(bin_parts)
    total = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, total))
        fh.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        fh.write(json_bytes)
        fh.write(struct.pack("<I4s", len(bin_bytes), b"BIN\x00"))
        fh.write(bin_bytes)
