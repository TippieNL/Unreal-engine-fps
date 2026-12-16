"""Modular environment kit, props and pickups (UE frame, cm).

Kit grid is 400 cm. Kit pieces pivot at a corner / on the grid line so a level builder can place
them by integer grid coordinates. Walls run along +X from x=0 to x=400, centred on y=0.
Heights: wall 350 cm, standing cover >= 130 cm, crouch cover 100 cm.
"""
from meshkit import Mesh, box, cylinder, extrude
import palette as P

GRID = 400.0
WALL_H = 350.0
WALL_T = 25.0


def floor_tile():
    m = Mesh("SM_Kit_Floor_400")
    m.add(box((GRID, GRID, 20), (GRID / 2, GRID / 2, -10), P.CONCRETE_DARK, top_color=P.FLOOR))
    for k in (1, 2, 3):                                     # expansion joints
        m.add(box((GRID, 3, 0.6), (GRID / 2, k * 100, 0.3), P.TRIM))
    return m


def _wall_trims(m: Mesh, x0: float, x1: float, door_gap=None):
    """Base and top trims; base trim skips the door gap."""
    spans = [(x0, x1)] if door_gap is None else [(x0, door_gap[0]), (door_gap[1], x1)]
    for a, b in spans:
        m.add(box((b - a, WALL_T + 6, 20), ((a + b) / 2, 0, 10), P.TRIM))
    m.add(box((x1 - x0, WALL_T + 6, 14), ((x0 + x1) / 2, 0, WALL_H - 7), P.TRIM, chamfer=2))


def wall():
    m = Mesh("SM_Kit_Wall_400")
    m.add(box((GRID, WALL_T, WALL_H - 14), (GRID / 2, 0, (WALL_H - 14) / 2), P.CONCRETE))
    for x in (100, 200, 300):                               # panel seams
        m.add(box((4, WALL_T + 1, WALL_H - 40), (x, 0, 20 + (WALL_H - 40) / 2), P.CONCRETE_DARK))
    _wall_trims(m, 0, GRID)
    return m


def wall_door():
    m = Mesh("SM_Kit_Wall_Door_400")
    h = WALL_H - 14
    m.add(box((120, WALL_T, h), (60, 0, h / 2), P.CONCRETE))
    m.add(box((120, WALL_T, h), (340, 0, h / 2), P.CONCRETE))
    m.add(box((160, WALL_T, h - 240), (200, 0, 240 + (h - 240) / 2), P.CONCRETE))
    for x in (120, 280):
        m.add(box((8, WALL_T + 6, 240), (x, 0, 120), P.TRIM))          # door frame
    m.add(box((168, WALL_T + 6, 8), (200, 0, 244), P.TRIM))
    _wall_trims(m, 0, GRID, door_gap=(116, 284))
    return m


def wall_window():
    m = Mesh("SM_Kit_Wall_Window_400")
    h = WALL_H - 14
    m.add(box((GRID, WALL_T, 100), (200, 0, 50), P.CONCRETE))
    m.add(box((100, WALL_T, 120), (50, 0, 160), P.CONCRETE))
    m.add(box((100, WALL_T, 120), (350, 0, 160), P.CONCRETE))
    m.add(box((GRID, WALL_T, h - 220), (200, 0, 220 + (h - 220) / 2), P.CONCRETE))
    m.add(box((216, WALL_T + 10, 8), (200, 0, 100), P.TRIM))          # sill
    m.add(box((208, WALL_T + 4, 6), (200, 0, 221), P.TRIM))           # header
    _wall_trims(m, 0, GRID)
    return m


def ramp():
    m = Mesh("SM_Kit_Ramp_400")
    m.add(extrude([(0, 0), (GRID, 0), (GRID, 200)], 0, GRID, "xz", P.FLOOR, side_color=P.CONCRETE_DARK))
    return m


def stairs():
    m = Mesh("SM_Kit_Stairs_200")
    steps, rise, run, width = 10, 20.0, 40.0, 200.0
    for k in range(steps):
        h = rise * (k + 1)
        m.add(box((run, width, h), (run * k + run / 2, width / 2, h / 2), P.CONCRETE_DARK, top_color=P.FLOOR))
    return m


def pillar():
    m = Mesh("SM_Kit_Pillar")
    m.add(box((60, 60, WALL_H - 10), (0, 0, (WALL_H - 10) / 2), P.CONCRETE, chamfer=6))
    m.add(box((76, 76, 20), (0, 0, 10), P.TRIM, chamfer=3))
    m.add(box((72, 72, 14), (0, 0, WALL_H - 7), P.TRIM, chamfer=3))
    return m


