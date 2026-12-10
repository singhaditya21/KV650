"""SYS-D final drive: 15T rubber-damped front sprocket assembly, 46T 5-stud rear sprocket,
and 114-link 520 O-ring drive chain (100x teardown grade).

Matches Kawasaki fiches E1361 (13144 front sprocket, 92200E splined tab lock washer,
92210 M20 output sprocket nut) and F2260 (42041-0087 46T rear sprocket with 5 x 10.4 mm
stud bores at r = 52 mm aligned to SYS-C_08's M10x1.25 carrier studs).

Rig & Chain contracts preserved:
  - SYS-D_10_front_sprocket: pivot_gltf, teeth=15, pitch_radius_mm
  - SYS-D_11_rear_sprocket:  pivot_gltf, teeth=46, pitch_radius_mm
  - SYS-D_12_drive_chain:    MUST remain a single simple mesh part (parts.register)
                             with links, pitch_mm, pivot_gltf for web/src/chain.js.
"""

import math

from mathutils import Vector

from kv650 import geom, hardware, materials, parts, refs

SYSTEM = "SYS-D"
FRONT = Vector(refs.OUTPUT_SHAFT)
REAR = Vector(refs.REAR_AXLE[1:])
X = refs.CHAIN_X


def pitch_radius(teeth):
    return refs.CHAIN_PITCH / (2 * math.sin(math.pi / teeth))


def build():
    _front_sprocket()
    _rear_sprocket()
    _chain()


def _sprocket_plate(name, teeth, centre, thick=0.007):
    r = pitch_radius(teeth)
    outline = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        da = math.pi / teeth
        for frac, rr in ((-0.5, r - 0.0052), (-0.22, r + 0.0005), (0.0, r + 0.0058), (0.22, r + 0.0005)):
            t = a + frac * 2 * da
            outline.append((rr * math.cos(t), rr * math.sin(t)))
    return geom.slab(name, outline, 0.0, thick), r


def _front_sprocket():
    """Fiche E1361: 15T rubber-damped output sprocket (13144), splined lock-tab washer (92200E),
    and M20x1.5 27 mm AF sprocket nut (92210)."""
    teeth = refs.FRONT_SPROCKET_T
    plate, r = _sprocket_plate("front_sprocket_15t", teeth, FRONT, thick=0.0072)
    geom.boolean_difference(plate, [
        geom.cylinder("fs_bore", 0.0126, 0.025, segments=28, axis="Z"),
    ])
    for v in plate.data.vertices:
        lx, ly, lz = v.co
        v.co = (X + lz, FRONT.x + lx, FRONT.y + ly)
    plate.data.update()

    asm = parts.register_assembly(
        SYSTEM, 10, "front_sprocket",
        f"Front output sprocket assembly, {teeth}T (E1361)",
        pivot=(X, FRONT.x, FRONT.y), explode_dir=(1, 0, 0), explode_dist=0.12,
        teeth=teeth, pitch_mm=round(refs.CHAIN_PITCH * 1000, 3),
        pitch_radius_mm=round(r * 1000, 1),
    )

    geom.smooth(plate, 32)
    parts.register_component(asm, 1, "sprocket_15t",
                             "15T carburized front sprocket (13144)",
                             plate, materials.get("black_oxide"),
                             pivot=(X, FRONT.x, FRONT.y))

    # Vulcanized rubber noise-damping shoulder cushion bonded to front sprocket faces
    damper = geom.revolve("front_spr_damper", [
        (0.016, X - 0.0065), (0.027, X - 0.0065), (0.027, X + 0.0065), (0.016, X + 0.0065),
    ], segments=32, axis="X", closed_profile=True)
    geom.transform(damper, location=(0.0, FRONT.x, FRONT.y))
    geom.smooth(damper, 32)
    parts.register_component(asm, 2, "noise_damper_ring",
                             "Front sprocket vulcanized rubber damper ring (13144)",
                             damper, materials.get("rubber"),
                             pivot=(X, FRONT.x, FRONT.y),
                             explode_dir=(1, 0, 0), explode_dist=0.03)

    # Splined tab lock washer (92200E)
    lw = hardware.place(hardware.washer("front_spr_lock_washer", 0.020, 0.038, 0.0015),
                        (X + 0.0066, FRONT.x, FRONT.y), (1, 0, 0))
    geom.smooth(lw, 32)
    parts.register_component(asm, 3, "lock_tab_washer",
                             "Output sprocket splined lock-tab washer (92200E)",
                             lw, materials.get("zinc_steel"),
                             pivot=(X + 0.007, FRONT.x, FRONT.y),
                             explode_dir=(1, 0, 0), explode_dist=0.065)

    # M20x1.5 sprocket nut (92210, 27 mm AF)
    nut = hardware.place(hardware.nut("front_spr_nut", 0.020, flange=True),
                         (X + 0.0082, FRONT.x, FRONT.y), (1, 0, 0))
    geom.smooth(nut, 35)
    parts.register_component(asm, 4, "output_sprocket_nut",
                             "Output shaft sprocket nut M20x1.5 (92210)",
                             nut, materials.get("zinc_steel"),
                             pivot=(X + 0.012, FRONT.x, FRONT.y),
                             explode_dir=(1, 0, 0), explode_dist=0.105, torque_nm=125)


