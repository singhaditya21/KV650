"""Export registered parts to .glb, plus a JSON manifest of the parts."""

import json
import os

import bpy
from mathutils import Vector


def to_gltf(vec):
    """Convert a Blender-space (Z up) vector to glTF space (Y up)."""
    x, y, z = vec
    return (round(x, 6), round(z, 6), round(-y, 6))


def _mesh_objects(obj):
    """The meshes an object stands for: itself, or an assembly's components."""
    if obj.type == "MESH":
        return [obj]
    return [c for c in obj.children_recursive if c.type == "MESH"]


def _size_mm(obj):
    """Bounding size with modifiers applied, as 'W x H x L mm' in glTF axes."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    corners = [m.matrix_world @ Vector(c) for m in _mesh_objects(obj)
               for c in m.evaluated_get(depsgraph).bound_box]
    ext = [max(c[i] for c in corners) - min(c[i] for c in corners) for i in range(3)]
    return f"{ext[0] * 1000:.0f} x {ext[2] * 1000:.0f} x {ext[1] * 1000:.0f} mm"


def export_glb(path, objects):
    """Write only the given part objects to a binary glTF file.

    Explode directions are converted to glTF space for the export and
    restored afterwards, so the web app can use them as they are.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    saved = {}
    added = []
    for obj in objects:
        saved[obj.name] = tuple(obj["explode_dir"])
        obj["explode_dir"] = to_gltf(obj["explode_dir"])
        # The pivot, stated explicitly: after mesh quantization a node's transform
        # also carries dequantization offsets, so it is not a reliable pivot.
        obj["pivot_gltf"] = to_gltf(obj.matrix_world.translation)
        # For the part card: materials and overall size (glTF axes: width x height x length).
        names = []
        for m in _mesh_objects(obj):
            names += [mat.name for mat in m.data.materials if mat and mat.name not in names]
        obj["materials_list"] = ", ".join(names)
        obj["size_mm"] = _size_mm(obj)
        if obj.type != "MESH":
            obj["components"] = len([c for c in obj.children if c.get("bom_code")])
            continue
        # Triangulate on export only, so the exporter can compute tangents for
        # every part (n-gon caps otherwise block them). Smooth normals are kept.
        tri = obj.modifiers.new("ExportTriangulate", "TRIANGULATE")
        tri.keep_custom_normals = True
        added.append((obj, tri))
    try:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=path,
            export_format="GLB",
            use_selection=True,
            export_extras=True,
            export_yup=True,
            export_apply=True,
            export_materials="EXPORT",
            export_image_format="AUTO",
            export_tangents=True,
            export_cameras=False,
            export_lights=False,
        )
    finally:
        for obj in objects:
            obj["explode_dir"] = saved[obj.name]
            for key in ("pivot_gltf", "materials_list", "size_mm", "components"):
                if key in obj:
                    del obj[key]
        for obj, tri in added:
            obj.modifiers.remove(tri)
    return path


def write_manifest(path, objects):
    """Write a JSON list of parts with glTF-space pivots and bounding sizes."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    entries = []
    for obj in sorted(objects, key=lambda o: o.name):
        corners, triangles = [], 0
        for m in _mesh_objects(obj):
            evaluated = m.evaluated_get(depsgraph)
            corners += [m.matrix_world @ Vector(c) for c in evaluated.bound_box]
            if m is obj:
                mesh = evaluated.to_mesh()
                triangles = sum(len(p.vertices) - 2 for p in mesh.polygons)
                evaluated.to_mesh_clear()
        size = [max(c[i] for c in corners) - min(c[i] for c in corners) for i in range(3)]
        entry = {
            "code": obj.name,
            "system": obj["system"],
            "title": obj["title"],
            "pivot": to_gltf(obj.matrix_world.translation),
            # Extents are lengths, so going to glTF space just swaps Y and Z.
            "size_m": [round(size[0], 6), round(size[2], 6), round(size[1], 6)],
            "explode_dir": to_gltf(obj["explode_dir"]),
            "explode_dist": obj["explode_dist"],
            "materials": [m.name for m in obj.data.materials] if obj.type == "MESH" else [],
            "triangles": triangles,
        }
        extra = {k: obj[k] for k in obj.keys()
                 if k not in entry and k not in ("bom_code", "system", "title",
                                                 "explode_dir", "explode_dist")
                 and isinstance(obj[k], (str, int, float, bool))}
        if extra:
            entry["meta"] = extra
        entries.append(entry)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({"parts": entries}, f, indent=2)
    return path
