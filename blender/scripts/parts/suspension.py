"""SYS-B suspension and steering.

From the official spec sheet (references/dimensions.json):
  41 mm inverted fork, rebound damping adjustable (right leg) and spring preload
  adjustable (left leg), 150 mm front travel; offset laydown single shock with a
  remote spring preload adjuster, 145 mm rear travel; 25 degree rake, 108 mm
  trail, 35 degree steering lock each way.
From Kawasaki's parts diagrams (F2340 front fork, F2151 rear shock; local
reference only): the outer tube with clamp bands and a seal housing; the inner
tube cast into the axle bracket with axial caliper lugs; lower yoke with the
steering stem; top yoke with two handlebar pedestals; shock with upper eye,
damper body, spring, lower eye and a hose to the remote preload knob.
From the studio side photo: the fork seals at about Z 0.539 m and the top of the
axle bracket at about Z 0.374 m; the shock eyes (see kv650/refs.py).

Each fork leg is two parts so the inner tube can slide for suspension
animation, the shock spring is separate so it can compress, and the yokes pivot
on the steering axis.
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, hardware, materials, parts, refs

SYSTEM = "SYS-B"
RAKE = math.radians(refs.RAKE_DEG)
AXIS = Vector(refs.STEERING_DIR)                       # steering and fork direction, upwards
FORWARD = Vector((0.0, -math.cos(RAKE), math.sin(RAKE)))  # perpendicular to the axis, forwards
FORK_X = 0.1025                                         # fork tube centres (estimate)
OFFSET = refs.fork_offset()                             # about 29 mm
AXLE = Vector(refs.FRONT_AXLE)

INNER_R = 0.0205                                        # 41 mm inner tube (spec)
OUTER_R = 0.0265
SEAL_U = (0.539 - AXLE.z) / AXIS.z                      # distance along the fork, from the photo
BRACKET_TOP_U = (0.374 - AXLE.z) / AXIS.z
LOWER_YOKE_Z, TOP_YOKE_Z, FORK_TOP_Z = 0.778, 0.975, 1.000   # estimates (hidden by bodywork)


def build():
    for s in (-1, 1):
        _fork_outer(s)
        _fork_inner(s)
    _lower_yoke()
    _top_yoke()
    _rear_shock()


def _fork_point(s, u):
    """Point on a fork leg's axis, u metres up from the axle."""
    return AXLE + Vector((s * FORK_X, 0, 0)) + AXIS * u


def _along_fork(obj, s, u):
    """Place an object built along +Z at the origin onto a fork leg at distance u."""
    rot = Matrix.Rotation(-RAKE, 4, "X")
    obj.data.transform(Matrix.Translation(_fork_point(s, u)) @ rot)
    obj.data.update()
    return obj


def _tube_z(name, profile, segments=40):
    return geom.revolve(name, profile, segments=segments, axis="Z", closed_profile=True)


# ---------------------------------------------------------------- fork
#
# Each leg is two assemblies (diagram F2340, and the separate-function layout from the
# spec research: spring and preload in the left leg, damping and rebound in the right):
#   outer (steered, sprung): outer tube, cap with adjuster, cap O-ring, the rod hanging
#     from the cap, and the seal stack in the tube's mouth (guide bush, back-up washer,
#     oil seal, stopper ring, dust seal);
#   inner (unsprung, slides 150 mm): inner tube with the axle bracket, slide bush,
#     axle clamp bolts, bottom bolt and gasket, and the internals: spring and collar
#     (left) or the damper cartridge (right).
# The rod (outer) slides into the cartridge or spring collar (inner) as the fork
# compresses, as in the real fork. Components explode along the fork axis in
# disassembly order, like the parts diagram.

TOP_U = (FORK_TOP_Z - AXLE.z) / AXIS.z
INNER_TOP_U = SEAL_U + 0.150                            # the inner tube runs this far into the outer


def _leg_codes(s):
    return ("right", 1, 3) if s < 0 else ("left", 2, 4)


