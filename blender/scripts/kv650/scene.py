"""Scene reset, units and collections."""

import bpy

from . import bom

_DATA_BLOCKS = (
    "objects", "meshes", "curves", "materials", "images", "textures",
    "cameras", "lights", "worlds", "node_groups", "collections",
)


def reset():
    """Empty the current file and set metric units at 1:1 scale."""
    for attr in _DATA_BLOCKS:
        blocks = getattr(bpy.data, attr)
        for block in list(blocks):
            blocks.remove(block)
    scene = bpy.context.scene
    units = scene.unit_settings
    units.system = "METRIC"
    units.scale_length = 1.0
    units.length_unit = "MILLIMETERS"
    return scene


def collection(name):
    """Return the named collection, creating and linking it if needed."""
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
    scene_root = bpy.context.scene.collection
    if coll.name not in scene_root.children:
        scene_root.children.link(coll)
    return coll


def system_collection(system):
    return collection(f"{system} {bom.SYSTEMS[system]}")


def move_to(obj, coll):
    for other in list(obj.users_collection):
        other.objects.unlink(obj)
    coll.objects.link(obj)
