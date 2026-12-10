"""Geometry building blocks for scripted parts.

All functions return a new mesh object linked to the scene. Register it as a
part with ``parts.register`` afterwards.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

_AXES = {"X": 0, "Y": 1, "Z": 2}


def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_object(name, verts, faces, recalc_normals=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    if recalc_normals:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
    mesh.validate()
    mesh.update()
    return _link(bpy.data.objects.new(name, mesh))


def revolve(name, profile, segments=64, axis="X", angle=2 * math.pi, closed_profile=False,
            start=0.0):
    """Spin a 2D profile around an axis through the origin.

    profile:  ordered (radius, axial_position) points. A point with radius 0
              becomes a single pole vertex, which closes the end.
    segments: steps around the axis.
    angle:    sweep in radians. A partial sweep of a closed profile gets end
              caps, so it is a solid (for example a caliper body).
    start:    angle where the sweep begins. For axis X, 0 points along +Y
              and positive angles turn towards +Z.
    closed_profile: join the last profile point back to the first, for
              ring shapes such as tyres. Don't repeat the first point.
    """
    ax = _AXES[axis]
    u, v = (ax + 1) % 3, (ax + 2) % 3
    full = abs(angle - 2 * math.pi) < 1e-9
    ring_size = segments if full else segments + 1

    verts, rings = [], []
    for radius, axial in profile:
        if radius <= 1e-9:
            p = [0.0, 0.0, 0.0]
            p[ax] = axial
            rings.append([len(verts)])
            verts.append(p)
            continue
        ring = []
        for i in range(ring_size):
            t = start + angle * i / segments
            p = [0.0, 0.0, 0.0]
            p[ax] = axial
            p[u] = radius * math.cos(t)
            p[v] = radius * math.sin(t)
            ring.append(len(verts))
            verts.append(p)
        rings.append(ring)

    faces = []
    pairs = list(zip(rings, rings[1:]))
    if closed_profile:
        pairs.append((rings[-1], rings[0]))
    for ra, rb in pairs:
        if len(ra) == 1 and len(rb) == 1:
            continue
        for i in range(segments):
            j = (i + 1) % ring_size if full else i + 1
            if len(ra) == 1:
                faces.append((ra[0], rb[j], rb[i]))
            elif len(rb) == 1:
                faces.append((ra[i], ra[j], rb[0]))
            else:
                faces.append((ra[i], ra[j], rb[j], rb[i]))
    if not full and closed_profile:
        faces.append(tuple(r[0] for r in rings))
        faces.append(tuple(r[-1] for r in reversed(rings)))
    return mesh_object(name, verts, faces)


def catmull_rom(points, samples=8, closed=False):
    """Smooth curve through 2D or 3D control points (uniform Catmull-Rom spline)."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    out = []
    last = n if closed else n - 1
    for i in range(last):
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[0] * 2 - pts[1]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[-1] * 2 - pts[-2]
        for s in range(samples):
            t = s / samples
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(pts[-1])
    return [tuple(p) for p in out]


def loft(name, sections, cap=True):
    """Skin a solid through closed cross-section loops that share a vertex count."""
    count = len(sections[0])
    if any(len(s) != count for s in sections):
        raise ValueError("loft sections need the same number of points")
    verts = [p for s in sections for p in s]
    faces = []
    for k in range(len(sections) - 1):
        a, b = k * count, (k + 1) * count
        for i in range(count):
            j = (i + 1) % count
            faces.append((a + i, a + j, b + j, b + i))
    if cap:
        faces.append(tuple(range(count - 1, -1, -1)))
        last = (len(sections) - 1) * count
        faces.append(tuple(range(last, last + count)))
    return mesh_object(name, verts, faces)


