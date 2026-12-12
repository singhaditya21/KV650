"""100x-grade ISO / JIS metric fasteners, seals, retaining rings and rolling bearings.

Every builder creates its component at the origin aligned with +Z:
  - Bolts & screws: under-head seating plane sits at z = 0, head extends into +Z,
    and shank/threads run down -Z to z = -length.
  - Nuts, washers, seals, bearings & bushes: bottom face sits at z = 0 and body
    extends to z = +height / +width / +length.

``place(obj, point, direction)`` orients +Z along ``direction`` and puts z = 0 at ``point``.

At 100x magnification (~27 mm field of view), primitive cylinders fail. These builders
generate real 60-degree helical ISO metric V-threads, 30-degree turned washer-faced hex
chamfers, 6-flat recessed Allen sockets with drill-point bottoms, JIS cruciform slots,
cross-drilled fluid banjo bolts, hollow bleed nipples, lugged circlips with pliers holes,
radial-lip oil seals, and multi-element ball and needle bearings.
"""

import math

import bmesh
from mathutils import Matrix, Vector

from . import geom

# Kawasaki / JIS B 1189 standard metric pitch (m) and across-flats wrench size (m).
# Diameters are in metres; lookup picks the nearest nominal size.
_JIS_SPECS = [
    (0.003, 0.0005, 0.0055, 0.0025),   # M3:  P=0.5,  AF=5.5, Allen=2.5
    (0.004, 0.0007, 0.0070, 0.0030),   # M4:  P=0.7,  AF=7.0, Allen=3.0
    (0.005, 0.0008, 0.0080, 0.0040),   # M5:  P=0.8,  AF=8.0, Allen=4.0
    (0.006, 0.0010, 0.0100, 0.0050),   # M6:  P=1.0,  AF=10,  Allen=5.0
    (0.007, 0.0010, 0.0080, 0.0050),   # M7:  P=1.0,  AF=8.0  (bleed nipple)
    (0.008, 0.00125, 0.0120, 0.0060),  # M8:  P=1.25, AF=12,  Allen=6.0
    (0.010, 0.00125, 0.0140, 0.0080),  # M10: P=1.25, AF=14,  Allen=8.0 (JIS fine)
    (0.012, 0.00125, 0.0170, 0.0100),  # M12: P=1.25, AF=17,  Allen=10
    (0.014, 0.0015, 0.0190, 0.0120),   # M14: P=1.5,  AF=19,  Allen=12
    (0.016, 0.0015, 0.0220, 0.0140),   # M16: P=1.5,  AF=22,  Allen=14
    (0.018, 0.0015, 0.0240, 0.0140),   # M18: P=1.5,  AF=24,  Allen=14
    (0.020, 0.0015, 0.0270, 0.0170),   # M20: P=1.5,  AF=27,  Allen=17
    (0.022, 0.0015, 0.0300, 0.0170),   # M22: P=1.5,  AF=30
    (0.024, 0.0015, 0.0320, 0.0190),   # M24: P=1.5,  AF=32
]


def metric_spec(d):
    """Return (pitch, hex_af, allen_af) in metres for nominal diameter ``d``."""
    _, pitch, af, allen = min(_JIS_SPECS, key=lambda row: abs(row[0] - d))
    scale = d / min(_JIS_SPECS, key=lambda row: abs(row[0] - d))[0]
    if abs(scale - 1.0) > 0.18:
        return (0.15 * d, 1.5 * d, 0.8 * d)
    return (pitch, af, allen)


def place(obj, point, direction):
    """Move a piece built along +Z so its origin sits at ``point`` and +Z points along ``direction``."""
    d = Vector(direction).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    obj.data.transform(Matrix.Translation(Vector(point)) @ rot)
    obj.data.update()
    return obj


def _revolve(name, profile, segments=32):
    return geom.revolve(name, profile, segments=segments, axis="Z", closed_profile=True)


def _hex_radius(af, theta):
    """Exact radius from Z axis to a 6-flat hexagon of across-flats ``af`` at angle ``theta``."""
    sector = ((theta + math.pi / 6.0) % (math.pi / 3.0)) - math.pi / 6.0
    return (0.5 * af) / math.cos(sector)


def tapped_bore_cutter(name, d, depth, pitch=None, through=False, countersink=True, segments=22):
    """Manifold solid-of-revolution cutter for a female tapped metric hole along -Z from z = 0.

    Produces a 45-deg mouth countersink at z = 0, internal 60-deg ISO V-thread ridges between
    tap-drill minor radius and major root radius at exact metric pitch, and a 118-deg conical
    drill-point bottom on blind bores (or clean exit plug on through-bores).
    """
    p_std, _, _ = metric_spec(d)
    P = pitch or p_std
    r_maj = 0.5 * d + 0.00008
    r_min = max(0.24 * d, r_maj - 0.52 * P)
    r_cs = (r_maj + 0.55 * P) if countersink else r_maj

    prof = [(0.0, 0.0025), (r_cs, 0.0025), (r_cs, 0.0)]
    z_cur = -(r_cs - r_min)
    prof.append((r_min, z_cur))

    z_end = -depth + (0.0004 if through else max(0.6 * P, r_min * 0.60))
    turns = max(2, min(14, int((z_cur - z_end) / P)))
    for k in range(turns):
        z0 = z_cur - k * P
        if z0 - 0.88 * P <= z_end:
            break
        prof.append((r_maj, z0 - 0.36 * P))
        prof.append((r_maj, z0 - 0.50 * P))
        prof.append((r_min, z0 - 0.86 * P))

    if through:
        prof.extend([(r_min, -depth), (r_cs, -depth - 0.0025), (0.0, -depth - 0.0025)])
    else:
        tip_cone = r_min * 0.58
        prof.extend([(r_min, -depth + tip_cone), (0.0, -depth)])
    return _revolve(name, prof, segments=segments)


# ---------------------------------------------------------------- helical metric threads