def _rear_sprocket():
    """46T steel driven sprocket (42041) bored for 36 mm carrier spigot, 5 x 10.4 mm stud holes
    at r = 52 mm matching SYS-C_08 carrier studs, and 5 kidney lightening windows."""
    teeth = refs.REAR_SPROCKET_T
    plate, r = _sprocket_plate("rear_sprocket_46t", teeth, REAR, thick=0.0068)
    holes = [geom.cylinder("rs_spigot_bore", 0.0355, 0.025, segments=36, axis="Z")]
    stud_r = 0.052
    for b in range(5):
        tb = 2 * math.pi * b / 5
        # 10.4 mm clearance hole for M10x1.25 carrier stud
        holes.append(geom.cylinder(f"rs_stud_hole_{b}", 0.0052, 0.025, segments=16, axis="Z",
                                   center=(stud_r * math.cos(tb), stud_r * math.sin(tb), 0)))
        # Radial lightening window staggered between studs
        wa = tb + math.pi / 5
        holes.append(geom.cylinder(f"rs_win_{b}", 0.0155, 0.025, segments=22, axis="Z",
                                   center=(0.084 * math.cos(wa), 0.084 * math.sin(wa), 0)))
    geom.boolean_difference(plate, holes)
    for v in plate.data.vertices:
        lx, ly, lz = v.co
        v.co = (X + lz, REAR.x + lx, REAR.y + ly)
    plate.data.update()
    geom.smooth(plate, 32)
    parts.register(plate, SYSTEM, 11, "rear_sprocket", f"Rear driven sprocket, {teeth}T (42041)",
                   materials.get("zinc_steel"), pivot=(X, REAR.x, REAR.y),
                   explode_dir=(1, 0, 0), explode_dist=0.16,
                   teeth=teeth, pitch_mm=round(refs.CHAIN_PITCH * 1000, 3),
                   pitch_radius_mm=round(r * 1000, 1))


def _chain_path():
    """Closed chain path (2D, Y-Z) around both sprockets."""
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
        pieces.append(geom.cylinder(f"pin_{k}", 0.0026, 0.0188, segments=8,
                                    center=(X, p.x, p.y)))
        mid, chord = (p + q) / 2, (q - p)
        angle = math.degrees(math.atan2(chord.y, chord.x))
        offset = 0.0062 if k % 2 == 0 else 0.0078
        for s in (-1, 1):
            plate = geom.box(f"plate_{k}_{s}", (0.0013, refs.CHAIN_PITCH + 0.007, 0.0118))
            geom.transform(plate, rotation_deg=(angle, 0, 0), location=(X + s * offset, mid.x, mid.y))
            pieces.append(plate)
    chain = geom.join(pieces, "drive_chain")
    geom.smooth(chain, 40)
    parts.register(chain, SYSTEM, 12, "drive_chain", f"Drive chain, EK 520 O-ring, {links} links (92057)",
                   materials.get("chain_steel"), pivot=(X, *((FRONT + REAR) / 2)),
                   explode_dir=(1, 0, 0), explode_dist=0.22, links=links,
                   pitch_mm=round(refs.CHAIN_PITCH * 1000, 3),
                   length_mm=round(total * 1000))