def prism(name, outline, x_centre, thickness):
    """Flat plate: a 2D outline in the YZ plane (list of (y, z)) extruded along X."""
    n = len(outline)
    x0, x1 = x_centre - thickness / 2, x_centre + thickness / 2
    verts = [(x0, y, z) for y, z in outline] + [(x1, y, z) for y, z in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return mesh_object(name, verts, faces)


def slab(name, outline, z_centre, thickness):
    """Flat plate: a 2D outline in the XY plane (list of (x, y)) extruded along Z."""
    n = len(outline)
    z0, z1 = z_centre - thickness / 2, z_centre + thickness / 2
    verts = [(x, y, z0) for x, y in outline] + [(x, y, z1) for x, y in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return mesh_object(name, verts, faces)


def convex_hull(points):
    """Convex hull of 2D points, counter-clockwise (Andrew's monotone chain)."""
    pts = sorted(set((round(x, 7), round(y, 7)) for x, y in points))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def circle_points(cx, cy, r, n=24):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def cylinder_between(name, a, b, radius, segments=24):
    """Closed cylinder from point a to point b."""
    a, b = Vector(a), Vector(b)
    obj = revolve(name, [(0.0, 0.0), (radius, 0.0), (radius, (b - a).length), (0.0, (b - a).length)],
                  segments, axis="Z")
    rot = Vector((0, 0, 1)).rotation_difference((b - a).normalized()).to_matrix().to_4x4()
    obj.data.transform(Matrix.Translation(a) @ rot)
    obj.data.update()
    return obj


def cylinder(name, radius, length, segments=32, axis="X", center=(0.0, 0.0, 0.0)):
    """Closed cylinder along an axis, centred on ``center``."""
    obj = revolve(name, [(0.0, -length / 2), (radius, -length / 2),
                         (radius, length / 2), (0.0, length / 2)], segments, axis)
    return transform(obj, location=center)


def join(objects, name):
    """Merge objects into the first one, keeping each piece's materials."""
    target = objects[0]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()
    target.name = name
    target.data.name = name
    return target


def boolean_difference(obj, cutters, solver="EXACT"):
    """Cut every cutter object out of ``obj``, apply it, and delete the cutters."""
    cutter = join(list(cutters), f"{obj.name}_cutter") if len(cutters) > 1 else cutters[0]
    mod = obj.modifiers.new("Cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = solver
    mod.object = cutter
    apply_modifiers(obj)
    mesh = cutter.data
    bpy.data.objects.remove(cutter)
    bpy.data.meshes.remove(mesh)
    return obj


def triangulate(obj):
    """Split n-gons into triangles (needed for tangents on concave faces)."""
    mod = obj.modifiers.new("Triangulate", "TRIANGULATE")
    mod.quad_method = "BEAUTY"
    mod.ngon_method = "BEAUTY"
    return apply_modifiers(obj)


def recalc_normals(obj):
    """Make face normals point outwards again (after a mirroring remap of vertices)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def material(obj, mat):
    """Give a piece a single material before it is joined into a part."""
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def box(name, size, center=(0.0, 0.0, 0.0)):
    """Axis-aligned box of ``size`` (x, y, z) metres centred on ``center``."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    return _link(bpy.data.objects.new(name, mesh))


def tube(name, points, radius, segments=16, smooth=True, caps=True, resolution=12, cyclic=False):
    """Round tube swept along a path of 3D points.

    smooth=True runs a smooth curve through the points (for bent pipes);
    smooth=False joins them with straight runs.
    """
    curve = bpy.data.curves.new(f"{name}_path", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_mode = "ROUND"
    curve.bevel_depth = radius
    curve.bevel_resolution = max(0, (segments - 4) // 2)
    curve.use_fill_caps = caps
    curve.resolution_u = resolution
    if smooth:
        spline = curve.splines.new("BEZIER")
        spline.bezier_points.add(len(points) - 1)
        for bp, p in zip(spline.bezier_points, points):
            bp.co = p
            bp.handle_left_type = bp.handle_right_type = "AUTO"
    else:
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for pt, p in zip(spline.points, points):
            pt.co = (*p, 1.0)
    spline.use_cyclic_u = cyclic
    path_obj = _link(bpy.data.objects.new(f"{name}_path", curve))
    mesh = evaluated_mesh(path_obj, name)
    bpy.data.objects.remove(path_obj)
    bpy.data.curves.remove(curve)
    return _link(bpy.data.objects.new(name, mesh))


def evaluated_mesh(obj, name=None):
    """Return a new mesh with all modifiers (or curve settings) applied."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True,
                                           depsgraph=depsgraph)
    mesh.name = name or obj.name
    return mesh


def apply_modifiers(obj):
    old = obj.data
    obj.data = evaluated_mesh(obj, old.name)
    obj.modifiers.clear()
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return obj


def bevel(obj, width, segments=3, angle_deg=30.0):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_deg)
    mod.harden_normals = True
    return mod


def subsurf(obj, levels=2):
    mod = obj.modifiers.new("Subdivision", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    return mod


def smooth(obj, angle_deg=30.0):
    """Smooth shading, keeping edges sharper than ``angle_deg`` crisp."""
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(angle_deg))
    return obj


def transform(obj, location=None, rotation_deg=None, scale=None):
    """Bake a transform into the mesh data (keeps the object at identity)."""
    m = Matrix.Identity(4)
    if scale is not None:
        m = Matrix.Diagonal((*scale, 1.0)) @ m
    if rotation_deg is not None:
        rx, ry, rz = (math.radians(a) for a in rotation_deg)
        m = (Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y")
             @ Matrix.Rotation(rx, 4, "X")) @ m
    if location is not None:
        m = Matrix.Translation(location) @ m
    obj.data.transform(m)
    obj.data.update()
    return obj