def threaded_shank(name, d, length, pitch=None, thread_length=None, segments=None, z_top=0.0):
    """Manifold helical ISO 60-degree metric threaded shank from ``z_top`` down to ``z_top - length``.

    Builds a continuous spiral V-thread ribbon with smooth runout at both ends, an unthreaded
    grip shoulder when ``length > thread_length``, and a 45-degree chamfered tip.
    """
    if segments is None:
        segments = 14 if d <= 0.0085 else 18
    p_std, _, _ = metric_spec(d)
    P = pitch or p_std
    r_maj = 0.5 * d
    # ISO 68-1 thread height H = (sqrt(3)/2) * P; working depth 5/8 H = 0.5413 P.
    depth = 0.54 * P
    r_min = max(0.22 * d, r_maj - depth)

    # Standard JIS thread length: full thread on short bolts, ~2d + 6 mm on longer bolts.
    if thread_length is None:
        std_tl = 2.0 * d + 0.006
        thread_length = length if length <= std_tl + 2.5 * P else std_tl
    thread_length = min(length, max(2.5 * P, thread_length))

    z_bot = z_top - length
    chamfer = min(0.95 * P, 0.22 * length, r_maj - 0.35 * r_min)
    z_thread_end = z_bot + chamfer
    z_thread_start = min(z_top - 0.35 * P, z_bot + thread_length)
    span = max(1.5 * P, z_thread_start - z_thread_end)
    turns = max(2, int(round(span / P)))
    P_eff = span / turns

    verts = []
    faces = []

    def add_ring(z_val, r_val):
        base = len(verts)
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments
            verts.append((r_val * math.cos(ang), r_val * math.sin(ang), z_val))
        return base

    def bridge_rings(ra, rb):
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((ra + i, ra + j, rb + j, rb + i))

    # Top pole + unthreaded grip shoulder down to thread run-in.
    top_pole = len(verts)
    verts.append((0.0, 0.0, z_top))
    r_top_ring = add_ring(z_top, r_maj)
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((top_pole, r_top_ring + i, r_top_ring + j))

    prev_ring = r_top_ring
    if z_top - z_thread_start > 0.6 * P_eff:
        neck_up = add_ring(z_thread_start + 0.35 * P_eff, r_maj)
        bridge_rings(prev_ring, neck_up)
        prev_ring = neck_up
    run_in = add_ring(z_thread_start, r_min)
    bridge_rings(prev_ring, run_in)

    # Helical spiral: k = 0 .. (turns + 1) * segments.
    # For k in [0, turns * segments], root vertex v0(k), crest-upper v1(k), crest-lower v2(k).
    # For k in (turns * segments, (turns + 1) * segments], extra root boundary v0(k) clamped to z_thread_end.
    total_k = turns * segments
    end_k = (turns + 1) * segments
    v0_idx = {}
    v1_idx = {}
    v2_idx = {}

    for k in range(end_k + 1):
        ang = 2.0 * math.pi * (k % segments) / segments
        ca, sa = math.cos(ang), math.sin(ang)
        u = k / segments
        z0_raw = z_thread_start - P_eff * u
        z0 = max(z_thread_end, min(z_thread_start, z0_raw))
        v0_idx[k] = len(verts)
        verts.append((r_min * ca, r_min * sa, z0))

        if k <= total_k:
            # Smooth lead-in / lead-out taper over the first and last 0.65 turn so crests merge cleanly.
            taper = min(1.0, u / 0.65, (turns - u) / 0.65)
            taper = max(0.0, taper)
            rc = r_min + depth * taper
            z1 = max(z_thread_end, min(z_thread_start, z0_raw - 0.42 * P_eff))
            z2 = max(z_thread_end, min(z_thread_start, z0_raw - 0.56 * P_eff))
            v1_idx[k] = len(verts)
            verts.append((rc * ca, rc * sa, z1))
            v2_idx[k] = len(verts)
            verts.append((rc * ca, rc * sa, z2))

    # Stitch horizontal run_in circle (z = z_thread_start) to the first turn of the helix (k = 0..segments).
    # At k = 0 (angle 0), the spiral's left boundary has 3 edges: v0[0] -> v1[0] -> v2[0] -> v0[segments].
    for i in range(segments - 1):
        faces.append((run_in + i, run_in + i + 1, v0_idx[i + 1], v0_idx[i]))
    s_last = segments - 1
    faces.append((run_in + s_last, run_in + 0, v0_idx[0], v0_idx[s_last]))
    faces.append((v0_idx[s_last], v0_idx[0], v1_idx[0]))
    faces.append((v0_idx[s_last], v1_idx[0], v2_idx[0]))
    faces.append((v0_idx[s_last], v2_idx[0], v0_idx[segments]))

    # Helical thread flanks & crest ribbon.
    for k in range(total_k):
        faces.append((v0_idx[k], v0_idx[k + 1], v1_idx[k + 1], v1_idx[k]))
        faces.append((v1_idx[k], v1_idx[k + 1], v2_idx[k + 1], v2_idx[k]))
        faces.append((v2_idx[k], v2_idx[k + 1], v0_idx[k + 1 + segments], v0_idx[k + segments]))

    # Stitch the bottom boundary of the helix (k = total_k .. end_k) to a horizontal ring at z_thread_end.
    # At k = total_k (angle 0), the spiral's right boundary has 3 edges: v0[total_k] -> v1[total_k] -> v2[total_k] -> v0[end_k].
    run_out = add_ring(z_thread_end, r_min)
    faces.append((v0_idx[total_k], v0_idx[total_k + 1], v1_idx[total_k]))
    faces.append((v1_idx[total_k], v0_idx[total_k + 1], v2_idx[total_k]))
    faces.append((v2_idx[total_k], v0_idx[total_k + 1], run_out + 1, run_out + 0))
    faces.append((v2_idx[total_k], run_out + 0, v0_idx[end_k]))
    for i in range(1, segments):
        j = (i + 1) % segments
        k = total_k + i
        faces.append((v0_idx[k], v0_idx[k + 1], run_out + j, run_out + i))

    # 45-degree chamfered tip + bottom pole.
    r_tip = max(0.12 * d, r_min - chamfer * 0.85)
    tip_ring = add_ring(z_bot, r_tip)
    bridge_rings(run_out, tip_ring)
    bot_pole = len(verts)
    verts.append((0.0, 0.0, z_bot))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((tip_ring + i, tip_ring + j, bot_pole))

    obj = geom.mesh_object(name, verts, faces, recalc_normals=False)
    # Remove any zero-area triangles where clamped lead-in/out vertices coincide, and ensure outward normals.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.validate()
    obj.data.update()
    return obj


# ---------------------------------------------------------------- analytic hex heads, sockets & nuts


