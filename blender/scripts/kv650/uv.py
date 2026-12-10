"""UV mapping for textured parts: cylindrical, planar and box projections."""

import math

import bmesh


def _with_uvs(obj, face_uvs):
    """Store face_uvs(face) -> [(u, v) per loop] into the object's 'UVMap' layer."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        for loop, uv in zip(face.loops, face_uvs(face)):
            loop[layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def cylindrical_x(obj, centre_yz, x_min, x_max):
    """u = angle round the X axis (0-1), v = X across [x_min, x_max]. Seams are fixed per face."""
    cy, cz = centre_yz
    mw = obj.matrix_world

    def face_uvs(face):
        pts = [mw @ l.vert.co for l in face.loops]
        us = [math.atan2(p.z - cz, p.y - cy) / (2 * math.pi) % 1.0 for p in pts]
        if max(us) - min(us) > 0.5:                       # face straddles the seam
            us = [u + 1.0 if u < 0.5 else u for u in us]
        return [(u, (p.x - x_min) / (x_max - x_min)) for u, p in zip(us, pts)]

    _with_uvs(obj, face_uvs)


def planar_x(obj, centre_yz, size):
    """Project along X: u, v = (Y, Z) around centre_yz, spanning `size` metres."""
    cy, cz = centre_yz
    mw = obj.matrix_world

    def face_uvs(face):
        return [((p.y - cy) / size + 0.5, (p.z - cz) / size + 0.5)
                for p in (mw @ l.vert.co for l in face.loops)]

    _with_uvs(obj, face_uvs)


def box(obj):
    """Box projection in metres: each face uses the two axes across its normal.

    UVs are in metres; each material's texture sets its own tiles per metre.
    """
    mw = obj.matrix_world
    rot = mw.to_3x3()

    def face_uvs(face):
        n = rot @ face.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        pick = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
        return [(p[pick[0]], p[pick[1]]) for p in (mw @ l.vert.co for l in face.loops)]

    _with_uvs(obj, face_uvs)
