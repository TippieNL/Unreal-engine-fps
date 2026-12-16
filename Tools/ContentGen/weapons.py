"""Weapon meshes. All in UE frame (X = muzzle direction, Y right, Z up, cm).

Each weapon returns {"body": Mesh, <part>: Mesh, ...}. Moving parts (magazine, slide, bolt, pump,
rocket) are separate meshes whose origin is their attach point; the body carries a socket with the
same name so the game code can attach and animate them procedurally.

Body sockets used by gameplay code:
  HandR   - right-hand grip point (weapon is held/attached here)
  HandL   - support-hand point
  Sight   - eye point for ADS: the camera aligns here, looking down +X
  Muzzle  - projectile/trace origin and muzzle flash
  Eject   - casing ejection
  <Part>  - attach point of each moving part (Mag, Slide, Bolt, Pump, Rocket)
"""
from meshkit import Mesh, box, cylinder, extrude, sphere
import palette as P


def _grip(mesh: Mesh, color=P.POLYMER, half_width=1.7, x0=0.0):
    """Angled pistol grip whose top-centre is near the origin."""
    profile = [(-3.5 + x0, 0.2), (2.5 + x0, 0.2), (-0.5 + x0, -11.0), (-6.0 + x0, -10.2)]
    mesh.add(extrude(profile, -half_width, half_width, "xz", color))


def _trigger_group(mesh: Mesh, x_front: float = 6.0):
    mesh.add(box((x_front - 1.4, 1.2, 0.8), (1.6 + (x_front - 1.4) / 2.0 - 0.4, 0, -3.6), P.BLACK))
    mesh.add(box((0.8, 1.2, 3.4), (x_front, 0, -1.9), P.BLACK))
    mesh.add(box((0.6, 0.6, 2.2), (2.9, 0, -1.6), P.STEEL))


def _reflex_sight(mesh: Mesh, x: float, z_base: float, dot, length=8.0, width=3.6, height=3.6):
    """Open-frame reflex sight so the ADS view is not blocked. Returns sight-line height."""
    z_mid = z_base + 0.8 + height / 2.0
    mesh.add(box((length, width, 0.8), (x, 0, z_base + 0.4), P.BLACK))
    mesh.add(box((length, width, 0.7), (x, 0, z_base + 0.8 + height + 0.35), P.BLACK))
    for s in (-1, 1):
        mesh.add(box((length, 0.6, height), (x, s * (width / 2.0 - 0.3), z_mid), P.BLACK))
    mesh.add(box((0.2, 0.35, 0.35), (x + length / 2.0 - 0.6, 0, z_mid), dot))
    return z_mid


def assault_rifle():
    body = Mesh("SM_WPN_AR_Body")
    body.add(box((34, 5.4, 8), (2, 0, 4), P.GUNMETAL, chamfer=0.6))           # upper receiver
    body.add(box((10, 5.0, 4), (11, 0, -1), P.GUNMETAL, chamfer=0.5))         # magwell
    body.add(box((30, 2.4, 1.2), (3, 0, 8.6), P.BLACK))                       # top rail
    for k in range(8):
        body.add(box((1.0, 2.9, 0.5), (-10 + k * 3.6, 0, 9.45), P.BLACK))     # rail teeth
    body.add(box((24, 6.6, 7), (31, 0, 4.2), P.TAN, chamfer=1.2))             # handguard
    for k in range(4):
        body.add(box((2.4, 6.8, 1.2), (24 + k * 5, 0, 5.0), P.BLACK))         # vent slots
    body.add(box((22, 2.4, 1.0), (31, 0, 8.2), P.BLACK))                      # handguard rail
    body.add(cylinder(1.0, 43, 60, "x", (0, 0, 4.6), P.STEEL))                # barrel
    body.add(box((2, 2.6, 2.6), (49, 0, 5.6), P.BLACK))                       # gas block
    body.add(cylinder(1.6, 60, 66, "x", (0, 0, 4.6), P.BLACK, segments=6))    # muzzle brake
    body.add(box((3, 2.4, 1.0), (41.5, 0, 9.2), P.BLACK))                     # front sight base
    body.add(box((1.2, 0.8, 2.6), (41.5, 0, 11.0), P.BLACK))                  # front sight post
    sight_z = _reflex_sight(body, 1.0, 9.2, P.DOT_RED)
    body.add(cylinder(1.6, -30, -15, "x", (0, 0, 5.5), P.BLACK))              # buffer tube
    body.add(extrude([(-26, 8.2), (-38, 8.8), (-38.5, -2.5), (-33, -2.5), (-26, 3.0)],
                     -2.2, 2.2, "xz", P.TAN))                                 # stock
    body.add(box((1.2, 4.6, 11.6), (-38.9, 0, 3.15), P.BLACK))                # butt pad
    body.add(box((6, 0.3, 2.6), (6, 2.75, 5), P.BLACK))                       # ejection port
    _grip(body)
    _trigger_group(body)
    body.socket("HandR", (0, 0, 0))
    body.socket("HandL", (30, 0, 0.5))
    body.socket("Sight", (-8, 0, sight_z))
    body.socket("Muzzle", (66, 0, 4.6))
    body.socket("Eject", (6, 3.0, 5))
    body.socket("Mag", (11, 0, -3))

    mag = Mesh("SM_WPN_AR_Mag")
    mag.add(extrude([(-4.5, 0.5), (4.5, 0.5), (5.0, -9), (-4.0, -9)], -1.6, 1.6, "xz", P.BLACK))
    mag.add(extrude([(-4.0, -9), (5.0, -9), (7.0, -18), (-1.5, -18.5)], -1.6, 1.6, "xz", P.BLACK))
    mag.add(extrude([(-2.0, -18.3), (7.4, -17.8), (7.6, -19.4), (-2.0, -20.0)], -1.9, 1.9, "xz", P.POLYMER))
    return {"body": body, "mag": mag}