def _chamfered_hex_head(name, af, z_base, height, washer_face=True, dished=True, bot_chamfer=False,
                        sub_per_flat=3):
    """6-flat hex head with a lathe-turned 30-degree conical top chamfer (producing the classic
    hyperbolic chamfer arcs on each hex flat and circular top washer face)."""
    n = 6 * sub_per_flat
    tan30 = math.tan(math.radians(30.0))
    r_face = 0.465 * af
    r_corner = af / math.sqrt(3.0)
    max_drop = (r_corner - r_face) * tan30

    verts = []
    faces = []

    def ring_from_fn(fn):
        base = len(verts)
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            r, z = fn(ang)
            verts.append((r * math.cos(ang), r * math.sin(ang), z))
        return base

    def bridge(ra, rb):
        for i in range(n):
            j = (i + 1) % n
            faces.append((ra + i, ra + j, rb + j, rb + i))

    z_top = z_base + height
    bot_pole = len(verts)
    verts.append((0.0, 0.0, z_base))

    if bot_chamfer:
        r_bot_face = ring_from_fn(lambda a: (r_face, z_base))
        for i in range(n):
            faces.append((bot_pole, r_bot_face + i, r_bot_face + (i + 1) % n))
        r_bot_hex = ring_from_fn(lambda a: (_hex_radius(af, a),
                                            z_base + max(0.0, _hex_radius(af, a) - r_face) * tan30))
        bridge(r_bot_face, r_bot_hex)
        prev = r_bot_hex
    else:
        if washer_face:
            r_wf0 = ring_from_fn(lambda a: (0.47 * af, z_base))
            r_wf1 = ring_from_fn(lambda a: (0.47 * af, z_base + 0.035 * height))
            for i in range(n):
                faces.append((bot_pole, r_wf0 + i, r_wf0 + (i + 1) % n))
            bridge(r_wf0, r_wf1)
            r_bot_hex = ring_from_fn(lambda a: (_hex_radius(af, a), z_base + 0.035 * height))
            bridge(r_wf1, r_bot_hex)
            prev = r_bot_hex
        else:
            r_bot_hex = ring_from_fn(lambda a: (_hex_radius(af, a), z_base))
            for i in range(n):
                faces.append((bot_pole, r_bot_hex + i, r_bot_hex + (i + 1) % n))
            prev = r_bot_hex

    r_top_hex = ring_from_fn(lambda a: (_hex_radius(af, a),
                                        z_top - max(0.0, _hex_radius(af, a) - r_face) * tan30))
    bridge(prev, r_top_hex)
    r_top_face = ring_from_fn(lambda a: (r_face, z_top))
    bridge(r_top_hex, r_top_face)

    if dished and height > 1.5 * max_drop:
        # Subtle forged JIS head indent inside the top ring.
        r_dish_rim = ring_from_fn(lambda a: (0.31 * af, z_top))
        r_dish_in = ring_from_fn(lambda a: (0.27 * af, z_top - 0.07 * height))
        bridge(r_top_face, r_dish_rim)
        bridge(r_dish_rim, r_dish_in)
        top_pole = len(verts)
        verts.append((0.0, 0.0, z_top - 0.07 * height))
        for i in range(n):
            faces.append((r_dish_in + i, r_dish_in + (i + 1) % n, top_pole))
    else:
        top_pole = len(verts)
        verts.append((0.0, 0.0, z_top))
        for i in range(n):
            faces.append((r_top_face + i, r_top_face + (i + 1) % n, top_pole))

    return geom.mesh_object(name, verts, faces)


def hex_bolt(name, d, length, flange=True, thread_length=None, af=None):
    """JIS hex or hex-flange bolt with 30-degree chamfered wrench flats and helical metric threads."""
    pitch, std_af, _ = metric_spec(d)
    af = af or (std_af if not flange or d >= 0.008 else (0.008 if abs(d - 0.006) < 0.0006 else std_af))
    head_h = 0.68 * d if not flange else 0.64 * d
    flange_h = 0.22 * d if flange else 0.0

    pieces = []
    if flange:
        r_fl = max(0.66 * af, 1.05 * d)
        fl = _revolve(f"{name}_flange", [
            (0.0, 0.0),
            (r_fl - 0.04 * d, 0.0),
            (r_fl, 0.04 * d),
            (r_fl, 0.11 * d),
            (0.51 * af, flange_h),
            (0.0, flange_h),
        ], segments=28)
        pieces.append(fl)

    head = _chamfered_hex_head(f"{name}_head", af, flange_h, head_h,
                               washer_face=not flange, dished=(d >= 0.006))
    pieces.append(head)

    if length > 0:
        shank = threaded_shank(f"{name}_shank", d, length, pitch=pitch,
                               thread_length=thread_length,
                               segments=14 if d <= 0.0085 else (18 if d <= 0.012 else 22))
        pieces.append(shank)

    return geom.join(pieces, name)


def _allen_head(name, d, head_r, head_h, allen_af, socket_depth, style="cap", flange_r=None):
    """Cap, button or countersunk head with a true 6-flat internal hex Allen socket."""
    n = 24  # multiple of 6 so every Allen corner lands cleanly on a vertex ray
    verts = []
    faces = []

    def ring_fn(fn):
        base = len(verts)
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            r, z = fn(ang)
            verts.append((r * math.cos(ang), r * math.sin(ang), z))
        return base

    def bridge(ra, rb):
        for i in range(n):
            j = (i + 1) % n
            faces.append((ra + i, ra + j, rb + j, rb + i))

    bot_pole = len(verts)
    verts.append((0.0, 0.0, 0.0 if style != "countersunk" else -head_h))

    if style == "countersunk":
        # 90-degree countersunk head sits from z = -head_h (meets shank) up to flush top z = 0.
        r0 = ring_fn(lambda a: (0.5 * d, -head_h))
        for i in range(n):
            faces.append((bot_pole, r0 + i, r0 + (i + 1) % n))
        r1 = ring_fn(lambda a: (head_r, -0.06 * head_h))
        r2 = ring_fn(lambda a: (head_r - 0.04 * d, 0.0))
        bridge(r0, r1)
        bridge(r1, r2)
        z_top = 0.0
        outer_top = r2
    elif style == "button":
        r_base = flange_r or head_r
        r0 = ring_fn(lambda a: (r_base, 0.0))
        for i in range(n):
            faces.append((bot_pole, r0 + i, r0 + (i + 1) % n))
        r1 = ring_fn(lambda a: (r_base, 0.14 * head_h))
        r2 = ring_fn(lambda a: (0.88 * head_r, 0.58 * head_h))
        r3 = ring_fn(lambda a: (0.68 * head_r, 0.90 * head_h))
        r4 = ring_fn(lambda a: (0.54 * head_r, head_h))
        bridge(r0, r1)
        bridge(r1, r2)
        bridge(r2, r3)
        bridge(r3, r4)
        z_top = head_h
        outer_top = r4
    else:
        # Cylindrical ISO 4762 socket head cap screw with chamfered top & bottom edges.
        r0 = ring_fn(lambda a: (head_r - 0.05 * d, 0.0))
        for i in range(n):
            faces.append((bot_pole, r0 + i, r0 + (i + 1) % n))
        r1 = ring_fn(lambda a: (head_r, 0.05 * d))
        r2 = ring_fn(lambda a: (head_r, head_h - 0.09 * d))
        r3 = ring_fn(lambda a: (head_r - 0.09 * d, head_h))
        bridge(r0, r1)
        bridge(r1, r2)
        bridge(r2, r3)
        z_top = head_h
        outer_top = r3

    # Chamfered mouth into the 6-flat Allen broached socket + 118-degree drill-point floor.
    mouth_r = min(0.58 * allen_af / math.cos(math.pi / 6.0) + 0.04 * d, head_r - 0.10 * d)
    r_mouth = ring_fn(lambda a: (mouth_r, z_top))
    bridge(outer_top, r_mouth)

    z_sock_top = z_top - 0.07 * d
    z_sock_bot = z_top - socket_depth
    r_sock_top = ring_fn(lambda a: (_hex_radius(allen_af, a), z_sock_top))
    r_sock_bot = ring_fn(lambda a: (_hex_radius(allen_af, a), z_sock_bot))
    bridge(r_mouth, r_sock_top)
    bridge(r_sock_top, r_sock_bot)

    cone_tip = len(verts)
    verts.append((0.0, 0.0, z_sock_bot - 0.28 * allen_af))
    for i in range(n):
        faces.append((r_sock_bot + i, r_sock_bot + (i + 1) % n, cone_tip))

    return geom.mesh_object(name, verts, faces)


