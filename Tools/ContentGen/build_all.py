"""Generate all procedural content into an output folder.

    python Tools/ContentGen/build_all.py [--out Generated]

Output:
    meshes/*.glb            one static mesh per file (imported into UE)
    manifest.json           asset list, sockets, rigs, collision + material policy for the UE importer
    preview/*.glb           assembled models for visual review only (never imported)
    preview/sheets/*.json   contact-sheet definitions for Tools/Preview
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import meshkit as mk                      # noqa: E402
import palette as P                       # noqa: E402
import weapons                            # noqa: E402
import characters                         # noqa: E402
import environment as env                 # noqa: E402

GENERATOR_VERSION = 1

PART_SOCKETS = {"mag": "Mag", "slide": "Slide", "bolt": "Bolt", "pump": "Pump", "rocket": "Rocket"}
WEAPON_LABELS = {"AR": "Assault rifle", "SMG": "SMG", "SG": "Pump shotgun", "PST": "Pistol",
                 "SNP": "Bolt sniper", "RL": "Rocket launcher", "GRN": "Frag grenade", "CASING": "Casing"}
TIER_COLORS = {"Recruit": mk.Color.hex("D9822B", 1), "Regular": mk.Color.hex("2F7FD9", 1),
               "Veteran": mk.Color.hex("C2312B", 1)}


def recolor_accent(mesh: mk.Mesh, color: mk.Color) -> mk.Mesh:
    """Preview stand-in for the in-game accent tint (custom primitive data)."""
    out = mk.Mesh(mesh.name)
    for prim in mesh.prims:
        out.add(mk.Prim(prim.faces, [color if (c.accent > 0 and not c.emissive) else c for c in prim.colors]))
    return out


def translated(mesh: mk.Mesh, offset) -> mk.Mesh:
    out = mk.Mesh(mesh.name)
    out.add(mesh)
    return out.translate(offset)


class Builder:
    def __init__(self, out_dir: str):
        self.out = out_dir
        self.assets = []
        self.sheets = {}
        for sub in ("meshes", "preview", os.path.join("preview", "sheets")):
            os.makedirs(os.path.join(out_dir, sub), exist_ok=True)

    def export(self, mesh: mk.Mesh, category: str, group: str, role: str, collision: str, ue_folder: str):
        path = os.path.join(self.out, "meshes", mesh.name + ".glb")
        mk.write_glb(mesh, path)
        stats = mk.mesh_stats(mesh)
        lo, hi = mesh.bounds()
        self.assets.append({
            "name": mesh.name, "file": "meshes/" + mesh.name + ".glb", "category": category,
            "group": group, "role": role, "triangles": stats["triangles"], "materials": stats["materials"],
            "sockets": mesh.sockets, "collision": collision,
            "bounds_cm": {"min": [round(v, 2) for v in lo], "max": [round(v, 2) for v in hi]},
            "ue_path": f"/Game/Generated/{ue_folder}/{mesh.name}",
        })
        return stats

    def preview(self, mesh: mk.Mesh, sheet: str, label: str, view: str):
        path = os.path.join(self.out, "preview", mesh.name + ".glb")
        mk.write_glb(mesh, path)
        tris = mk.mesh_stats(mesh)["triangles"]
        self.sheets.setdefault(sheet, []).append(
            {"file": "preview/" + mesh.name + ".glb", "label": f"{label}  ({tris} tris)", "view": view})

    def finish(self, rigs):
        manifest = {
            "generator_version": GENERATOR_VERSION,
            "frame": "UE: X forward, Y right, Z up, centimetres (glb files are glTF-standard metres)",
            "material_policy": {
                "M_Standard": "/Game/Materials/M_DS_VertexColor (base colour = vertex RGB; vertex A = accent mask, "
                              "tinted by custom primitive data 0-2)",
                "M_Emissive_<RRGGBB>": "/Game/Materials/MI_DS_Emissive_<RRGGBB> (unlit emissive, colour from name)",
            },
            "collision_policy": {
                "complex": "use complex (triangle) collision as simple; static world geometry",
                "box": "single simple box from bounds; pickups, dropped weapons, robot hit zones",
                "none": "no collision; attached viewmodel parts and effects",
            },
            "assets": self.assets,
            "rigs": rigs,
        }
        with open(os.path.join(self.out, "manifest.json"), "w") as fh:
            json.dump(manifest, fh, indent=2)
        layout = {"weapons": (3, 460, 260), "weapon_parts": (5, 280, 200), "robots": (4, 340, 480),
                  "kit": (4, 340, 300), "props": (4, 340, 300), "scene": (1, 1280, 800)}
        for name, items in self.sheets.items():
            cols, tw, th = layout.get(name, (4, 340, 300))
            with open(os.path.join(self.out, "preview", "sheets", name + ".json"), "w") as fh:
                json.dump({"title": name, "cols": cols, "tile": [tw, th], "items": items}, fh, indent=2)


def build_weapons(b: Builder):
    for key, fn in weapons.WEAPONS.items():
        parts = fn()
        body = parts["body"]
        for role, mesh in parts.items():
            collision = "box" if role == "body" else "none"
            b.export(mesh, "weapon", key, role, collision, f"Weapons/{key}")
            if role != "body":
                b.preview(mesh, "weapon_parts", f"{key} {role}", "side")
        # Assembled preview: every moving part mounted at its socket.
        assembled = mk.Mesh(f"PV_WPN_{key}")
        assembled.add(body)
        for role, mesh in parts.items():
            sock = PART_SOCKETS.get(role)
            if sock:
                assembled.add(translated(mesh, body.sockets[sock]["location"]))
        b.preview(assembled, "weapons", WEAPON_LABELS.get(key, key), "side")


def build_robots(b: Builder):
    parts = characters.sentinel()
    for name, mesh in parts.items():
        b.export(mesh, "enemy", "Sentinel", name, "box", "Enemies/Sentinel")
    rifle = weapons.assault_rifle()
    rifle_full = mk.Mesh("rifle")
    rifle_full.add(rifle["body"]).add(translated(rifle["mag"], rifle["body"].sockets["Mag"]["location"]))

    def posed(name, pose, tier, with_weapon):
        tinted = {k: recolor_accent(v, TIER_COLORS[tier]) for k, v in parts.items()}
        mesh = characters.assemble(tinted, pose, name)
        if with_weapon:
            rot, hand = characters.world_transforms(pose)["hand_r"]
            grip = mk.v_add(hand, mk.mat_apply(rot, (2, 0, -6)))       # palm centre
            mesh.add(translated(rifle_full, grip))
        return mesh

    b.preview(posed("PV_Sentinel_Idle", characters.POSE_IDLE, "Recruit", False), "robots", "Recruit - idle", "front3q")
    b.preview(posed("PV_Sentinel_Walk", characters.POSE_WALK, "Regular", False), "robots", "Regular - walk", "side")
    b.preview(posed("PV_Sentinel_Aim", characters.POSE_AIM, "Veteran", True), "robots", "Veteran - aim", "front3q")
    b.preview(posed("PV_Sentinel_AimSide", characters.POSE_AIM, "Regular", True), "robots", "Regular - aim (side)", "side")
    rig = {name: {"parent": parent, "offset": list(offset), "mesh": parts[name].name}
           for name, (parent, offset) in characters.RIG.items()}
    return {"Sentinel": {"root": "pelvis", "parts": rig}}


def build_environment(b: Builder):
    for fn in env.KIT:
        m = fn()
        b.export(m, "kit", "Kit", "kit", "complex", "Kit")
        b.preview(m, "kit", m.name.replace("SM_Kit_", ""), "iso")
    for fn in env.PROPS + env.PICKUPS:
        m = fn()
        is_pickup = m.name.startswith("SM_Pickup")
        b.export(m, "pickup" if is_pickup else "prop", "Pickups" if is_pickup else "Props", "prop",
                 "box" if is_pickup else "complex", "Pickups" if is_pickup else "Props")
        b.preview(m, "props", m.name.replace("SM_Prop_", "").replace("SM_Pickup_", "Pickup "), "iso")


def build_scene_preview(b: Builder):
    """A small arena from kit pieces, viewed from player eye height: checks scale and readability."""
    s = mk.Mesh("PV_Scene_Arena")
    G = env.GRID
    for i in range(4):
        for j in range(3):
            s.add(translated(env.floor_tile(), (i * G, j * G, 0)))

    def wall_at(fn, x, y, rot):
        w = fn()
        if rot:
            w.rotate("z", rot)
        s.add(translated(w, (x, y, 0)))

    for i in range(4):                                          # far wall (+Y side)
        wall_at(env.wall_window if i in (1, 2) else env.wall, i * G, 3 * G, 0)
    for j in range(3):                                          # left/right walls
        wall_at(env.wall_door if j == 1 else env.wall, 0, j * G, 90)
        wall_at(env.wall, 4 * G, j * G, 90)
    s.add(translated(env.container(), (900, 820, 0)))
    s.add(translated(env.barrier(), (700, 420, 0)))
    s.add(translated(env.crate(), (330, 760, 0)))
    s.add(translated(env.crate(), (330, 870, 0)))
    s.add(translated(env.crate(), (335, 810, 100)))
    s.add(translated(env.barrel_explosive(), (1180, 380, 0)))
    s.add(translated(env.barrel_explosive(), (1240, 450, 0)))
    s.add(translated(env.pillar(), (500, 600, 0)))
    s.add(translated(env.pickup_health(), (420, 300, 0)))
    s.add(translated(env.pickup_ammo(), (480, 300, 0)))
    ramp = env.ramp()
    ramp.rotate("z", 180, pivot=(200, 200, 0))
    s.add(translated(ramp, (1200, 800, 0)))

    parts = characters.sentinel()
    for pose, tier, pos, yaw in ((characters.POSE_AIM, "Regular", (820, 560, 0), -150),
                                 (characters.POSE_IDLE, "Recruit", (1150, 650, 0), 200),
                                 (characters.POSE_AIM, "Veteran", (640, 900, 0), -120)):
        tinted = {k: recolor_accent(v, TIER_COLORS[tier]) for k, v in parts.items()}
        robot = characters.assemble(tinted, pose, "robot")
        robot.rotate("z", yaw)
        s.add(translated(robot, pos))
    b.preview(s, "scene", "Test arena from player eye height (no baked lighting)", "player")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "..", "Generated"))
    args = ap.parse_args()
    out = os.path.abspath(args.out)
    b = Builder(out)
    build_weapons(b)
    rigs = build_robots(b)
    build_environment(b)
    build_scene_preview(b)
    b.finish(rigs)
    total = sum(a["triangles"] for a in b.assets)
    print(f"Generated {len(b.assets)} meshes ({total} triangles total) into {out}")
    for a in b.assets:
        print(f"  {a['name']:<34} {a['triangles']:>5} tris  {a['category']}")


if __name__ == "__main__":
    main()