def _fork_outer(s):
    side, idx, _ = _leg_codes(s)
    spring_leg = s > 0
    asm = parts.register_assembly(
        SYSTEM, idx, f"fork_outer_{side}", f"Fork outer tube assembly, {side}",
        pivot=tuple(_fork_point(s, SEAL_U)), explode_dir=(s, 0, 0.6), explode_dist=0.30,
        spec=("41 mm inverted Showa SFF fork: spring leg, preload adjuster in the cap" if spring_leg
              else "41 mm inverted Showa SFF fork: damping leg, rebound adjuster in the cap"),
        assumed="Outer tube diameter, leg spacing and the top height")
    up = AXIS
    n = 0

    def comp(slug, title, obj, mat, dist, direction=None, **meta):
        nonlocal n
        n += 1
        parts.register_component(asm, n, slug, title, obj, mat,
                                 explode_dir=tuple(direction or up), explode_dist=dist, **meta)

    length = TOP_U - SEAL_U
    tube = _tube_z(f"outer_tube_{side}", [
        (INNER_R + 0.0012, 0.0), (OUTER_R + 0.0025, 0.0), (OUTER_R + 0.0025, 0.040),
        (OUTER_R + 0.0008, 0.046), (OUTER_R, 0.060), (OUTER_R, length - 0.004),
        (OUTER_R - 0.0025, length), (INNER_R + 0.0012, length)], segments=48)
    geom.smooth(_along_fork(tube, s, SEAL_U), 35)
    comp("outer_tube", f"Outer tube, {side}", tube, materials.get("fork_anodised"), 0.0)

    # Cap: a thin flange sitting on the tube with a 6-flat top for the 24 mm spanner,
    # and the adjuster in its centre: a hex for preload, a slotted round knob for rebound.
    cap = _tube_z(f"cap_{side}", [
        (0.0, -0.012), (OUTER_R - 0.0035, -0.012), (OUTER_R - 0.0035, 0.0),
        (OUTER_R - 0.0015, 0.0), (OUTER_R - 0.0015, 0.004), (0.0, 0.004)], segments=40)
    hexpart = geom.cylinder(f"cap_hex_{side}", 0.0139, 0.010, segments=6, axis="Z", center=(0, 0, 0.009))
    geom.bevel(hexpart, 0.0008, segments=1)
    geom.apply_modifiers(hexpart)
    cap = geom.join([cap, hexpart], f"cap_{side}")
    if spring_leg:
        adj = geom.cylinder(f"adjuster_{side}", 0.0081, 0.008, segments=6, axis="Z", center=(0, 0, 0.018))
        geom.bevel(adj, 0.0006, segments=1)
        geom.apply_modifiers(adj)
    else:
        adj = _tube_z(f"adjuster_{side}", [(0.0, 0.0), (0.0065, 0.0), (0.0065, 0.006), (0.0, 0.006)], segments=24)
        slot = geom.box(f"adjuster_slot_{side}", (0.0012, 0.016, 0.004), center=(0, 0, 0.006))
        geom.boolean_difference(adj, [slot])
        geom.transform(adj, location=(0, 0, 0.014))
    for o in (cap, adj):
        _along_fork(o, s, TOP_U)
    geom.smooth(cap, 30)
    geom.smooth(adj, 30)
    comp("cap", f"Fork cap, {side}", cap, materials.get("fork_cap_grey"), 0.62,
         note="Doubles as the spring stop" if spring_leg else "Carries the damper rod")
    comp("adjuster", "Spring preload adjuster" if spring_leg else "Rebound damping adjuster",
         adj, materials.get("polished_aluminium"), 0.70,
         spec="Hex, stepless" if spring_leg else "Slotted, stepless")
    oring = hardware.o_ring(f"cap_o_ring_{side}", 2 * (OUTER_R - 0.0045), 0.0018)
    _along_fork(oring, s, TOP_U - 0.010)
    comp("cap_o_ring", "Cap O-ring", oring, materials.get("rubber"), 0.55)

    # The rod hanging from the cap: a push rod onto the spring collar (left) or the
    # damper rod into the cartridge (right).
    rod_r = 0.0050 if spring_leg else 0.0060
    rod_bottom = INNER_TOP_U - 0.060 if spring_leg else SEAL_U + 0.040
    rod = _tube_z(f"rod_{side}", [(0.0, 0.0), (rod_r, 0.0), (rod_r, TOP_U - 0.012 - rod_bottom),
                                  (0.0, TOP_U - 0.012 - rod_bottom)], segments=20)
    geom.smooth(_along_fork(rod, s, rod_bottom), 35)
    comp("push_rod" if spring_leg else "damper_rod", "Spring push rod" if spring_leg else "Damper rod",
         rod, materials.get("chrome"), (TOP_U - rod_bottom) + 0.06)

    # Seal stack in the outer tube's mouth, outermost last; each slides off down the
    # inner tube when the leg comes apart.
    ir = INNER_R + 0.0003
    stack = [
        ("guide_bush", "Outer guide bush", hardware.bush("gb", 2 * ir, 2 * (INNER_R + 0.0016), 0.015),
         SEAL_U + 0.024, materials.get("slide_bush"), -0.07),
        ("backup_washer", "Seal back-up washer", hardware.washer("bw", 2 * ir, 2 * (OUTER_R + 0.0010), 0.0015),
         SEAL_U + 0.021, materials.get("zinc_steel"), -0.10),
        ("oil_seal", "Oil seal (41 mm radial lip)", hardware.oil_seal("os", 2 * ir, 2 * (OUTER_R + 0.0010), 0.010),
         SEAL_U + 0.010, materials.get("rubber"), -0.13),
        ("stopper_ring", "Oil seal stopper ring", hardware.circlip("sr", 2 * (OUTER_R + 0.0005), 0.0016, internal=True),
         SEAL_U + 0.006, materials.get("zinc_steel"), -0.16),
    ]
    for slug, title, obj, u, mat, dist in stack:
        geom.smooth(_along_fork(obj, s, u), 32)
        comp(slug, title, obj, mat, -dist if dist < 0 else dist, direction=tuple(-up))
    dust = _tube_z(f"dust_seal_{side}", [
        (ir, -0.012), (INNER_R + 0.0040, -0.012), (OUTER_R + 0.0015, -0.002),
        (OUTER_R + 0.0015, 0.008), (OUTER_R - 0.002, 0.008), (ir, 0.0)], segments=40)
    geom.smooth(_along_fork(dust, s, SEAL_U), 40)
    comp("dust_seal", "Dust seal", dust, materials.get("rubber"), 0.19, direction=tuple(-up))
    return asm


