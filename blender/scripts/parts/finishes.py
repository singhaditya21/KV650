"""Surface finishes: UV mapping and normal-map textures for the built parts.

Runs last. It creates no parts: it maps UVs onto parts whose materials take a
texture and plugs the generated normal maps (kv650/textures.py) into those
materials. Texture scale is set per material in tiles per metre, so one box
mapping in metres serves every material on a part.
"""

import bpy

from kv650 import materials, parts, refs, textures, uv

# material name -> (texture, normal strength, tiles per metre or None for 0-1 UVs)
FINISHES = {
    "tyre_rubber": ("tread", 1.0, None),
    "tyre_rubber_rear": ("tread_rear", 1.0, None),
    "disc_steel": ("turned", 0.6, None),
    "radiator_core": ("fins", 0.8, 7.7),            # one tile = 130 mm, fins at 2 mm pitch
    "engine_black": ("cast", 0.5, 6.0),
    "plastic_black_textured": ("plastic", 0.4, 12.0),
    "seat_vinyl": ("vinyl", 0.6, 6.0),
    "paint_versys_grey": ("flake", 0.12, 20.0),
    "paint_accent": ("flake", 0.12, 20.0),
    "paint_candy_lime_green": ("flake", 0.12, 20.0),
    "paint_metallic_spark_black": ("flake", 0.12, 20.0),
    "muffler_steel": ("brushed", 0.15, 4.0),
    "rubber": ("plastic", 0.3, 14.0),
}

TYRES = ("SYS-C_02_front_tyre", "SYS-C_09_rear_tyre")
# Discs (or their rotors, where the disc is an assembly): planar UV size, and the wheel centre
# (taken from refs: a just-parented component's matrix_world may not be evaluated yet).
DISCS = {"SYS-C_03-01_rotor": (0.32, refs.FRONT_AXLE), "SYS-C_04-01_rotor": (0.32, refs.FRONT_AXLE),
         "SYS-C_10-01_rotor": (0.27, refs.REAR_AXLE)}


def build():
    # UV projection reads world matrices; make sure every just-parented component's is current.
    bpy.context.view_layer.update()
    for obj in parts.meshes():
        names = {m.name for m in obj.data.materials if m}
        if obj.name in TYRES:
            _, height, bead_r, _ = refs.FRONT_TYRE if "front" in obj.name else refs.REAR_TYRE
            centre = obj.matrix_world.translation
            uv.tyre_toroidal(obj, (centre.y, centre.z), bead_r, height)
        elif obj.name in DISCS:
            size, centre = DISCS[obj.name]
            uv.planar_x(obj, (centre[1], centre[2]), size)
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