def smg():
    body = Mesh("SM_WPN_SMG_Body")
    body.add(box((26, 5.6, 8.4), (4, 0, 4.2), P.GUNMETAL, chamfer=0.8))       # receiver
    body.add(box((12, 6.0, 6.6), (23, 0, 4.6), P.OLIVE, chamfer=1.4))         # shroud
    body.add(cylinder(0.9, 29, 34, "x", (0, 0, 4.6), P.STEEL))                # barrel
    body.add(cylinder(1.3, 33, 36, "x", (0, 0, 4.6), P.BLACK, segments=6))    # muzzle
    body.add(box((22, 2.2, 1.0), (5, 0, 8.9), P.BLACK))                       # top rail
    sight_z = _reflex_sight(body, 3.0, 9.4, P.DOT_GREEN, length=5.0, width=3.2, height=3.2)
    body.add(box((6, 4.6, 3), (10, 0, -1.2), P.GUNMETAL, chamfer=0.4))        # magwell
    body.add(cylinder(1.5, 1.3, -8.0, "z", (23, 0, 0), P.POLYMER))            # vertical foregrip
    for s in (-1, 1):
        body.add(box((20, 0.8, 0.8), (-19, s * 2.0, 6.0), P.BLACK))           # folding stock rods
    body.add(box((1.0, 4.8, 0.8), (-9.5, 0, 6.0), P.BLACK))
    body.add(box((1.2, 5.2, 9.0), (-29.4, 0, 3.0), P.BLACK))                  # butt plate
    body.add(box((5, 0.3, 2.4), (5, 2.85, 5), P.BLACK))                       # ejection port
    _grip(body)
    _trigger_group(body, x_front=6.5)
    body.socket("HandR", (0, 0, 0))
    body.socket("HandL", (23, 0, -4))
    body.socket("Sight", (-6, 0, sight_z))
    body.socket("Muzzle", (36, 0, 4.6))
    body.socket("Eject", (5, 3.1, 5))
    body.socket("Mag", (10, 0, -2.7))

    mag = Mesh("SM_WPN_SMG_Mag")
    mag.add(extrude([(-2.4, 0.5), (2.4, 0.5), (2.6, -17), (-2.2, -17)], -1.4, 1.4, "xz", P.BLACK))
    mag.add(box((5.6, 3.2, 1.0), (0.2, 0, -17.4), P.POLYMER))
    return {"body": body, "mag": mag}


