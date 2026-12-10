"""Register meshes as BOM parts: name, pivot, material, explode data, metadata.

Custom properties set here are exported as glTF ``extras`` on each node.
"""

from mathutils import Matrix, Vector

from . import bom, scene

_registry = {}

_RESERVED = {"bom_code", "system", "title", "explode_dir", "explode_dist", "level", "parent"}


def reset():
    _registry.clear()


def all_parts():
    return list(_registry.values())


def is_assembly(obj):
    return obj.type == "EMPTY"


def meshes():
    """Registered mesh objects (simple parts and components; not assembly empties)."""
    return [o for o in _registry.values() if o.type == "MESH"]


def children_of(assembly):
    return [o for o in _registry.values() if o.get("parent") == assembly.name]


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

    obj["level"] = 1
    _registry[code] = obj
    return obj


def _apply_meta(code, obj, title, explode_dir, explode_dist, meta):
    direction = Vector(explode_dir)
    if direction.length > 0:
        direction.normalize()
    obj["bom_code"] = code
    obj["title"] = title
    obj["explode_dir"] = tuple(round(c, 6) for c in direction)
    obj["explode_dist"] = float(explode_dist)
    for key, value in meta.items():
        if key in _RESERVED:
            raise ValueError(f"{code}: metadata key {key!r} is reserved")
        if not isinstance(value, (str, int, float, bool)):
            raise TypeError(f"{code}: metadata {key!r} must be str, int, float or bool")
        obj[key] = value


def register_assembly(system, index, slug, title, pivot, explode_dir=(0.0, 0.0, 0.0),
                      explode_dist=0.0, **meta):
    """Create an assembly: an empty at ``pivot`` that groups component meshes.

    The web app moves the assembly (suspension, steering, exploding systems) and its
    components follow; drilling in spreads the components along their own explode
    directions, like a parts-diagram exploded view.
    """
    import bpy
    code = bom.code(system, index, slug)
    if code in _registry:
        raise ValueError(f"Duplicate part code {code}")
    empty = bpy.data.objects.new(code, None)
    empty.empty_display_type = "PLAIN_AXES"
    empty.empty_display_size = 0.03
    empty.location = Vector(pivot)
    scene.system_collection(system).objects.link(empty)
    _apply_meta(code, empty, title, explode_dir, explode_dist, meta)
    empty["system"] = system
    empty["level"] = 1
    _registry[code] = empty
    return empty


def register_component(assembly, index, slug, title, obj, material=None, pivot=None,
                       explode_dir=(0.0, 0.0, 0.0), explode_dist=0.0, **meta):
    """Make ``obj`` (a mesh in world space) a component of ``assembly``.

    pivot: origin for the component (default: its bounding-box centre).
    explode_dir / explode_dist: where it moves when its assembly is drilled into, in
    Blender world space. Lay components out like the parts diagram: along the
    assembly's axis, in assembly order.
    """
    code = bom.component_code(assembly.name, index, slug)
    if code in _registry:
        raise ValueError(f"Duplicate part code {code}")
    if obj.type != "MESH":
        raise TypeError(f"{code}: components must be mesh objects, got {obj.type}")
    obj.name = code
    obj.data.name = code
    if pivot is None:
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        pivot = sum(corners, Vector()) / 8
    set_origin(obj, pivot)
    if material is not None:
        mats = material if isinstance(material, (list, tuple)) else [material]
        obj.data.materials.clear()
        for mat in mats:
            obj.data.materials.append(mat)
    scene.move_to(obj, scene.system_collection(assembly["system"]))
    # Parent without moving: the local transform is the assembly's inverse times the
    # component's world transform. Use the assembly's basis matrix (from its location),
    # not matrix_world: a new empty's matrix_world isn't updated until the scene is
    # re-evaluated, which would offset the first component by the assembly's position.
    world = obj.matrix_world.copy()
    obj.parent = assembly
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = assembly.matrix_basis.inverted() @ world
    _apply_meta(code, obj, title, explode_dir, explode_dist, meta)
    obj["system"] = assembly["system"]
    obj["level"] = 2
    obj["parent"] = assembly.name
    _registry[code] = obj
    return obj