def barrier():
    """Crouch cover, 100 cm high, 300 cm long, centred pivot on the ground."""
    m = Mesh("SM_Prop_Barrier")
    m.add(extrude([(-32, 0), (32, 0), (24, 30), (-24, 30)], -150, 150, "yz", P.CONCRETE))
    m.add(extrude([(-24, 30), (24, 30), (13, 100), (-13, 100)], -150, 150, "yz", P.CONCRETE))
    m.add(box((300, 24, 3), (0, 0, 101.5), P.HAZARD))
    return m


def crate():
    m = Mesh("SM_Prop_Crate_100")
    m.add(box((100, 100, 100), (0, 0, 50), P.CRATE_WOOD, chamfer=3))
    for z in (6.0, 94.5):                                               # perimeter rims
        for s in (-1, 1):
            m.add(box((104, 12, 13), (0, s * 46, z), P.CRATE_DARK))
            m.add(box((12, 104, 13), (s * 46, 0, z), P.CRATE_DARK))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(box((12.5, 12.5, 101), (sx * 45, sy * 45, 50.5), P.CRATE_DARK))
    return m


def container():
    """Standing cover / large blocker, 600 x 240 x 260."""
    m = Mesh("SM_Prop_Container")
    m.add(box((600, 240, 260), (0, 0, 130), P.CONTAINER))
    for k in range(15):                                                 # corrugation ribs
        m.add(box((8, 246, 236), (-280 + k * 40, 0, 130), P.CONTAINER))
    for z in (6, 255):                                                  # edge rails
        for sy in (-1, 1):
            m.add(box((604, 12, 14), (0, sy * 117, z), P.CONTAINER_DARK))
        for sx in (-1, 1):
            m.add(box((12, 246, 14), (sx * 296, 0, z), P.CONTAINER_DARK))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (8, 252):
                m.add(box((18, 18, 18), (sx * 293, sy * 115, z), P.CONTAINER_DARK))
    return m


def barrel_explosive():
    m = Mesh("SM_Prop_Barrel_Explosive")
    m.add(cylinder(30, 0, 90, "z", (0, 0, 0), P.BARREL_RED, segments=12))
    for z0 in (28, 58):
        m.add(cylinder(31.2, z0, z0 + 4, "z", (0, 0, 0), P.BARREL_DARK, segments=12))
    m.add(cylinder(27, 90, 91.5, "z", (0, 0, 0), P.BARREL_DARK, segments=12))
    m.add(box((3, 22, 22), (30, 0, 45), P.HAZARD))
    return m


def pickup_health():
    m = Mesh("SM_Pickup_Health")
    m.add(box((36, 26, 18), (0, 0, 9), P.HEALTH_WHITE, chamfer=2.5))
    m.add(box((18, 6, 1.5), (0, 0, 18.6), P.HEALTH_RED))
    m.add(box((6, 18, 1.5), (0, 0, 18.6), P.HEALTH_RED))
    for s in (-1, 1):
        m.add(box((1.2, 4, 12), (s * 18.4, 0, 9), P.HEALTH_RED))
        m.add(box((1.2, 12, 4), (s * 18.4, 0, 9), P.HEALTH_RED))
    m.add(box((14, 3, 2.5), (0, 0, 22.5), P.GUNMETAL))
    for sx in (-1, 1):
        m.add(box((2.5, 3, 4.5), (sx * 5.75, 0, 20), P.GUNMETAL))
    return m


def pickup_armor():
    m = Mesh("SM_Pickup_Armor")
    m.add(extrude([(-14, 0), (14, 0), (16, 26), (8, 34), (-8, 34), (-16, 26)], -3, 3, "yz", P.ARMOR_BLUE))
    for s in (-1, 1):
        m.add(box((7, 5, 10), (0, s * 10, 37), P.GUNMETAL, chamfer=1))
    m.add(box((1.2, 12, 12), (3.4, 0, 17), P.ARMOR_LIGHT, chamfer=1))
    return m


def pickup_ammo():
    m = Mesh("SM_Pickup_Ammo")
    m.add(box((34, 20, 16), (0, 0, 8), P.AMMO_OLIVE, chamfer=1.5))
    m.add(box((35, 21, 3), (0, 0, 16.5), P.OLIVE_DARK))
    for s in (-1, 1):
        m.add(box((1, 12, 6), (s * 17.6, 0, 8), P.HAZARD))
    for k in range(5):
        x = -8 + k * 4
        m.add(cylinder(1.0, 18, 24, "z", (x, 0, 0), P.BRASS, segments=6))
        m.add(cylinder(1.0, 24, 26.5, "z", (x, 0, 0), P.COPPER, segments=6, radius_end=0.3))
    return m


KIT = [floor_tile, wall, wall_door, wall_window, ramp, stairs, pillar]
PROPS = [barrier, crate, container, barrel_explosive]
PICKUPS = [pickup_health, pickup_armor, pickup_ammo]