def socket_bolt(name, d, length, thread_length=None):
    """ISO 4762 socket-head cap screw with 6-flat Allen socket and helical metric threads."""
    pitch, _, allen_af = metric_spec(d)
    head = _allen_head(f"{name}_head", d, 0.75 * d, 1.0 * d, allen_af, 0.52 * d, style="cap")
    if length <= 0:
        return head
    shank = threaded_shank(f"{name}_shank", d, length, pitch=pitch,
                           thread_length=thread_length,
                           segments=14 if d <= 0.0085 else (18 if d <= 0.012 else 22))
    return geom.join([head, shank], name)


def button_bolt(name, d, length, flange=False, thread_length=None):
    """ISO 7380 button-head Allen bolt (common on Kawasaki heat shields and fairing stays)."""
    pitch, _, allen_af = metric_spec(d)
    allen = max(0.0025, allen_af * 0.85)
    head_r = 0.88 * d
    fl_r = 1.08 * d if flange else None
    head = _allen_head(f"{name}_head", d, head_r, 0.55 * d, allen, 0.32 * d,
                       style="button", flange_r=fl_r)
    shank = threaded_shank(f"{name}_shank", d, length, pitch=pitch, thread_length=thread_length)
    return geom.join([head, shank], name)


def countersunk_bolt(name, d, length, thread_length=None):
    """ISO 10642 flat countersunk Allen screw (z = 0 is flush top surface)."""
    pitch, _, allen_af = metric_spec(d)
    allen = max(0.0025, allen_af * 0.80)
    head_h = 0.55 * d
    head = _allen_head(f"{name}_head", d, 1.0 * d, head_h, allen, 0.34 * d, style="countersunk")
    if length <= head_h:
        return head
    shank = threaded_shank(f"{name}_shank", d, length - head_h, pitch=pitch,
                           thread_length=thread_length, z_top=-head_h)
    return geom.join([head, shank], name)


def jis_screw(name, d, length, head="pan"):
    """JIS B 1111 cross-recessed pan or truss screw with 4-wing cruciform slot and metric threads."""
    pitch, _, _ = metric_spec(d)
    hr = 0.95 * d if head == "pan" else 1.12 * d
    hh = 0.62 * d if head == "pan" else 0.52 * d
    dome = _revolve(f"{name}_head", [
        (0.0, 0.0), (hr, 0.0), (hr, 0.30 * hh),
        (0.92 * hr, 0.68 * hh), (0.72 * hr, 0.93 * hh),
        (0.45 * hr, hh), (0.0, hh),
    ], segments=24)
    # Cruciform JIS slot cutter (two tapered crossed blades + central driver cone).
    slot_w = 0.22 * d
    slot_l = 1.05 * d
    slot_d = 0.58 * hh
    b1 = geom.box(f"{name}_slot_a", (slot_l, slot_w, slot_d * 2), center=(0, 0, hh))
    b2 = geom.box(f"{name}_slot_b", (slot_w, slot_l, slot_d * 2), center=(0, 0, hh))
    geom.boolean_difference(dome, [b1, b2])
    shank = threaded_shank(f"{name}_shank", d, length, pitch=pitch, thread_length=length)
    return geom.join([dome, shank], name)


def stud(name, d, length, bottom_thread=None, top_thread=None):
    """Double-ended threaded stud: z = 0 sits at the casting deck; bottom screws into -Z, top into +Z."""
    pitch, _, _ = metric_spec(d)
    bt = bottom_thread or min(0.42 * length, 1.5 * d)
    tt = top_thread or min(0.46 * length, 1.8 * d)
    lower = threaded_shank(f"{name}_lower", d, bt, pitch=pitch, thread_length=bt, z_top=0.0)
    upper = threaded_shank(f"{name}_upper", d, length - bt, pitch=pitch, thread_length=tt, z_top=0.0)
    upper.data.transform(Matrix.Rotation(math.pi, 4, "X"))
    geom.recalc_normals(upper)
    return geom.join([lower, upper], name)


# ---------------------------------------------------------------- nuts


def nut(name, d, height=None, flange=False, lock=False, castle=False, af=None):
    """Chamfered 6-flat metric hex nut with internal thread ridges, optional flange, nylon insert or castle slots."""
    pitch, std_af, _ = metric_spec(d)
    af = af or std_af
    h = height or (0.88 * d if not flange else 0.95 * d)
    fl_h = 0.20 * d if flange else 0.0
    hex_h = h - fl_h
    n = 24  # multiple of 6
    tan30 = math.tan(math.radians(30.0))
    r_face = 0.465 * af
    r_min = 0.5 * d
    r_maj = r_min + 0.50 * pitch

    verts = []
    faces = []

    def ring_fn(fn):
        base = len(verts)
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            r, z = fn(ang)
            verts.append((r * math.cos(ang), r * math.sin(ang), z))
        return base

    def bridge(ra, rb):
        for i in range(n):
            j = (i + 1) % n
            faces.append((ra + i, ra + j, rb + j, rb + i))

    # Exterior shell from z = 0 up to z = h (or h + collar on locknut).
    ext_rings = []
    if flange:
        r_fl = max(0.66 * af, 1.08 * d)
        ext_rings.append(ring_fn(lambda a: (r_fl - 0.03 * d, 0.0)))
        ext_rings.append(ring_fn(lambda a: (r_fl, 0.04 * d)))
        ext_rings.append(ring_fn(lambda a: (r_fl, 0.11 * d)))
        ext_rings.append(ring_fn(lambda a: (_hex_radius(af, a), fl_h)))
    else:
        ext_rings.append(ring_fn(lambda a: (r_face, 0.0)))
        ext_rings.append(ring_fn(lambda a: (_hex_radius(af, a),
                                            max(0.0, _hex_radius(af, a) - r_face) * tan30)))

    z_hex_top = fl_h + hex_h
    ext_rings.append(ring_fn(lambda a: (_hex_radius(af, a),
                                        z_hex_top - max(0.0, _hex_radius(af, a) - r_face) * tan30)))
    ext_rings.append(ring_fn(lambda a: (r_face, z_hex_top)))

    if lock:
        z_top = z_hex_top + 0.28 * d
        ext_rings.append(ring_fn(lambda a: (0.45 * af, z_hex_top + 0.20 * d)))
        ext_rings.append(ring_fn(lambda a: (0.36 * af, z_top)))
    else:
        z_top = z_hex_top

    for ra, rb in zip(ext_rings, ext_rings[1:]):
        bridge(ra, rb)

    # Internal threaded bore from z_top back down to z = 0 so normals point outward.
    ridges = max(2, int(round((z_top - 0.8 * pitch) / pitch)))
    bore_rings = [
        ring_fn(lambda a: (r_maj + 0.25 * pitch, z_top)),
        ring_fn(lambda a: (r_min, z_top - 0.45 * pitch)),
    ]
    span = max(pitch, z_top - 0.9 * pitch)
    step = span / ridges
    for k in range(ridges):
        zk = z_top - 0.45 * pitch - k * step
        bore_rings.append(ring_fn(lambda a, z=zk - 0.45 * step: (r_maj, z)))
        bore_rings.append(ring_fn(lambda a, z=zk - 0.95 * step: (r_min, max(0.35 * pitch, z))))
    bore_rings.append(ring_fn(lambda a: (r_maj + 0.25 * pitch, 0.0)))

    bridge(ext_rings[-1], bore_rings[0])
    for ra, rb in zip(bore_rings, bore_rings[1:]):
        bridge(ra, rb)
    bridge(bore_rings[-1], ext_rings[0])

    obj = geom.mesh_object(name, verts, faces)
    if castle:
        slot_w = max(0.0022, 0.22 * d)
        slot_d = 0.32 * h
        cutters = []
        for k in range(3):
            b = geom.box(f"{name}_castle_{k}", (af * 1.4, slot_w, slot_d * 2), center=(0, 0, z_top))
            geom.transform(b, rotation_deg=(0, 0, 60.0 * k))
            cutters.append(b)
        geom.boolean_difference(obj, cutters)
    return obj


