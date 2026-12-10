"""Helpers for scripted bodywork: photo tracing, lofted pods and curved panels."""

import math

import bmesh
import bpy
from mathutils import Vector

from . import geom

# Camera match for the studio side photo (references/views.json): 546.2 px/m,
# front axle at x = 1143.8 px, ground at y = 894.3 px, front axle Y = -0.7075 m.
PX_PER_M = 546.2
AXLE_PX_X = 1143.8
GROUND_PX_Y = 894.3
AXLE_Y = -0.7075


def px(x, y):
    """Studio side photo pixel (x, y) -> model (Y, Z) in metres."""
    return (AXLE_Y + (AXLE_PX_X - x) / PX_PER_M, (GROUND_PX_Y - y) / PX_PER_M)


def px_y(x):
    return AXLE_Y + (AXLE_PX_X - x) / PX_PER_M


def px_z(y):
    return (GROUND_PX_Y - y) / PX_PER_M


def interp(points, t):
    """Piecewise-linear interpolation through (t, value) pairs sorted by t."""
    pts = sorted(points)
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return pts[-1][1]


def _superellipse(t, e):
    c, s = math.cos(t), math.sin(t)
    return (math.copysign(abs(c) ** (2.0 / e), c), math.copysign(abs(s) ** (2.0 / e), s))


def pod(name, stations, around=40, e_top=2.6, e_bottom=3.5, samples=4):
    """Loft a smooth closed volume along Y through superellipse cross-sections.

    stations: (y, z_top, z_bottom, half_width) tuples in order along the body.
    e_top / e_bottom: roundness of the upper and lower halves (2 = ellipse,
    larger = boxier). Stations are smoothed with a spline before lofting.
    """
    keys = [Vector(s) for s in stations]
    dense = [Vector(p) for p in geom.catmull_rom(keys, samples=samples)]
    sections = []
    for y, zt, zb, hw in dense:
        zc, hz = (zt + zb) / 2, max((zt - zb) / 2, 1e-4)
        hw = max(hw, 1e-4)
        loop = []
        for i in range(around):
            t = 2 * math.pi * i / around
            ux, uz = _superellipse(t, e_top if math.sin(t) >= 0 else e_bottom)
            loop.append((hw * ux, y, zc + hz * uz))
        sections.append(loop)
    return geom.loft(name, sections)


def pod_poly(name, stations, template, samples=4):
    """Loft along Y through a creased polygonal section scaled per station.

    template: closed section outline as (u, v) with u in [-1, 1] across the
    body and v in [0, 1] from bottom to top. Sharp corners in the template
    become creases running along the body (no subdivision is applied).
    """
    keys = [Vector(s) for s in stations]
    dense = [Vector(p) for p in geom.catmull_rom(keys, samples=samples)]
    sections = []
    for y, zt, zb, hw in dense:
        hw, h = max(hw, 1e-4), max(zt - zb, 1e-4)
        sections.append([(u * hw, y, zb + v * h) for u, v in template])
    return geom.loft(name, sections)


def template_half_width(template, v):
    """Half-width (in u) of a section template at height fraction v (right half)."""
    right = sorted((tv, tu) for tu, tv in template if tu >= 0)
    if v <= right[0][0]:
        return right[0][1]
    for (v0, u0), (v1, u1) in zip(right, right[1:]):
        if v <= v1:
            return u0 + (u1 - u0) * (v - v0) / max(v1 - v0, 1e-9)
    return right[-1][1]


def panel(name, outline_px, x_of, thickness=0.004, resolution=0.012, side=-1):
    """Curved panel cut to an outline traced in the studio side photo.

    outline_px: closed outline as photo pixels (x, y), in order.
    x_of(y, z): the panel's distance from the centreline (metres) at a point.
    side: -1 for the rider's right (the photographed side), +1 mirrors to the left.
    A grid surface over the outline's bounds is bent by x_of, thickened, then
    intersected with the outline extruded across the bike, which leaves clean edges.
    """
    outline = [px(x, y) for x, y in outline_px]
    smooth = [(p[0], p[1]) for p in geom.catmull_rom([Vector(o) for o in outline], samples=4, closed=True)]
    ys = [p[0] for p in smooth]
    zs = [p[1] for p in smooth]
    y0, y1, z0, z1 = min(ys) - 0.02, max(ys) + 0.02, min(zs) - 0.02, max(zs) + 0.02
    nu = max(2, int((y1 - y0) / resolution))
    nv = max(2, int((z1 - z0) / resolution))
    verts, faces = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            y = y0 + (y1 - y0) * i / nu
            z = z0 + (z1 - z0) * j / nv
            verts.append((side * x_of(y, z), y, z))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    sheet = geom.mesh_object(f"{name}_sheet", verts, faces)
    mod = sheet.modifiers.new("Thickness", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 0.0
    geom.apply_modifiers(sheet)
    cutter = geom.prism(f"{name}_outline", smooth, 0.0, 1.2)
    m = sheet.modifiers.new("Cut", "BOOLEAN")
    m.operation = "INTERSECT"
    m.solver = "EXACT"
    m.object = cutter
    geom.apply_modifiers(sheet)
    bpy.data.objects.remove(cutter)
    sheet.name = name
    sheet.data.name = name
    return sheet


def mirror_x(obj, name):
    """A mirrored copy across X = 0 (normals fixed)."""
    mesh = obj.data.copy()
    mesh.name = name
    for v in mesh.vertices:
        v.co.x = -v.co.x
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    copy = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(copy)
    return copy