def _fork_inner(s):
    side, _, idx = _leg_codes(s)
    spring_leg = s > 0
    asm = parts.register_assembly(
        SYSTEM, idx, f"fork_inner_{side}", f"Fork inner tube assembly, {side}",
        pivot=tuple(_fork_point(s, 0.0)), explode_dir=(s, 0, -0.2), explode_dist=0.30,
        travel_mm=round(refs.FRONT_TRAVEL * 1000),
        spec="41 mm inner tube with cast axle bracket" + (", spring and collar" if spring_leg else ", damper cartridge"),
        assumed="Bracket shape and caliper lug position")
    up = AXIS
    n = 0

    def comp(slug, title, obj, mat, dist, direction=None, **meta):
        nonlocal n
        n += 1
        parts.register_component(asm, n, slug, title, obj, mat,
                                 explode_dir=tuple(direction or up), explode_dist=dist, **meta)

    cast = materials.get("caliper_black")
    # Inner tube and axle bracket are one part (fiche 44013): the chrome tube is
    # pressed into a cast bracket with the axle boss and the caliper lug.
    tube = _tube_z(f"inner_tube_{side}", [
        (INNER_R - 0.0015, 0.0), (INNER_R, 0.0), (INNER_R, INNER_TOP_U - BRACKET_TOP_U - 0.001),
        (INNER_R - 0.0008, INNER_TOP_U - BRACKET_TOP_U), (INNER_R - 0.0015, INNER_TOP_U - BRACKET_TOP_U)],
        segments=48)
    geom.material(_along_fork(tube, s, BRACKET_TOP_U), materials.get("chrome"))
    sleeve = _tube_z(f"bracket_{side}", [
        (0.0, -0.030), (0.0275, -0.030), (0.0300, -0.018), (0.0295, 0.0), (0.0270, BRACKET_TOP_U - 0.012),
        (INNER_R + 0.0035, BRACKET_TOP_U), (INNER_R + 0.0005, BRACKET_TOP_U + 0.003),
        (0.0, BRACKET_TOP_U + 0.003)], segments=40)
    _along_fork(sleeve, s, 0.0)
    boss = _tube_z(f"axle_boss_{side}", [(0.0, -0.026), (0.0245, -0.026), (0.0255, -0.022), (0.0255, 0.022),
                                         (0.0245, 0.026), (0.0, 0.026)], segments=32)
    boss.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
    geom.transform(boss, location=tuple(_fork_point(s, 0.0)))
    caliper_dir = Vector((0.0, math.cos(math.radians(16.0)), math.sin(math.radians(16.0))))
    lug_a = _fork_point(s, 0.035) + Vector((-s * 0.012, 0, 0))
    lug_b = AXLE + Vector((s * FORK_X - s * 0.012, 0, 0)) + caliper_dir * 0.090
    lug = geom.cylinder_between(f"caliper_lug_{side}", lug_a, lug_b, 0.0135, segments=24)
    for o in (sleeve, boss, lug):
        geom.material(o, cast)
    bracket = geom.join([tube, sleeve, boss, lug], f"inner_tube_bracket_{side}")
    geom.smooth(bracket, 35)
    comp("inner_tube_bracket", f"Inner tube and axle bracket, {side}", bracket, None, 0.0,
         spec="41 mm chrome tube in a cast axle bracket with axial caliper lugs")

    # Slide bush on the top of the inner tube.
    bushing = hardware.bush(f"slide_bush_{side}", 2 * (INNER_R - 0.0012), 2 * (INNER_R + 0.0004), 0.014)
    _along_fork(bushing, s, INNER_TOP_U - 0.022)
    comp("slide_bush", "Inner slide bush", bushing, materials.get("slide_bush"), 0.10)

    # Internals.
    if spring_leg:
        seat_u = BRACKET_TOP_U + 0.040
        top_u = INNER_TOP_U - 0.060
        spring = hardware.coil_spring(f"spring_{side}", 0.031, 0.0042, top_u - seat_u, 16)
        geom.smooth(_along_fork(spring, s, seat_u), 60)
        comp("spring", "Fork spring", spring, materials.get("spring_steel"),
             (INNER_TOP_U - seat_u) + 0.10, note="One spring, left leg only (separate-function fork)")
        collar = _tube_z(f"spring_collar_{side}", [(0.006, 0.0), (0.0175, 0.0), (0.0175, 0.012),
                                                   (0.012, 0.016), (0.006, 0.016)], segments=32)
        _along_fork(collar, s, top_u)
        comp("spring_collar", "Spring collar", collar, materials.get("zinc_steel"),
             (INNER_TOP_U - top_u) + 0.40)
    else:
        bottom_u = BRACKET_TOP_U + 0.006
        top_u = SEAL_U + 0.100
        cyl = _tube_z(f"cartridge_{side}", [(0.0, 0.0), (0.0145, 0.0), (0.0160, 0.006), (0.0160, top_u - bottom_u - 0.010),
                                            (0.0110, top_u - bottom_u), (0.0, top_u - bottom_u)], segments=32)
        geom.smooth(_along_fork(cyl, s, bottom_u), 35)
        comp("damper_cartridge", "Damper cartridge", cyl, materials.get("zinc_steel"),
             (INNER_TOP_U - bottom_u) + 0.10, note="Damping only, right leg (separate-function fork)")
        top_spring = hardware.coil_spring(f"top_out_spring_{side}", 0.016, 0.0022, 0.030, 6)
        geom.smooth(_along_fork(top_spring, s, top_u), 60)
        comp("top_out_spring", "Top-out spring", top_spring, materials.get("spring_steel"),
             (INNER_TOP_U - top_u) + 0.42)

    # Bottom bolt holding the internals, with its copper gasket (fiche 92153, 44045).
    bolt = hardware.socket_bolt(f"bottom_bolt_{side}", 0.008, 0.022)
    hardware.place(bolt, _fork_point(s, -0.030), tuple(-up))
    geom.smooth(bolt, 32)
    comp("bottom_bolt", "Bottom bolt (M8 x 1.25 Allen)", bolt, materials.get("zinc_steel"), 0.09, direction=tuple(-up))
    gasket = hardware.washer(f"gasket_{side}", 0.0082, 0.014, 0.0015)
    hardware.place(gasket, _fork_point(s, -0.0315), tuple(-up))
    geom.smooth(gasket, 32)
    comp("bottom_gasket", "Bottom bolt copper crush gasket", gasket, materials.get("copper_washer"), 0.06, direction=tuple(-up))

    # Axle clamp bolts in the split boss behind the axle (fiche 92154), heads down.
    back = Vector((0.0, math.cos(RAKE), -math.sin(RAKE))) * 0.031
    for k, dx in enumerate((-0.011, 0.011)):
        b = hardware.socket_bolt(f"axle_clamp_bolt_{side}_{k}", 0.008, 0.030)
        p = _fork_point(s, -0.022) + back + Vector((s * 0.004 + dx, 0, 0))
        hardware.place(b, p, tuple(-up))
        geom.smooth(b, 32)
        comp(f"axle_clamp_bolt_{k + 1}", f"Axle clamp bolt {k + 1} (M8 x 1.25 Allen)", b, materials.get("zinc_steel"), 0.07,
             direction=tuple(-up))
    return asm