# ---------------------------------------------------------------- hydraulic brake hardware


def banjo_bolt(name, d=0.010, length=0.022):
    """Hollow cross-drilled hydraulic brake banjo bolt (M10 x 1.25): chamfered hex head,
    unthreaded fluid gallery neck with cross-drilled port, metric end threads, and axial bore."""
    pitch, af, _ = metric_spec(d)
    flange = _revolve(f"{name}_collar", [
        (0.0, 0.0), (0.50 * af, 0.0), (0.50 * af, 0.0018), (0.0, 0.0018)
    ], segments=28)
    head = _chamfered_hex_head(f"{name}_head", af, 0.0018, 0.68 * d, washer_face=False)
    gallery_len = min(0.45 * length, 0.010)
    # Overlap pieces slightly before union/boolean or drill only gallery + threads so boolean stays watertight.
    gallery = _revolve(f"{name}_gallery", [
        (0.0, -gallery_len - 0.0003), (0.43 * d, -gallery_len - 0.0003), (0.43 * d, -0.0008),
        (0.49 * d, 0.0003), (0.0, 0.0003)
    ], segments=24)
    threads = threaded_shank(f"{name}_threads", d, length - gallery_len, pitch=pitch,
                             thread_length=length - gallery_len, z_top=-gallery_len, segments=20)
    axial_bore_a = geom.cylinder(f"{name}_axial_bore_a", 0.21 * d, length, segments=16, axis="Z",
                                 center=(0, 0, -0.5 * length))
    cross_port = geom.cylinder(f"{name}_cross_port", 0.16 * d, 1.4 * d, segments=16, axis="X",
                               center=(0, 0, -0.55 * gallery_len))
    geom.boolean_difference(gallery, [axial_bore_a, cross_port])
    axial_bore_b = geom.cylinder(f"{name}_axial_bore_b", 0.21 * d, length - 0.0025, segments=16, axis="Z",
                                 center=(0, 0, -0.5 * (length - 0.001)))
    geom.boolean_difference(threads, [axial_bore_b])
    return geom.join([head, flange, gallery, threads], name)


def bleed_nipple(name, d=0.007, length=0.024):
    """Nissin caliper bleed valve: z = 0 sits at the caliper boss mouth; threaded tapered seat
    runs into -Z, 8 mm wrench hex collar and barbed hollow hose nipple extend into +Z."""
    pitch, _, _ = metric_spec(d)
    in_len = 0.46 * length
    out_len = length - in_len
    seat_h = 0.0038
    threads = threaded_shank(f"{name}_threads", d, in_len - seat_h, pitch=pitch,
                             thread_length=in_len - seat_h, z_top=0.0, segments=18)
    z_neck = -(in_len - seat_h)
    seat = _revolve(f"{name}_seat", [
        (0.0, -in_len), (0.14 * d, -in_len),
        (0.40 * d, z_neck - 0.0015), (0.40 * d, z_neck + 0.0004), (0.0, z_neck + 0.0004)
    ], segments=20)
    cross = geom.cylinder(f"{name}_port", 0.00075, d * 1.3, segments=12, axis="X",
                          center=(0, 0, z_neck - 0.0008))
    geom.boolean_difference(seat, [cross])
    hex_collar = _chamfered_hex_head(f"{name}_hex", 0.008, 0.0, 0.0048,
                                     washer_face=False, dished=False, bot_chamfer=True)
    nipple = _revolve(f"{name}_barb", [
        (0.0013, 0.0048), (0.0025, 0.0048), (0.0025, 0.0072),
        (0.0036, 0.0096), (0.0028, out_len), (0.0013, out_len),
    ], segments=20)
    return geom.join([threads, seat, hex_collar, nipple], name)


# ---------------------------------------------------------------- washers, seals, pins & circlips


def washer(name, inner_d, outer_d, thickness, chamfer=True):
    """Plain or crush washer with chamfered edges so stacked washers separate visually at 100x."""
    ri, ro = inner_d / 2, outer_d / 2
    c = min(0.18 * thickness, 0.18 * (ro - ri)) if chamfer else 0.0
    if c <= 1e-6:
        return _revolve(name, [(ri, 0.0), (ro, 0.0), (ro, thickness), (ri, thickness)], 32)
    return _revolve(name, [
        (ri + 0.5 * c, 0.0),
        (ro - c, 0.0),
        (ro, c),
        (ro, thickness - c),
        (ro - c, thickness),
        (ri + 0.5 * c, thickness),
        (ri, thickness - 0.5 * c),
        (ri, 0.5 * c),
    ], 32)


def o_ring(name, inner_d, section_d, segments=44):
    """Elastomer O-ring lying in the XY plane, seated on z = 0 (centreline at z = section_d / 2)."""
    r = inner_d / 2 + section_d / 2
    pts = [(r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments), section_d / 2)
           for k in range(segments)]
    return geom.tube(name, pts, section_d / 2, segments=12, cyclic=True, caps=False, smooth=False)


def oil_seal(name, shaft_d, outer_d, width):
    """Radial-lip elastomer shaft oil seal (e.g. Kawasaki 92049): chamfered outer case, recessed
    spring channel, primary sealing lip and outer dust lip."""
    ri = 0.5 * shaft_d
    ro = 0.5 * outer_d
    mid = ri + 0.42 * (ro - ri)
    wall = max(0.0010, 0.22 * (ro - ri))
    c = min(0.0007, 0.14 * width)
    return _revolve(name, [
        (ri + 0.0004, 0.08 * width),          # inner primary sealing lip
        (mid, 0.20 * width),
        (ro - wall, 0.20 * width),            # open garter-spring cavity on the oil side
        (ro - wall, 0.78 * width),
        (mid - 0.0005, 0.78 * width),
        (ri, 0.94 * width),                   # outer dust-wiper lip tip
        (ri + 0.0012, width),
        (ro - c, width),                      # top outer case face
        (ro, width - c),
        (ro, c),
        (ro - c, 0.0),
        (ri + 0.0014, 0.0),
    ], segments=40)


