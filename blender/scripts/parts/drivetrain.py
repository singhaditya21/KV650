"""SYS-D final drive: front and rear sprockets and the 520 chain.

Sprocket sizes are official (15T front, 46T rear); the chain pitch is the
520 standard (15.875 mm). The output shaft position and chain line are
estimates (see kv650/refs.py): no left-side photo exists yet.
"""

import math

from mathutils import Vector

from kv650 import geom, materials, parts, refs

SYSTEM = "SYS-D"
FRONT = Vector(refs.OUTPUT_SHAFT)
REAR = Vector(refs.REAR_AXLE[1:])
X = refs.CHAIN_X


def pitch_radius(teeth):
    return refs.CHAIN_PITCH / (2 * math.sin(math.pi / teeth))


def build():
    _sprocket("front", refs.FRONT_SPROCKET_T, FRONT, 10)
    _sprocket("rear", refs.REAR_SPROCKET_T, REAR, 11)
    _chain()


def _sprocket(end, teeth, centre, index):
    r = pitch_radius(teeth)
    outline = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        da = math.pi / teeth
        # Root, flank, tip, flank: a simple tooth form.
        for frac, rr in ((-0.5, r - 0.0052), (-0.22, r + 0.0005), (0.0, r + 0.0058), (0.22, r + 0.0005)):
            t = a + frac * 2 * da
            outline.append((rr * math.cos(t), rr * math.sin(t)))
    plate = geom.slab(f"{end}_sprocket", outline, 0.0, 0.008)
    holes = [geom.cylinder(f"{end}_bore", 0.014 if end == "front" else 0.052, 0.02, segments=32, axis="Z")]
    if end == "rear":
        for k in range(6):
            a = 2 * math.pi * k / 6 + math.pi / 6
            holes.append(geom.cylinder(f"rear_lightening_{k}", 0.016, 0.02, segments=20, axis="Z",
                                       center=(0.078 * math.cos(a), 0.078 * math.sin(a), 0)))
    geom.boolean_difference(plate, holes)
    # Lay the plate in the YZ plane: local X -> Y, local Y -> Z, local Z -> X.
    for v in plate.data.vertices:
        x, y, z = v.co
        v.co = (X + z, centre.x + x, centre.y + y)
    plate.data.update()
    geom.smooth(plate, 30)
    parts.register(plate, SYSTEM, index, f"{end}_sprocket", f"{end.title()} sprocket, {teeth}T",
                   materials.get("zinc_steel"), pivot=(X, centre.x, centre.y),
                   explode_dir=(1, 0, 0), explode_dist=0.12 if end == "front" else 0.16,
                   teeth=teeth, pitch_mm=round(refs.CHAIN_PITCH * 1000, 3),
                   pitch_radius_mm=round(r * 1000, 1))


def _chain_path():
    """Closed chain path (2D, Y-Z) around both sprockets: returns a point-at(s) function and length."""
    c1, c2 = FRONT, REAR
    r1, r2 = pitch_radius(refs.FRONT_SPROCKET_T), pitch_radius(refs.REAR_SPROCKET_T)
    e = (c2 - c1)
    d = e.length
    e.normalize()
    beta = math.acos((r1 - r2) / d)
    phi = math.atan2(e.y, e.x)
    n_up = Vector((math.cos(phi + beta), math.sin(phi + beta)))
    n_dn = Vector((math.cos(phi - beta), math.sin(phi - beta)))
    if n_up.y < n_dn.y:
        n_up, n_dn = n_dn, n_up
    a_up, a_dn = math.atan2(n_up.y, n_up.x), math.atan2(n_dn.y, n_dn.x)

    def arc(a0, a1, through):
        """Angles from a0 to a1, choosing the way round that passes `through`."""
        ccw = (a1 - a0) % (2 * math.pi)
        mid_ccw = a0 + ccw / 2
        if math.cos(mid_ccw - through) > 0:
            return a0, ccw
        return a0, -((a0 - a1) % (2 * math.pi))

    rear_a0, rear_sweep = arc(a_up, a_dn, math.atan2(e.y, e.x))
    front_a0, front_sweep = arc(a_dn, a_up, math.atan2(-e.y, -e.x))
    segs = [("line", c1 + n_up * r1, c2 + n_up * r2),
            ("arc", c2, r2, rear_a0, rear_sweep),
            ("line", c2 + n_dn * r2, c1 + n_dn * r1),
            ("arc", c1, r1, front_a0, front_sweep)]
    lengths = [(s[2] - s[1]).length if s[0] == "line" else abs(s[4]) * s[2] for s in segs]
    total = sum(lengths)

    def point(s):
        s %= total
        for seg, length in zip(segs, lengths):
            if s <= length:
                f = s / length
                if seg[0] == "line":
                    return seg[1] + (seg[2] - seg[1]) * f
                _, c, r, a0, sweep = seg
                a = a0 + sweep * f
                return c + Vector((math.cos(a), math.sin(a))) * r
            s -= length
        return segs[0][1]

    return point, total


def _chain():
    point, total = _chain_path()
    links = round(total / refs.CHAIN_PITCH)
    if links % 2:
        links += 1
    step = total / links
    pieces = []
    for k in range(links):
        p = point(k * step)
        q = point((k + 1) * step)
        pieces.append(geom.cylinder(f"roller_{k}", 0.0051, 0.0098, segments=10,
                                    center=(X, p.x, p.y)))
        mid, chord = (p + q) / 2, (q - p)
        angle = math.degrees(math.atan2(chord.y, chord.x))
        offset = 0.0062 if k % 2 == 0 else 0.0078      # inner and outer plates alternate
        for s in (-1, 1):
            plate = geom.box(f"plate_{k}_{s}", (0.0013, refs.CHAIN_PITCH + 0.007, 0.0118))
            geom.transform(plate, rotation_deg=(angle, 0, 0), location=(X + s * offset, mid.x, mid.y))
            pieces.append(plate)
    chain = geom.join(pieces, "drive_chain")
    geom.smooth(chain, 40)
    parts.register(chain, SYSTEM, 12, "drive_chain", f"Drive chain, 520, {links} links",
                   materials.get("chain_steel"), pivot=(X, *((FRONT + REAR) / 2)),
                   explode_dir=(1, 0, 0), explode_dist=0.22, links=links,
                   pitch_mm=round(refs.CHAIN_PITCH * 1000, 3),
                   length_mm=round(total * 1000), assumed="Chain line and output shaft position")
