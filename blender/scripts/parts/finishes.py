"""Surface finishes: UV mapping and normal-map textures for the built parts.

Runs last. It creates no parts: it maps UVs onto parts whose materials take a
texture and plugs the generated normal maps (kv650/textures.py) into those
materials. Texture scale is set per material in tiles per metre, so one box
mapping in metres serves every material on a part.
"""

import bpy

from kv650 import materials, parts, textures, uv

# material name -> (texture, normal strength, tiles per metre or None for 0-1 UVs)
FINISHES = {
    "tyre_rubber": ("tread", 1.0, None),
    "disc_steel": ("turned", 0.6, None),
    "radiator_core": ("fins", 0.8, 7.7),            # one tile = 130 mm, fins at 2 mm pitch
    "engine_black": ("cast", 0.5, 6.0),
    "plastic_black_textured": ("plastic", 0.4, 12.0),
    "seat_vinyl": ("vinyl", 0.6, 6.0),
    "paint_versys_grey": ("flake", 0.12, 20.0),
    "paint_accent": ("flake", 0.12, 20.0),
    "muffler_steel": ("brushed", 0.15, 4.0),
    "rubber": ("plastic", 0.3, 14.0),
}

TYRES = ("SYS-C_02_front_tyre", "SYS-C_09_rear_tyre")
DISCS = {"SYS-C_03_front_disc_right": 0.32, "SYS-C_04_front_disc_left": 0.32, "SYS-C_10_rear_disc": 0.27}


def build():
    for obj in parts.all_parts():
        names = {m.name for m in obj.data.materials if m}
        if obj.name in TYRES:
            xs = [(obj.matrix_world @ v.co).x for v in obj.data.vertices]
            centre = obj.matrix_world.translation
            uv.cylindrical_x(obj, (centre.y, centre.z), min(xs), max(xs))
        elif obj.name in DISCS:
            centre = obj.matrix_world.translation
            uv.planar_x(obj, (centre.y, centre.z), DISCS[obj.name])
        elif any(FINISHES.get(n, (None, 0, None))[2] for n in names):
            uv.box(obj)
    # The TFT panel gets a pixel grid: 120 x 68 cells of 4 px, a 480 x 272 panel.
    tft = bpy.data.materials.get("tft_display")
    if tft is not None:
        materials.add_base_color(tft, textures.lcd_grid(), tiles=(120.0, 68.0))
    for name, (tex, strength, tiles) in FINISHES.items():
        mat = bpy.data.materials.get(name)
        if mat is not None:
            materials.add_normal_map(mat, textures.image(tex), strength, tiles)