def dowel_pin(name, d, length, hollow=True):
    """Precision alignment dowel pin or split/tubular crankcase dowel sleeve (Kawasaki 92043 / 610)."""
    r = 0.5 * d
    c = min(0.0008, 0.12 * d)
    if not hollow:
        return _revolve(name, [
            (0.0, 0.0), (r - c, 0.0), (r, c),
            (r, length - c), (r - c, length), (0.0, length),
        ], segments=24)
    ri = 0.72 * r
    return _revolve(name, [
        (ri + 0.4 * c, 0.0), (r - c, 0.0), (r, c),
        (r, length - c), (r - c, length), (ri + 0.4 * c, length),
        (ri, length - 0.4 * c), (ri, 0.4 * c),
    ], segments=24)


def circlip(name, diameter, wire_d, gap_deg=26, internal=False):
    """Stamped DIN 471/472 retaining ring (circlip) with crescent taper, lug ears and pliers pinholes."""
    r_base = diameter / 2
    thick = max(0.0009, 0.75 * wire_d)
    radial_w = max(0.0018, 1.45 * wire_d)
    sgn = -1.0 if internal else 1.0          # lugs protrude inward on bore circlips, outward on shaft circlips
    n = 44
    a0 = math.radians(gap_deg / 2.0 + 7.0)
    a1 = 2.0 * math.pi - a0

    outer_pts = []
    inner_pts = []
    # Build two lug ears near the gap ends, each wide enough for a 1.3 mm pliers pinhole.
    lug_ang = math.radians(7.0)
    hole_centers = []
    for side in (0, 1):
        ae_start = math.radians(gap_deg / 2.0) if side == 0 else a1
        ae_end = a0 if side == 0 else (2.0 * math.pi - math.radians(gap_deg / 2.0))
        am = 0.5 * (ae_start + ae_end)
        r_lug = r_base + sgn * (1.85 * radial_w)
        hole_centers.append((0.5 * (r_base + r_lug) * math.cos(am),
                             0.5 * (r_base + r_lug) * math.sin(am)))

    # Trace 2D outline around the open crescent + both lug tabs.
    pts_a = []
    pts_b = []
    # Start lug (near +gap/2)
    for frac, r_off in ((0.0, 0.2 * radial_w), (0.15, 1.9 * radial_w),
                        (0.85, 1.9 * radial_w), (1.0, 1.0 * radial_w)):
        ang = math.radians(gap_deg / 2.0) + frac * lug_ang
        pts_a.append((ang, r_base + sgn * r_off))
        pts_b.append((ang, r_base - sgn * 0.15 * radial_w))
    # Crescent body (thickest opposite the gap at pi)
    for k in range(1, n):
        f = k / n
        ang = a0 + (a1 - a0) * f
        crescent = 0.72 + 0.52 * math.sin(math.pi * f)
        pts_a.append((ang, r_base + sgn * radial_w * crescent))
        pts_b.append((ang, r_base - sgn * 0.15 * radial_w))
    # End lug (near 2*pi - gap/2)
    for frac, r_off in ((0.0, 1.0 * radial_w), (0.15, 1.9 * radial_w),
                        (0.85, 1.9 * radial_w), (1.0, 0.2 * radial_w)):
        ang = a1 + frac * lug_ang
        pts_a.append((ang, r_base + sgn * r_off))
        pts_b.append((ang, r_base - sgn * 0.15 * radial_w))

    if sgn > 0:
        outer_pts = [(r * math.cos(a), r * math.sin(a)) for a, r in pts_a]
        inner_pts = [(r * math.cos(a), r * math.sin(a)) for a, r in reversed(pts_b)]
    else:
        outer_pts = [(r * math.cos(a), r * math.sin(a)) for a, r in pts_b]
        inner_pts = [(r * math.cos(a), r * math.sin(a)) for a, r in reversed(pts_a)]

    outline = outer_pts + inner_pts
    ring = geom.slab(name, outline, 0.5 * thick, thick)
    hole_r = max(0.00055, 0.34 * radial_w)
    cutters = [geom.cylinder(f"{name}_eye_{i}", hole_r, thick * 3.0, segments=14, axis="Z",
                             center=(hx, hy, 0.5 * thick))
               for i, (hx, hy) in enumerate(hole_centers)]
    return geom.boolean_difference(ring, cutters)


def cotter_pin(name, wire_d=0.003, length=0.028):
    """Split cotter pin: looped eye around z = 0, twin legs extending down -Z with staggered tips."""
    r = 0.42 * wire_d
    eye_r = 1.15 * wire_d
    gap = 0.48 * wire_d
    leg1 = geom.cylinder_between(f"{name}_leg1", (-gap, 0.0, -length), (-gap, 0.0, 0.2 * wire_d), r, segments=12)
    leg2 = geom.cylinder_between(f"{name}_leg2", (gap, 0.0, -0.88 * length), (gap, 0.0, 0.2 * wire_d), r, segments=12)
    ring_prof = [(eye_r + r * math.cos(2 * math.pi * i / 10), r * math.sin(2 * math.pi * i / 10))
                 for i in range(10)]
    loop = geom.revolve(f"{name}_eye", ring_prof, segments=18, axis="Y",
                        angle=math.radians(240.0), start=math.radians(-30.0), closed_profile=True)
    geom.transform(loop, location=(0.0, 0.0, eye_r))
    return geom.join([leg1, leg2, loop], name)


def bush(name, inner_d, outer_d, length):
    """Plain sleeve bush or machined spacer collar with chamfered ends."""
    return washer(name, inner_d, outer_d, length, chamfer=True)


# ---------------------------------------------------------------- rolling bearings & springs


def _uv_sphere(name, radius, center, segs=12, rings=8):
    mesh_obj = geom.box(name, (0.001, 0.001, 0.001))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)
    bm.to_mesh(mesh_obj.data)
    bm.free()
    mesh_obj.data.update()
    return mesh_obj


def ball_bearing(name, inner_d, outer_d, width, balls=9, sealed=False):
    """Deep-groove radial ball bearing (e.g. 6004, 6204, 6205): distinct inner race, outer race,
    raceway grooves, corner radii, and spherical rolling balls (or recessed seal shield)."""
    ri = 0.5 * inner_d
    ro = 0.5 * outer_d
    pitch_r = 0.5 * (ri + ro)
    span = ro - ri
    ball_r = min(0.30 * span, 0.36 * width)
    ir_out = pitch_r - 0.58 * ball_r
    or_in = pitch_r + 0.58 * ball_r
    c = min(0.0008, 0.10 * width)

    inner_race = _revolve(f"{name}_inner_race", [
        (ri + c, 0.0), (ir_out, 0.0), (ir_out, 0.24 * width),
        (pitch_r - 0.96 * ball_r, 0.50 * width),
        (ir_out, 0.76 * width), (ir_out, width), (ri + c, width),
        (ri, width - c), (ri, c),
    ], segments=40)

    outer_race = _revolve(f"{name}_outer_race", [
        (or_in, 0.0), (ro - c, 0.0), (ro, c),
        (ro, width - c), (ro - c, width), (or_in, width),
        (or_in, 0.76 * width), (pitch_r + 0.96 * ball_r, 0.50 * width),
        (or_in, 0.24 * width),
    ], segments=40)

    pieces = [inner_race, outer_race]
    if sealed:
        shield = _revolve(f"{name}_shield", [
            (ir_out + 0.0003, 0.12 * width), (or_in - 0.0002, 0.12 * width),
            (or_in - 0.0002, 0.88 * width), (ir_out + 0.0003, 0.88 * width),
        ], segments=36)
        pieces.append(shield)
    else:
        for k in range(balls):
            ang = 2.0 * math.pi * k / balls
            bx, by = pitch_r * math.cos(ang), pitch_r * math.sin(ang)
            pieces.append(_uv_sphere(f"{name}_ball_{k}", ball_r * 0.95, (bx, by, 0.5 * width)))
        # Stamped ribbon cage ring linking the balls at mid-plane.
        cage = washer(f"{name}_cage", 2 * (pitch_r - 0.35 * ball_r),
                      2 * (pitch_r + 0.35 * ball_r), 0.22 * width, chamfer=False)
        geom.transform(cage, location=(0, 0, 0.39 * width))
        pieces.append(cage)

    return geom.join(pieces, name)