# ---------------------------------------------------------------- yokes

def _yoke_outline(fork_r, stem_r, rear_r):
    """Plan-view outline of a yoke: hull of the two fork bosses, the stem boss and a rear lobe."""
    pts = (geom.circle_points(-FORK_X, -OFFSET, fork_r, 32) + geom.circle_points(FORK_X, -OFFSET, fork_r, 32)
           + geom.circle_points(0.0, 0.0, stem_r, 24) + geom.circle_points(0.0, 0.028, rear_r, 24))
    return geom.convex_hull(pts)


def _on_steering_axis(obj, z):
    """Tilt an object built in a horizontal plane onto the steering axis at height z.

    In the yoke's local frame, -Y is forwards (perpendicular to the axis) and +Z
    runs up the axis.
    """
    rot = Matrix.Rotation(-RAKE, 4, "X")
    obj.data.transform(Matrix.Translation(Vector(refs.steering_point(z))) @ rot)
    obj.data.update()
    return obj


def _yoke_slab(name, fork_r, stem_r, rear_r, thickness, bore_r):
    """Yoke plate with bores and clamp split slots for the fork tubes and the stem."""
    slab = geom.slab(name, _yoke_outline(fork_r, stem_r, rear_r), 0.0, thickness)
    cutters = [geom.cylinder(f"{name}_bore_{k}", bore_r, thickness * 4, segments=40, axis="Z",
                             center=(x, -OFFSET, 0.0)) for k, x in enumerate((-FORK_X, FORK_X))]
    # Clamp split slots on the outboard flank of each fork bore so pinch bolts bridge a real gap.
    for k, s in enumerate((-1, 1)):
        cutters.append(geom.box(f"{name}_slot_{k}", (0.030, 0.0025, thickness * 3),
                                center=(s * (FORK_X + bore_r + 0.010), -OFFSET, 0.0)))
    geom.boolean_difference(slab, cutters)
    geom.bevel(slab, 0.003, segments=2, angle_deg=40)
    geom.apply_modifiers(slab)
    return slab