def shotgun():
    body = Mesh("SM_WPN_SG_Body")
    body.add(box((24, 5.4, 8), (10, 0, 3.6), P.GUNMETAL, chamfer=0.7))        # receiver
    body.add(cylinder(1.4, 22, 72, "x", (0, 0, 5.4), P.STEEL))                # barrel
    body.add(box((48, 1.0, 0.6), (47, 0, 7.1), P.BLACK))                      # vent rib
    body.add(box((0.6, 0.6, 0.6), (70.5, 0, 7.7), P.FIBER_ORANGE))            # front bead
    body.add(cylinder(1.3, 22, 62, "x", (0, 0, 2.2), P.GUNMETAL))             # magazine tube
    body.add(cylinder(1.5, 62, 64.5, "x", (0, 0, 2.2), P.BLACK))              # tube cap
    body.add(box((2, 3.4, 6), (60.5, 0, 3.8), P.BLACK))                       # barrel clamp
    body.add(extrude([(-1, 6.8), (-30, 5.5), (-33, -6.5), (-27, -6.5), (-1, -0.6)],
                     -2.3, 2.3, "xz", P.WOOD))                                # stock
    pad = Mesh("pad")
    pad.add(box((1.4, 4.8, 12.4), (-31.9, 0, -0.5), P.BLACK))
    pad.rotate("y", 14.0, pivot=(-31.9, 0, -0.5))
    body.add(pad)
    body.add(box((4.6, 1.2, 0.8), (4.6, 0, -3.2), P.BLACK))                   # trigger guard
    body.add(box((0.8, 1.2, 3.0), (7.2, 0, -1.9), P.BLACK))
    body.add(box((0.8, 1.2, 3.0), (2.4, 0, -1.9), P.BLACK))
    body.add(box((0.6, 0.6, 2.0), (4.6, 0, -1.6), P.STEEL))
    body.add(box((6, 0.3, 2.8), (12, 2.75, 4.5), P.BLACK))                    # loading/ejection port
    body.socket("HandR", (-5, 0, 1))
    body.socket("HandL", (36, 0, 1))
    body.socket("Sight", (-10, 0, 7.7))
    body.socket("Muzzle", (72, 0, 5.4))
    body.socket("Eject", (12, 3.0, 4.5))
    body.socket("Pump", (36, 0, 2.2))

    pump = Mesh("SM_WPN_SG_Pump")
    pump.add(box((16, 5.4, 4.8), (0, 0, 0), P.WOOD_DARK, chamfer=1.2))
    for z in (-1.0, 1.0):
        pump.add(box((14, 5.6, 0.5), (0, 0, z), P.BLACK))                     # grip grooves

    shell = Mesh("SM_WPN_SG_Shell")
    shell.add(cylinder(1.0, 0.0, 5.0, "x", (0, 0, 0), P.SHELL_RED))
    shell.add(cylinder(1.08, -0.8, 0.0, "x", (0, 0, 0), P.BRASS))
    return {"body": body, "pump": pump, "shell": shell}


def pistol():
    body = Mesh("SM_WPN_PST_Body")
    body.add(box((17, 3.0, 2.6), (7.5, 0, 0.9), P.POLYMER, chamfer=0.4))      # frame
    body.add(box((5, 2.6, 0.6), (12, 0, -0.6), P.BLACK))                      # dust cover rail
    body.add(box((2.5, 2.4, 1.2), (-2.4, 0, 1.6), P.POLYMER))                 # beavertail
    body.add(extrude([(-2.5, 0.5), (3.2, 0.5), (1.0, -10.0), (-4.6, -9.2)], -1.55, 1.55, "xz", P.POLYMER))
    body.add(box((5.4, 1.0, 0.7), (5.6, 0, -2.6), P.BLACK))                   # trigger guard
    body.add(box((0.7, 1.0, 2.6), (8.2, 0, -1.4), P.BLACK))
    body.add(box((0.5, 0.5, 1.8), (4.2, 0, -1.0), P.STEEL))                   # trigger
    body.add(cylinder(0.55, 17.4, 17.9, "x", (0, 0, 4.6), P.STEEL))           # barrel crown
    body.socket("HandR", (0, 0, 0))
    body.socket("HandL", (-1, 0, -4))
    body.socket("Sight", (-6, 0, 6.6))
    body.socket("Muzzle", (17.9, 0, 4.6))
    body.socket("Eject", (9.5, 1.8, 4.6))
    body.socket("Slide", (7.5, 0, 2.2))
    body.socket("Mag", (0, 0, 0))

    slide = Mesh("SM_WPN_PST_Slide")
    slide.add(box((20, 2.8, 3.6), (0, 0, 1.8), P.GUNMETAL, chamfer=0.5))
    for k in range(3):
        slide.add(box((0.5, 3.0, 2.4), (-8.0 + k * 1.2, 0, 1.8), P.BLACK))   # serrations
    slide.add(box((4, 0.2, 1.4), (2, 1.45, 2.4), P.BLACK))                    # ejection port
    slide.add(box((0.8, 0.6, 0.8), (9, 0, 4.0), P.BLACK))                     # front sight
    slide.add(box((0.1, 0.25, 0.25), (8.55, 0, 4.1), P.DOT_GREEN))
    for s in (-1, 1):
        slide.add(box((0.8, 0.6, 0.8), (-8.5, s * 0.7, 4.0), P.BLACK))        # rear sight
        slide.add(box((0.1, 0.22, 0.22), (-8.05, s * 0.7, 4.1), P.DOT_GREEN))

    mag = Mesh("SM_WPN_PST_Mag")
    mag.add(extrude([(-2.0, 0.0), (2.4, 0.0), (0.6, -9.4), (-3.8, -8.7)], -1.2, 1.2, "xz", P.BLACK))
    mag.add(extrude([(-4.8, -8.9), (1.1, -9.9), (1.1, -11.0), (-5.0, -10.0)], -1.7, 1.7, "xz", P.BLACK))
    return {"body": body, "slide": slide, "mag": mag}