def needle_bearing(name, inner_d, outer_d, width, rollers=14):
    """Drawn-cup needle roller bearing (Kawasaki 92046 clutch-release & swingarm bearings):
    thin outer cup with inward-rolled lips and a full complement of cylindrical needle rollers."""
    ri = 0.5 * inner_d
    ro = 0.5 * outer_d
    cup_t = max(0.0007, 0.24 * (ro - ri))
    lip = max(0.0008, 0.42 * (ro - ri))
    c = min(0.0006, 0.10 * width)
    cup = _revolve(f"{name}_cup", [
        (ro - lip, 0.0), (ro - c, 0.0), (ro, c),
        (ro, width - c), (ro - c, width), (ro - lip, width),
        (ro - lip, width - cup_t), (ro - cup_t, width - cup_t),
        (ro - cup_t, cup_t), (ro - lip, cup_t),
    ], segments=36)

    roller_r = max(0.0006, 0.5 * ((ro - cup_t) - ri) * 0.92)
    pitch_r = ri + roller_r
    roller_len = max(0.002, width - 2.3 * cup_t)
    pieces = [cup]
    for k in range(rollers):
        ang = 2.0 * math.pi * k / rollers
        cx, cy = pitch_r * math.cos(ang), pitch_r * math.sin(ang)
        rol = geom.cylinder(f"{name}_needle_{k}", roller_r, roller_len, segments=10, axis="Z",
                            center=(cx, cy, 0.5 * width))
        pieces.append(rol)
    return geom.join(pieces, name)


def coil_spring(name, mean_d, wire_d, free_length, coils, closed_ends=True):
    """Compression spring along +Z from z = 0; ends ground flat (closed coils at each end)."""
    r = mean_d / 2
    steps = max(32, int(coils * 24))
    pts = []
    for i in range(steps + 1):
        f = i / steps
        a = 2 * math.pi * coils * f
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
    return geom.tube(name, pts, wire_d / 2, segments=12, smooth=False)


# ---------------------------------------------------------------- 100x cast markings & TIG welds

# Clean single-line industrial die-casting stroke font in normalized [0..1] x [0..1] glyph box.
_GLYPH_STROKES = {
    "0": [((0.15, 0.08), (0.85, 0.08)), ((0.85, 0.08), (0.85, 0.92)),
          ((0.85, 0.92), (0.15, 0.92)), ((0.15, 0.92), (0.15, 0.08))],
    "1": [((0.28, 0.76), (0.55, 0.94)), ((0.55, 0.94), (0.55, 0.06)), ((0.25, 0.06), (0.82, 0.06))],
    "2": [((0.15, 0.78), (0.35, 0.94)), ((0.35, 0.94), (0.78, 0.94)), ((0.78, 0.94), (0.86, 0.72)),
          ((0.86, 0.72), (0.14, 0.08)), ((0.14, 0.08), (0.88, 0.08))],
    "3": [((0.16, 0.92), (0.84, 0.92)), ((0.84, 0.92), (0.52, 0.54)), ((0.52, 0.54), (0.86, 0.38)),
          ((0.86, 0.38), (0.78, 0.08)), ((0.78, 0.08), (0.16, 0.08))],
    "4": [((0.72, 0.06), (0.72, 0.94)), ((0.72, 0.94), (0.12, 0.32)), ((0.12, 0.32), (0.90, 0.32))],
    "5": [((0.84, 0.92), (0.18, 0.92)), ((0.18, 0.92), (0.16, 0.54)), ((0.16, 0.54), (0.82, 0.50)),
          ((0.82, 0.50), (0.82, 0.10)), ((0.82, 0.10), (0.16, 0.08))],
    "6": [((0.78, 0.92), (0.22, 0.92)), ((0.22, 0.92), (0.14, 0.10)), ((0.14, 0.10), (0.84, 0.10)),
          ((0.84, 0.10), (0.84, 0.50)), ((0.84, 0.50), (0.16, 0.50))],
    "7": [((0.14, 0.92), (0.86, 0.92)), ((0.86, 0.92), (0.38, 0.06))],
    "8": [((0.18, 0.52), (0.18, 0.92)), ((0.18, 0.92), (0.82, 0.92)), ((0.82, 0.92), (0.82, 0.52)),
          ((0.18, 0.52), (0.82, 0.52)), ((0.14, 0.52), (0.14, 0.08)), ((0.14, 0.08), (0.86, 0.08)),
          ((0.86, 0.08), (0.86, 0.52))],
    "9": [((0.84, 0.50), (0.16, 0.50)), ((0.16, 0.50), (0.16, 0.92)), ((0.16, 0.92), (0.84, 0.92)),
          ((0.84, 0.92), (0.84, 0.08)), ((0.84, 0.08), (0.22, 0.08))],
    "A": [((0.12, 0.06), (0.50, 0.94)), ((0.50, 0.94), (0.88, 0.06)), ((0.26, 0.38), (0.74, 0.38))],
    "C": [((0.84, 0.84), (0.22, 0.92)), ((0.22, 0.92), (0.14, 0.50)), ((0.14, 0.50), (0.22, 0.08)),
          ((0.22, 0.08), (0.84, 0.16))],
    "D": [((0.16, 0.08), (0.16, 0.92)), ((0.16, 0.92), (0.68, 0.92)), ((0.68, 0.92), (0.86, 0.68)),
          ((0.86, 0.68), (0.86, 0.32)), ((0.86, 0.32), (0.68, 0.08)), ((0.68, 0.08), (0.16, 0.08))],
    "E": [((0.84, 0.92), (0.16, 0.92)), ((0.16, 0.92), (0.16, 0.08)), ((0.16, 0.08), (0.84, 0.08)),
          ((0.16, 0.52), (0.72, 0.52))],
    "I": [((0.50, 0.08), (0.50, 0.92)), ((0.26, 0.92), (0.74, 0.92)), ((0.26, 0.08), (0.74, 0.08))],
    "L": [((0.18, 0.92), (0.18, 0.08)), ((0.18, 0.08), (0.84, 0.08))],
    "M": [((0.12, 0.06), (0.12, 0.94)), ((0.12, 0.94), (0.50, 0.38)), ((0.50, 0.38), (0.88, 0.94)),
          ((0.88, 0.94), (0.88, 0.06))],
    "N": [((0.14, 0.06), (0.14, 0.94)), ((0.14, 0.94), (0.86, 0.06)), ((0.86, 0.06), (0.86, 0.94))],
    "O": [((0.16, 0.10), (0.84, 0.10)), ((0.84, 0.10), (0.84, 0.90)), ((0.84, 0.90), (0.16, 0.90)),
          ((0.16, 0.90), (0.16, 0.10))],
    "R": [((0.16, 0.06), (0.16, 0.92)), ((0.16, 0.92), (0.80, 0.92)), ((0.80, 0.92), (0.80, 0.54)),
          ((0.80, 0.54), (0.16, 0.54)), ((0.52, 0.54), (0.86, 0.06))],
    "S": [((0.82, 0.88), (0.20, 0.92)), ((0.20, 0.92), (0.16, 0.54)), ((0.16, 0.54), (0.84, 0.46)),
          ((0.84, 0.46), (0.80, 0.08)), ((0.80, 0.08), (0.16, 0.12))],
    "T": [((0.10, 0.92), (0.90, 0.92)), ((0.50, 0.92), (0.50, 0.06))],
    "U": [((0.16, 0.94), (0.16, 0.10)), ((0.16, 0.10), (0.84, 0.10)), ((0.84, 0.10), (0.84, 0.94))],
    "Y": [((0.14, 0.94), (0.50, 0.48)), ((0.86, 0.94), (0.50, 0.48)), ((0.50, 0.48), (0.50, 0.06))],
    "Z": [((0.14, 0.92), (0.86, 0.92)), ((0.86, 0.92), (0.14, 0.08)), ((0.14, 0.08), (0.86, 0.08))],
    ".": [((0.42, 0.06), (0.58, 0.06)), ((0.50, 0.02), (0.50, 0.16))],
    "-": [((0.20, 0.50), (0.80, 0.50))],
    "/": [((0.18, 0.06), (0.82, 0.94))],
    "³": [((0.18, 0.96), (0.72, 0.96)), ((0.72, 0.96), (0.46, 0.72)), ((0.46, 0.72), (0.74, 0.62)),
          ((0.74, 0.62), (0.68, 0.44)), ((0.68, 0.44), (0.18, 0.44))],
}