def _pinch_bolts(asm, start, z, thickness, count, prefix):
    """Pinch bolts across the clamp split on the outboard side of each fork boss, heads forwards."""
    made = []
    for s in (-1, 1):
        for k in range(count):
            dz = 0.0 if count == 1 else (k - 0.5) * thickness * 0.5
            b = hardware.socket_bolt(f"{prefix}_{s}_{k}", 0.008, 0.032)
            local = Vector((s * (FORK_X + 0.030), -OFFSET - 0.016, dz))
            hardware.place(b, local, (0, -1, 0))
            geom.smooth(_on_steering_axis(b, z), 32)
            made.append((b, s, k))
    return made


def _lower_yoke():
    asm = parts.register_assembly(
        SYSTEM, 5, "lower_yoke", "Lower yoke and steering stem assembly",
        pivot=refs.steering_point(LOWER_YOKE_Z), explode_dir=(0, -0.3, -1), explode_dist=0.20,
        steering_lock_deg=refs.STEERING_LOCK_DEG, fork_offset_mm=round(OFFSET * 1000, 1),
        assumed="Plan shape, thickness and height on the axis")
    up = AXIS
    yoke = _yoke_slab("lower_yoke_plate", 0.040, 0.034, 0.030, 0.034, OUTER_R + 0.0003)
    stem_len = (TOP_YOKE_Z - LOWER_YOKE_Z) / AXIS.z
    stem = _tube_z("steering_stem", [(0.0, 0.0), (0.0125, 0.0), (0.0125, stem_len), (0.0, stem_len)], segments=32)
    for o in (yoke, stem):
        _on_steering_axis(o, LOWER_YOKE_Z)
    forged = geom.join([geom.material(yoke, materials.get("caliper_black")),
                        geom.material(stem, materials.get("zinc_steel"))], "lower_yoke_stem")
    geom.smooth(forged, 40)
    n = 1
    parts.register_component(asm, n, "yoke_stem", "Lower yoke and steering stem", forged, None, explode_dist=0.0)
    # Bearings and the adjusting nut ride up the stem when it comes apart; the dust seal sits on the yoke.
    pieces = [
        ("dust_seal", "Stem lower dust seal", hardware.oil_seal("ds", 0.026, 0.050, 0.0045), 0.0355, "rubber", 0.06),
        ("lower_bearing", "Lower steering bearing (30 x 52 x 16 mm)",
         hardware.ball_bearing("lb", 0.030, 0.052, 0.016, balls=12), 0.040, "bearing_steel", 0.10),
        ("upper_bearing", "Upper steering bearing (25 x 47 x 15 mm)",
         hardware.ball_bearing("ub", 0.025, 0.047, 0.015, balls=11), stem_len - 0.050, "bearing_steel", 0.18),
        ("adjusting_nut", "Stem preload adjusting nut (M25 x 1.5)", hardware.nut("an", 0.025, 0.010),
         stem_len - 0.032, "zinc_steel", 0.24),
    ]
    for slug, title, obj, u, mat, dist in pieces:
        hardware.place(obj, (0, 0, u), (0, 0, 1))
        geom.smooth(_on_steering_axis(obj, LOWER_YOKE_Z), 32)
        n += 1
        parts.register_component(asm, n, slug, title, obj, materials.get(mat), explode_dir=tuple(up),
                                 explode_dist=dist)
    for b, s, k in _pinch_bolts(asm, None, LOWER_YOKE_Z, 0.034, 2, "lower_pinch"):
        n += 1
        side = "right" if s < 0 else "left"
        parts.register_component(asm, n, f"pinch_bolt_{side}_{k + 1}", f"Lower yoke pinch bolt, {side} {k + 1} (M8)",
                                 b, materials.get("zinc_steel"), explode_dir=tuple(FORWARD), explode_dist=0.06)
    return asm