def sniper():
    body = Mesh("SM_WPN_SNP_Body")
    body.add(box((30, 5.2, 6.4), (6, 0, 3.6), P.GUNMETAL, chamfer=1.0))       # receiver
    body.add(cylinder(1.3, 21, 84, "x", (0, 0, 4.2), P.STEEL, radius_end=0.95))  # tapered barrel
    body.add(box((6, 3.2, 2.6), (86.5, 0, 4.2), P.BLACK, chamfer=0.5))        # muzzle brake
    body.add(box((1.0, 3.4, 1.4), (85.5, 0, 4.2), P.GUNMETAL))
    body.add(box((30, 6.2, 5.4), (35, 0, 1.4), P.OLIVE, chamfer=1.2))         # forend
    body.add(box((24, 5.6, 3.0), (4, 0, -0.6), P.OLIVE, chamfer=0.6))         # lower chassis
    body.add(extrude([(-9, 6.0), (-26, 6.2), (-26, 0.5), (-9, 1.5)], -2.0, 2.0, "xz", P.OLIVE))
    body.add(extrude([(-26, 6.2), (-44, 6.4), (-46, -7), (-40, -7), (-26, -2)], -2.4, 2.4, "xz", P.OLIVE))
    body.add(box((12, 4.4, 1.6), (-33, 0, 7.4), P.BLACK))                     # cheek rest
    pad = Mesh("pad")
    pad.add(box((1.4, 4.8, 13.6), (-45.6, 0, -0.3), P.BLACK))
    pad.rotate("y", 8.5, pivot=(-45.6, 0, -0.3))
    body.add(pad)
    body.add(box((26, 2.4, 0.6), (6, 0, 7.1), P.BLACK))                       # scope rail
    for x in (-1.0, 14.0):
        body.add(box((2, 3.8, 4.6), (x, 0, 9.6), P.BLACK))                    # scope rings
    body.add(cylinder(1.6, -6, 20, "x", (0, 0, 12), P.BLACK, segments=10))    # scope tube
    body.add(cylinder(1.6, 20, 25, "x", (0, 0, 12), P.BLACK, segments=10, radius_end=2.6))
    body.add(cylinder(2.6, 25, 29, "x", (0, 0, 12), P.BLACK, segments=10, cap_color=P.LENS))
    body.add(cylinder(2.4, -11, -6, "x", (0, 0, 12), P.BLACK, segments=10, radius_end=1.6, cap_color=P.LENS))
    body.add(cylinder(1.0, 13.4, 15.6, "z", (5, 0, 0), P.GUNMETAL))           # elevation turret
    body.add(cylinder(1.0, 1.4, 3.6, "y", (5, 0, 12), P.GUNMETAL))            # windage turret
    for s in (-1, 1):
        body.add(box((16, 0.8, 0.8), (45, s * 1.6, -2.2), P.BLACK))           # folded bipod
    body.add(box((2, 4, 1.6), (53, 0, -1.6), P.BLACK))
    _grip(body, P.BLACK)
    _trigger_group(body)
    body.socket("HandR", (0, 0, 0))
    body.socket("HandL", (40, 0, -1.5))
    body.socket("Sight", (-16, 0, 12))
    body.socket("Muzzle", (89.5, 0, 4.2))
    body.socket("Eject", (8, 2.8, 4.5))
    body.socket("Bolt", (-2, 0, 5.2))
    body.socket("Mag", (10, 0, -2.1))

    bolt = Mesh("SM_WPN_SNP_Bolt")
    bolt.add(cylinder(1.0, -6, 8, "x", (0, 0, 0), P.STEEL))
    bolt.add(box((1.0, 5.0, 1.0), (-4, 3.2, 0), P.STEEL))
    bolt.add(sphere(1.1, (-4, 5.8, -0.4), P.BLACK, segments=6, rings=4))

    mag = Mesh("SM_WPN_SNP_Mag")
    mag.add(box((8, 3.6, 7), (0, 0, -3.5), P.BLACK, chamfer=0.5))
    return {"body": body, "bolt": bolt, "mag": mag}