def embossed_label(name, text, char_h=0.0042, stroke_w=0.00072, relief=0.0006):
    """Build 3D raised die-cast relief lettering in XY centred on (0, 0, 0) with +Z outward.

    Each stroke is a closed trapezoidal-section prism with 18-deg casting draft walls
    embedded 0.15 mm below z = 0 so joining onto a flat casting boss needs zero booleans.
    """
    char_w = char_h * 0.66
    advance = char_w + stroke_w * 1.35
    total_w = max(char_w, len(text) * advance - stroke_w * 1.35)
    x_start = -0.5 * total_w
    y_start = -0.5 * char_h

    verts = []
    faces = []
    hw_bot = 0.5 * stroke_w * 1.18
    hw_top = 0.5 * stroke_w * 0.76
    z0, z1 = -0.00018, relief

    for idx, ch in enumerate(text):
        strokes = _GLYPH_STROKES.get(ch) or _GLYPH_STROKES.get(ch.upper())
        if not strokes:
            continue
        gx = x_start + idx * advance
        for (u0, v0), (u1, v1) in strokes:
            ax, ay = gx + u0 * char_w, y_start + v0 * char_h
            bx, by = gx + u1 * char_w, y_start + v1 * char_h
            dx, dy = bx - ax, by - ay
            seg_len = math.hypot(dx, dy)
            if seg_len < 1e-7:
                continue
            tx, ty = dx / seg_len, dy / seg_len
            nx, ny = -ty, tx
            eb, et = hw_bot * 0.75, hw_top * 0.55

            base = len(verts)
            verts.extend([
                (ax - tx * eb + nx * hw_bot, ay - ty * eb + ny * hw_bot, z0),
                (ax - tx * eb - nx * hw_bot, ay - ty * eb - ny * hw_bot, z0),
                (bx + tx * eb - nx * hw_bot, by + ty * eb - ny * hw_bot, z0),
                (bx + tx * eb + nx * hw_bot, by + ty * eb + ny * hw_bot, z0),
                (ax - tx * et + nx * hw_top, ay - ty * et + ny * hw_top, z1),
                (ax - tx * et - nx * hw_top, ay - ty * et - ny * hw_top, z1),
                (bx + tx * et - nx * hw_top, by + ty * et - ny * hw_top, z1),
                (bx + tx * et + nx * hw_top, by + ty * et + ny * hw_top, z1),
            ])
            faces.extend([
                (base + 0, base + 3, base + 2, base + 1),
                (base + 4, base + 5, base + 6, base + 7),
                (base + 0, base + 1, base + 5, base + 4),
                (base + 1, base + 2, base + 6, base + 5),
                (base + 2, base + 3, base + 7, base + 6),
                (base + 3, base + 0, base + 4, base + 7),
            ])
    return geom.mesh_object(name, verts, faces)


def place_planar(obj, point, normal, right_dir):
    """Orient an XY-plane object so +Z aligns with ``normal`` and +X reads along ``right_dir``."""
    z_ax = Vector(normal).normalized()
    x_ax = (Vector(right_dir) - z_ax * Vector(right_dir).dot(z_ax)).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    rot = Matrix((
        (x_ax.x, y_ax.x, z_ax.x, 0.0),
        (x_ax.y, y_ax.y, z_ax.y, 0.0),
        (x_ax.z, y_ax.z, z_ax.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    obj.data.transform(Matrix.Translation(Vector(point)) @ rot)
    obj.data.update()
    return obj


def tig_weld_collar(name, tube_r, bead_r=0.0023, ripples=20):
    """Closed manifold stacked-dime TIG/MIG weld bead fillet ring around +Z at z = 0."""
    n_ring = ripples * 3
    n_sec = 8
    verts = []
    faces = []
    for i in range(n_ring):
        theta = 2.0 * math.pi * i / n_ring
        ct, st = math.cos(theta), math.sin(theta)
        pulse = 1.0 + 0.24 * math.cos(ripples * theta)
        z_wave = 0.16 * bead_r * math.sin(ripples * theta)
        r_minor = bead_r * pulse
        r_major = tube_r + 0.32 * bead_r
        for j in range(n_sec):
            phi = 2.0 * math.pi * j / n_sec
            rr = r_major + r_minor * math.cos(phi)
            zz = z_wave + 0.86 * r_minor * math.sin(phi)
            verts.append((rr * ct, rr * st, zz))
    for i in range(n_ring):
        i_next = (i + 1) % n_ring
        b0, b1 = i * n_sec, i_next * n_sec
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            faces.append((b0 + j, b1 + j, b1 + jn, b0 + jn))
    return geom.mesh_object(name, verts, faces)