def _top_yoke():
    asm = parts.register_assembly(
        SYSTEM, 6, "top_yoke", "Top yoke assembly", pivot=refs.steering_point(TOP_YOKE_Z),
        explode_dir=(0, -0.3, 1), explode_dist=0.22, assumed="Plan shape, thickness and height on the axis")
    up = AXIS
    yoke = _yoke_slab("top_yoke_plate", 0.038, 0.030, 0.026, 0.024, OUTER_R + 0.0003)
    pieces = [geom.material(yoke, materials.get("caliper_black"))]
    for k, x in enumerate((-0.036, 0.036)):
        ped = geom.box(f"handlebar_pedestal_{k}", (0.030, 0.034, 0.034), center=(x, 0.012, 0.028))
        geom.bevel(ped, 0.005, segments=2)
        geom.apply_modifiers(ped)
        pieces.append(geom.material(ped, materials.get("caliper_black")))
    for o in pieces:
        _on_steering_axis(o, TOP_YOKE_Z)
    plate = geom.join(pieces, "top_yoke_plate")
    geom.smooth(plate, 40)
    n = 1
    parts.register_component(asm, n, "yoke", "Top yoke with handlebar pedestals", plate, None, explode_dist=0.0)
    washer_obj = hardware.washer("stem_washer", 0.0245, 0.040, 0.003)
    hardware.place(washer_obj, (0, 0, 0.024), (0, 0, 1))
    nut_obj = hardware.nut("stem_head_nut", 0.024, 0.014, flange=True)
    hardware.place(nut_obj, (0, 0, 0.027), (0, 0, 1))
    for slug, title, obj, mat, dist in (("stem_washer", "Stem head washer", washer_obj, "zinc_steel", 0.14),
                                        ("stem_head_nut", "Steering stem head nut (M24 x 1.5)", nut_obj, "zinc_steel", 0.20)):
        geom.smooth(_on_steering_axis(obj, TOP_YOKE_Z), 32)
        n += 1
        parts.register_component(asm, n, slug, title, obj, materials.get(mat), explode_dir=tuple(up),
                                 explode_dist=dist)
    for b, s, k in _pinch_bolts(asm, None, TOP_YOKE_Z, 0.024, 1, "top_pinch"):
        n += 1
        side = "right" if s < 0 else "left"
        parts.register_component(asm, n, f"pinch_bolt_{side}", f"Top yoke pinch bolt, {side} (M8)", b,
                                 materials.get("zinc_steel"), explode_dir=tuple(FORWARD), explode_dist=0.06)
    return asm


