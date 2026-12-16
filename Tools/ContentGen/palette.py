"""Project colour palette (sRGB hex in, linear out). One place to tune the art direction.

accent=1 marks faces the in-game material may recolour per instance (enemy tier, weapon skin,
container colour) through custom primitive data, so no extra materials or draw calls are needed.
"""
from meshkit import Color

C = Color.hex

# Weapons
GUNMETAL = C("2B2F36")
STEEL = C("59616C")
BLACK = C("1A1C20")
POLYMER = C("33373E")
TAN = C("B79A6E", accent=1)
OLIVE = C("5C6B3C", accent=1)
OLIVE_DARK = C("434F2C")
WOOD = C("8A5A35")
WOOD_DARK = C("6B4226")
BRASS = C("C9A24A")
COPPER = C("B8693A")
LENS = C("1E3A5A")
SHELL_RED = C("A8322B")
WARHEAD = C("8E2B22")
DOT_RED = C("FF2A2A", emissive=True, strength=3.0)
DOT_GREEN = C("3CFF6A", emissive=True, strength=3.0)
FIBER_ORANGE = C("FF8A1F", emissive=True, strength=4.0)

# Robots
ROBOT_BASE = C("C9CDD3")
ROBOT_DARK = C("3A3F47")
ROBOT_JOINT = C("24272C")
ROBOT_ACCENT = C("D9822B", accent=1)
VISOR = C("FF3B30", emissive=True, strength=3.0)

# Environment
CONCRETE = C("A3A8AD")
CONCRETE_DARK = C("7D838A")
FLOOR = C("8E949B")
TRIM = C("5E646B")
METAL = C("6F7780")
CRATE_WOOD = C("A9784A")
CRATE_DARK = C("7A5232")
CONTAINER = C("2F6E8E", accent=1)
CONTAINER_DARK = C("24323B")
BARREL_RED = C("B5302A")
BARREL_DARK = C("4A1F1C")
HAZARD = C("E3B23C")

# Pickups
HEALTH_WHITE = C("E8E8E8")
HEALTH_RED = C("D93A3A")
ARMOR_BLUE = C("2F6FD6", accent=1)
ARMOR_LIGHT = C("9EC2F5")
AMMO_OLIVE = C("5C6B3C")
