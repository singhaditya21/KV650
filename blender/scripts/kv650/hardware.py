"""Standard hardware: bolts, nuts, washers, O-rings, circlips, bushes and coil springs.

Every builder makes its piece at the origin along +Z (a bolt's head sits on z = 0 and
its shank runs down -Z, so z = 0 is the seating face). ``place`` then puts a piece at a
point with its +Z along a given direction. Sizes are in metres; thread pitch and
fillets are left out, chamfers and bevels are kept because they catch the light.
"""

import math

from mathutils import Matrix, Vector

from . import geom


def place(obj, point, direction):
    """Move a piece built along +Z so its origin sits at ``point`` and +Z points along ``direction``."""
    d = Vector(direction).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    obj.data.transform(Matrix.Translation(Vector(point)) @ rot)
    obj.data.update()
    return obj


def _revolve(name, profile, segments):
    return geom.revolve(name, profile, segments=segments, axis="Z", closed_profile=True)


def hex_bolt(name, d, length, flange=True):
    """Hex flange bolt: across-flats about 1.5 d, head height about 0.7 d, optional flange."""
    af = 1.5 * d
    head_h = 0.7 * d
    head = geom.cylinder(f"{name}_head", af / math.sqrt(3), head_h, segments=6, axis="Z",
                         center=(0, 0, head_h / 2 + (0.15 * d if flange else 0)))
    geom.bevel(head, 0.08 * d, segments=1, angle_deg=40)
    geom.apply_modifiers(head)
    pieces = [head]
    if flange:
        pieces.append(_revolve(f"{name}_flange", [(0.0, 0.0), (0.95 * af, 0.0), (0.95 * af, 0.05 * d),
                                                   (0.6 * af, 0.15 * d), (0.0, 0.15 * d)], 24))
    pieces.append(_revolve(f"{name}_shank", [(0.0, -length + 0.1 * d), (0.4 * d, -length),
                                              (0.5 * d, -length + 0.1 * d), (0.5 * d, 0.0), (0.0, 0.0)], 16))
    return geom.join(pieces, name)


def socket_bolt(name, d, length):
    """Socket head cap screw: round knurl-free head 1.5 d across, d tall, hex socket."""
    r = 0.75 * d
    s = 0.43 * d                                # socket across-corners radius
    head = _revolve(f"{name}_head", [(0.0, d - 0.5 * d), (s, d - 0.5 * d), (s, d), (r - 0.08 * d, d),
                                      (r, d - 0.08 * d), (r, 0.0), (0.0, 0.0)], 24)
    shank = _revolve(f"{name}_shank", [(0.0, -length + 0.1 * d), (0.4 * d, -length),
                                        (0.5 * d, -length + 0.1 * d), (0.5 * d, 0.0), (0.0, 0.0)], 16)
    return geom.join([head, shank], name)


def nut(name, d, height=None, flange=False):
    """Hex nut around a hole of diameter d; across flats 1.5 d (a castle or flange nut is close enough)."""
    h = height or 0.8 * d
    af = 1.5 * d
    body = geom.cylinder(f"{name}_hex", af / math.sqrt(3), h, segments=6, axis="Z", center=(0, 0, h / 2))
    hole = geom.cylinder(f"{name}_hole", 0.5 * d, h * 3, segments=16, axis="Z", center=(0, 0, h / 2))
    geom.boolean_difference(body, [hole])
    geom.bevel(body, 0.06 * d, segments=1, angle_deg=40)
    geom.apply_modifiers(body)
    if not flange:
        return body
    fl = washer(f"{name}_flange", d, 0.95 * af, 0.12 * d)
    return geom.join([body, fl], name)


def washer(name, inner_d, outer_d, thickness):
    ri, ro = inner_d / 2, outer_d / 2
    return _revolve(name, [(ri, 0.0), (ro, 0.0), (ro, thickness), (ri, thickness)], 32)


def o_ring(name, inner_d, section_d, segments=40):
    """O-ring (torus) lying in the XY plane, centred on z = section_d / 2."""
    r = inner_d / 2 + section_d / 2
    pts = [(r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments), section_d / 2)
           for k in range(segments)]
    return geom.tube(name, pts, section_d / 2, segments=8, cyclic=True, caps=False, smooth=False)


def circlip(name, diameter, wire_d, gap_deg=40):
    """Wire circlip: an open ring with a small gap."""
    r = diameter / 2
    n = 36
    a0, a1 = math.radians(gap_deg / 2), 2 * math.pi - math.radians(gap_deg / 2)
    pts = [(r * math.cos(a0 + (a1 - a0) * k / n), r * math.sin(a0 + (a1 - a0) * k / n), wire_d / 2)
           for k in range(n + 1)]
    return geom.tube(name, pts, wire_d / 2, segments=6, smooth=False)


def bush(name, inner_d, outer_d, length):
    """Plain sleeve bush or spacer."""
    return washer(name, inner_d, outer_d, length)


def coil_spring(name, mean_d, wire_d, free_length, coils, closed_ends=True):
    """Compression spring along +Z from z = 0; ends ground flat (closed coils at each end)."""
    r = mean_d / 2
    steps = max(24, int(coils * 20))
    pts = []
    for i in range(steps + 1):
        f = i / steps
        a = 2 * math.pi * coils * f
        # Closed ends: the first and last turn have almost no pitch.
        if closed_ends:
            e = 1.0 / coils
            if f < e:
                z = wire_d * f / e
            elif f > 1 - e:
                z = free_length - wire_d * (1 - f) / e
            else:
                z = wire_d + (free_length - 2 * wire_d) * (f - e) / (1 - 2 * e)
        else:
            z = free_length * f
        pts.append((r * math.cos(a), r * math.sin(a), z))
    return geom.tube(name, pts, wire_d / 2, segments=8, smooth=False)