# ---------------------------------------------------------------- rear shock

def _shock_frame():
    upper, lower = Vector(refs.SHOCK_UPPER), Vector(refs.SHOCK_LOWER)
    axis = (lower - upper).normalized()
    side = Vector((1, 0, 0))
    p1 = (side - axis * side.dot(axis)).normalized()
    p2 = axis.cross(p1)
    return upper, lower, axis, p1, p2


def _rear_shock():
    upper, lower, axis, p1, p2 = _shock_frame()
    length = (lower - upper).length
    black = materials.get("black_anodised")

    def at(t):
        return upper + axis * t

    # Body: upper eye, damper body with a preload collar, damper rod, lower eye.
    eye_u = geom.cylinder("shock_eye_upper", 0.016, 0.028, segments=24, center=tuple(upper))
    body = geom.cylinder_between("shock_body", at(0.012), at(0.155), 0.023, segments=32)
    collar = geom.cylinder_between("shock_collar", at(0.095), at(0.110), 0.035, segments=32)
    rod = geom.cylinder_between("shock_rod", at(0.150), at(length - 0.020), 0.008, segments=16)
    seat = geom.cylinder_between("shock_lower_seat", at(length - 0.050), at(length - 0.040), 0.034, segments=32)
    clevis = geom.cylinder_between("shock_clevis", at(length - 0.042), at(length - 0.006), 0.016, segments=24)
    eye_l = geom.cylinder("shock_eye_lower", 0.015, 0.026, segments=24, center=tuple(lower))
    # Two telescoping halves: the body (upper eye, damper body, collar, hose) and
    # the lower half (rod, lower spring seat, clevis, lower eye). The rod slides
    # into the body as the shock compresses.
    pieces = [geom.material(o, black) for o in (eye_u, body, collar)]
    lower_pieces = [geom.material(o, black) for o in (seat, clevis, eye_l)]
    lower_pieces.append(geom.material(rod, materials.get("chrome")))
    # Hose from the body to the remote preload adjuster (traced: a silver unit
    # just forward of the shock's top, around Y 0.156, Z 0.676).
    knob_centre = upper + Vector((-0.040, 0.030, -0.018))
    hose = geom.tube("shock_hose", [tuple(at(0.07) + p2 * 0.022), tuple(at(0.04) - p1 * 0.03 + p2 * 0.03),
                                    tuple(knob_centre + Vector((0, 0.03, 0)))], 0.004, segments=10)
    pieces.append(geom.material(hose, materials.get("rubber")))
    shock = geom.join(pieces, "rear_shock")
    geom.smooth(shock, 40)
    parts.register(shock, SYSTEM, 7, "rear_shock", "Rear shock absorber",
                   pivot=tuple(upper), explode_dir=(-1, 0, 0.4), explode_dist=0.30,
                   spec="Offset laydown single shock, remote spring preload adjuster",
                   travel_mm=round(refs.REAR_TRAVEL * 1000),
                   eye_to_eye_mm=round(length * 1000),
                   assumed="Body and spring sizes")
    shock_lower = geom.join(lower_pieces, "rear_shock_lower")
    geom.smooth(shock_lower, 40)
    parts.register(shock_lower, SYSTEM, 10, "rear_shock_lower", "Rear shock rod and lower eye",
                   pivot=tuple(lower), explode_dir=(-1, 0.3, 0.2), explode_dist=0.30,
                   note="Slides into the shock body as the suspension compresses",
                   assumed="Rod and clevis sizes")

    # Spring: a helix between the collar and the lower seat.
    coils, wire, r_coil = 7.0, 0.0055, 0.030
    t0, t1 = 0.110, length - 0.050
    steps = int(coils * 24)
    pts = []
    for i in range(steps + 1):
        f = i / steps
        a = 2 * math.pi * coils * f
        pts.append(tuple(at(t0 + (t1 - t0) * f) + (p1 * math.cos(a) + p2 * math.sin(a)) * r_coil))
    spring = geom.tube("shock_spring", pts, wire, segments=10, smooth=False)
    geom.smooth(spring, 60)
    parts.register(spring, SYSTEM, 8, "rear_shock_spring", "Rear shock spring",
                   materials.get("black_anodised"), pivot=tuple(at((t0 + t1) / 2)),
                   explode_dir=(-1, 0, 0.6), explode_dist=0.42,
                   coils=coils, assumed="Coil count and wire size")

    # Remote preload adjuster knob.
    knob = geom.cylinder_between("preload_knob_body", knob_centre - Vector((0, 0.028, 0)),
                                 knob_centre + Vector((0, 0.028, 0)), 0.016, segments=24)
    grip = geom.cylinder_between("preload_knob_grip", knob_centre - Vector((0, 0.045, 0)),
                                 knob_centre - Vector((0, 0.027, 0)), 0.019, segments=16)
    adjuster = geom.join([geom.material(knob, materials.get("polished_aluminium")),
                          geom.material(grip, materials.get("black_anodised"))], "preload_adjuster")
    geom.smooth(adjuster, 40)
    parts.register(adjuster, SYSTEM, 9, "preload_adjuster", "Remote spring preload adjuster",
                   pivot=tuple(knob_centre), explode_dir=(-1, -0.3, 0.3), explode_dist=0.25,
                   assumed="Size and mounting position")