def rocket_launcher():
    body = Mesh("SM_WPN_RL_Body")
    body.add(cylinder(6.0, -50, 52, "x", (0, 0, 9), P.OLIVE, segments=12))    # tube
    body.add(cylinder(6.0, 52, 58, "x", (0, 0, 9), P.BLACK, segments=12, radius_end=7.2))
    body.add(cylinder(7.6, -56, -50, "x", (0, 0, 9), P.BLACK, segments=12, radius_end=6.0))
    for x0 in (-20.0, 20.0):
        body.add(cylinder(6.3, x0, x0 + 3, "x", (0, 0, 9), P.BLACK, segments=12))  # bands
    body.add(box((10, 3, 3.4), (-1, 0, 1.6), P.BLACK))                        # grip mount
    body.add(cylinder(1.6, 3.0, -7.0, "z", (26, 0, 0), P.POLYMER))            # front grip
    body.add(box((14, 5, 2.4), (-28, 0, 2.6), P.POLYMER))                     # shoulder rest
    body.add(box((6, 3, 1.0), (8, 0, 14.6), P.BLACK))                         # sight mount
    sight_z = _reflex_sight(body, 8.0, 15.0, P.DOT_GREEN)
    _grip(body)
    _trigger_group(body)
    body.socket("HandR", (0, 0, 0))
    body.socket("HandL", (26, 0, -2))
    body.socket("Sight", (-4, 0, sight_z))
    body.socket("Muzzle", (58, 0, 9))
    body.socket("BackBlast", (-56, 0, 9))
    body.socket("Rocket", (52, 0, 9))

    rocket = Mesh("SM_WPN_RL_Rocket")
    rocket.add(cylinder(4.5, 6, 20, "x", (0, 0, 0), P.WARHEAD, segments=10, radius_end=0.6))
    rocket.add(cylinder(4.5, 0, 6, "x", (0, 0, 0), P.WARHEAD, segments=10))
    rocket.add(cylinder(4.6, -1, 0, "x", (0, 0, 0), P.BLACK, segments=10))
    rocket.add(cylinder(4.2, -40, -1, "x", (0, 0, 0), P.OLIVE_DARK, segments=10))
    for ang in (45, 135, 225, 315):
        fin = Mesh("fin")
        fin.add(box((8, 0.6, 5), (-36, 0, 5.5), P.BLACK))
        fin.rotate("x", ang)
        rocket.add(fin)
    return {"body": body, "rocket": rocket}


def grenade():
    g = Mesh("SM_WPN_Grenade")
    g.add(sphere(3.2, (0, 0, 0), P.OLIVE, segments=8, rings=6, scale=(1, 1, 1.15)))
    g.add(cylinder(1.1, 3.2, 5.0, "z", (0, 0, 0), P.GUNMETAL))
    lever = Mesh("lever")
    lever.add(box((1.4, 1.0, 6.0), (1.8, 0, 2.4), P.STEEL))
    lever.rotate("y", -15, pivot=(1.8, 0, 2.4))
    g.add(lever)
    g.add(box((0.4, 2.0, 2.0), (-1.6, 0, 4.6), P.BRASS))
    return {"body": g}


def rifle_casing():
    c = Mesh("SM_FX_Casing")
    c.add(cylinder(0.5, 0.0, 3.6, "x", (0, 0, 0), P.BRASS, segments=6))
    c.add(cylinder(0.5, 3.6, 4.4, "x", (0, 0, 0), P.BRASS, segments=6, radius_end=0.3))
    return {"body": c}


WEAPONS = {
    "AR": assault_rifle,
    "SMG": smg,
    "SG": shotgun,
    "PST": pistol,
    "SNP": sniper,
    "RL": rocket_launcher,
    "GRN": grenade,
    "CASING": rifle_casing,
}
