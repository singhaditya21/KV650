"""Register meshes as BOM parts: name, pivot, material, explode data, metadata.

Custom properties set here are exported as glTF ``extras`` on each node.
"""

from mathutils import Matrix, Vector

from . import bom, scene

_registry = {}

_RESERVED = {"bom_code", "system", "title", "explode_dir", "explode_dist"}


def reset():
    _registry.clear()


def all_parts():
    return list(_registry.values())


def set_origin(obj, world_point):
    """Move the object's origin to ``world_point`` without moving its geometry."""
    target = Vector(world_point)
    local = obj.matrix_world.inverted() @ target
    obj.data.transform(Matrix.Translation(-local))
    obj.matrix_world.translation = target


def register(obj, system, index, slug, title, material=None, pivot=None,
             explode_dir=(0.0, 0.0, 0.0), explode_dist=0.0, **meta):
    """Turn ``obj`` into a named BOM part.

    pivot:        world point for the origin, on the part's real rotation axis.
    explode_dir:  direction the part moves in an exploded view (Blender space).
    explode_dist: how far it moves, in metres.
    meta:         extra simple values (str, int, float, bool) exported as extras,
                  such as material spec, dimensions or torque.
    """
    code = bom.code(system, index, slug)
    if code in _registry:
        raise ValueError(f"Duplicate part code {code}")
    if obj.type != "MESH":
        raise TypeError(f"{code}: parts must be mesh objects, got {obj.type}")

    obj.name = code
    obj.data.name = code
    if pivot is not None:
        set_origin(obj, pivot)

    if material is not None:
        materials = material if isinstance(material, (list, tuple)) else [material]
        obj.data.materials.clear()
        for mat in materials:
            obj.data.materials.append(mat)

    scene.move_to(obj, scene.system_collection(system))

    direction = Vector(explode_dir)
    if direction.length > 0:
        direction.normalize()
    obj["bom_code"] = code
    obj["system"] = system
    obj["title"] = title
    obj["explode_dir"] = tuple(round(c, 6) for c in direction)
    obj["explode_dist"] = float(explode_dist)
    for key, value in meta.items():
        if key in _RESERVED:
            raise ValueError(f"{code}: metadata key {key!r} is reserved")
        if not isinstance(value, (str, int, float, bool)):
            raise TypeError(f"{code}: metadata {key!r} must be str, int, float or bool")
        obj[key] = value

    _registry[code] = obj
    return obj
