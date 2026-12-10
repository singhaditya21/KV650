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
    """Direct-mount offset laydown rear shock & remote hydraulic spring preload adjuster
    (Kawasaki fiche F2151, part 45014)."""
    upper, lower, axis, p1, p2 = _shock_frame()
    length = (lower - upper).length
    black = materials.get("black_anodised")

    def at(t):
        return upper + axis * t

    def place_on_shock(obj, t_pos, dir_vec=None):
        hardware.place(obj, at(t_pos), tuple(dir_vec or axis))
        return obj

    # ---------------- SYS-B_07: Upper damper body assembly
    asm_up = parts.register_assembly(
        SYSTEM, 7, "rear_shock", "Rear shock damper body assembly (fiche F2151)",
        pivot=tuple(upper), explode_dir=(-1, 0, 0.4), explode_dist=0.30,
        spec="Offset laydown Showa/KYB single shock, direct mount, hydraulic preload jack",
        travel_mm=round(refs.REAR_TRAVEL * 1000),
        eye_to_eye_mm=round(length * 1000))
    nu = 0

    def add_up(slug, title, obj, mat, direction, dist, **meta):
        nonlocal nu
        nu += 1
        geom.smooth(obj, 34)
        parts.register_component(asm_up, nu, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    eye_u = geom.cylinder("shock_eye_upper", 0.017, 0.030, segments=28, axis="X", center=tuple(upper))
    eye_u_bore = geom.cylinder("shock_eye_u_bore", 0.011, 0.040, segments=24, axis="X", center=tuple(upper))
    geom.boolean_difference(eye_u, [eye_u_bore])
    geom.material(eye_u, black)
    body = geom.material(geom.cylinder_between("shock_body", at(0.014), at(0.156), 0.023, segments=36), black)
    jack = geom.material(geom.cylinder_between("shock_preload_jack", at(0.055), at(0.098), 0.031, segments=36),
                         materials.get("cast_aluminium"))
    damper_cast = geom.join([eye_u, body, jack], "shock_damper_body")
    add_up("damper_body", "Damper cylinder & hydraulic preload slave jack (45014)", damper_cast, None, (-1, 0, 0), 0.0)

    collar = hardware.bush("shock_upper_seat", 0.048, 0.070, 0.012)
    place_on_shock(collar, 0.098)
    add_up("upper_spring_seat", "Hydraulic preload upper spring seat", collar, "black_anodised", axis, 0.07)

    u_bush = hardware.bush("shock_upper_bush", 0.0102, 0.022, 0.030)
    hardware.place(u_bush, upper + Vector((-0.015, 0, 0)), (1, 0, 0))
    add_up("upper_eye_bush", "Upper eye bonded rubber silentblock (92160)", u_bush, "rubber", (-1, 0, 0), 0.09)

    u_col = hardware.bush("shock_upper_collar", 0.0102, 0.015, 0.036)
    hardware.place(u_col, upper + Vector((-0.018, 0, 0)), (1, 0, 0))
    add_up("upper_eye_collar", "Upper mount steel sleeve collar (92152)", u_col, "zinc_steel", (-1, 0, 0), 0.14)

    u_wash = hardware.washer("shock_upper_washer", 0.0104, 0.022, 0.0022)
    hardware.place(u_wash, upper + Vector((-0.021, 0, 0)), (-1, 0, 0))
    add_up("upper_mount_washer", "Upper shock mount plain washer (92200)", u_wash, "zinc_steel", (-1, 0, 0), 0.19)

    u_bolt = hardware.hex_bolt("shock_upper_bolt", 0.010, 0.056, flange=True)
    hardware.place(u_bolt, upper + Vector((-0.023, 0, 0)), (-1, 0, 0))
    add_up("upper_mount_bolt", "Upper shock clevis bolt (92154, M10 x 1.25 x 56)", u_bolt, "zinc_steel", (-1, 0, 0), 0.26)

    u_nut = hardware.nut("shock_upper_nut", 0.010, flange=True, lock=True)
    hardware.place(u_nut, upper + Vector((0.020, 0, 0)), (1, 0, 0))
    add_up("upper_mount_nut", "Upper shock clevis flange locknut (M10 x 1.25)", u_nut, "zinc_steel", (1, 0, 0), 0.16)

    knob_centre = upper + Vector((-0.044, 0.036, -0.016))
    banjo_pos = at(0.072) - p1 * 0.031
    hose = geom.tube("shock_hose", [tuple(banjo_pos), tuple(at(0.045) - p1 * 0.046 + p2 * 0.022),
                                    tuple(knob_centre + Vector((0, 0.028, 0)))], 0.0042, segments=12)
    add_up("hydraulic_hose", "Remote preload high-pressure hydraulic hose", hose, "rubber", (-1, 0, 0.2), 0.10)
    b_bolt = hardware.banjo_bolt("shock_body_banjo", 0.008, 0.018)
    hardware.place(b_bolt, banjo_pos - p1 * 0.009, tuple(-p1))
    add_up("slave_banjo_bolt", "Preload slave banjo bolt (M8 x 1.25 cross-drilled)", b_bolt, "zinc_steel", -p1, 0.16)
    for k, off in enumerate((0.0, 0.0075)):
        cw = hardware.washer(f"shock_body_cw_{k}", 0.0082, 0.013, 0.0012)
        hardware.place(cw, banjo_pos - p1 * off, tuple(-p1))
        add_up(f"slave_copper_washer_{k + 1}", f"Slave banjo copper crush washer {k + 1}", cw, "copper_washer", -p1, 0.11 + 0.03 * k)

    # ---------------- SYS-B_08: Coil spring (single mesh scaled axially by rig.js)
    coils, wire, r_coil = 7.0, 0.0056, 0.030
    t0, t1 = 0.110, length - 0.050
    steps = int(coils * 24)
    pts = []
    for i in range(steps + 1):
        f = i / steps
        a = 2 * math.pi * coils * f
        pts.append(tuple(at(t0 + (t1 - t0) * f) + (p1 * math.cos(a) + p2 * math.sin(a)) * r_coil))
    spring = geom.tube("shock_spring", pts, wire, segments=12, smooth=False)
    geom.smooth(spring, 60)
    parts.register(spring, SYSTEM, 8, "rear_shock_spring", "Rear shock coil spring",
                   materials.get("spring_steel"), pivot=tuple(at((t0 + t1) / 2)),
                   explode_dir=(-1, 0, 0.6), explode_dist=0.42, coils=coils)

    # ---------------- SYS-B_10: Piston rod & lower bearing eye assembly
    asm_lo = parts.register_assembly(
        SYSTEM, 10, "rear_shock_lower", "Rear shock piston rod & lower bearing eye assembly (fiche F2151)",
        pivot=tuple(lower), explode_dir=(-1, 0.3, 0.2), explode_dist=0.30,
        note="Slides into the damper body as the rear suspension compresses")
    nl = 0

    def add_lo(slug, title, obj, mat, direction, dist, **meta):
        nonlocal nl
        nl += 1
        geom.smooth(obj, 34)
        parts.register_component(asm_lo, nl, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    rod = geom.material(geom.cylinder_between("shock_rod", at(0.145), at(length - 0.022), 0.0072, segments=24),
                        materials.get("chrome"))
    clevis = geom.material(geom.cylinder_between("shock_clevis", at(length - 0.040), at(length - 0.008), 0.015, segments=24),
                           black)
    eye_l = geom.cylinder("shock_eye_lower", 0.0165, 0.028, segments=28, axis="X", center=tuple(lower))
    eye_l_bore = geom.cylinder("shock_eye_l_bore", 0.012, 0.036, segments=24, axis="X", center=tuple(lower))
    geom.boolean_difference(eye_l, [eye_l_bore])
    geom.material(eye_l, black)
    rod_eye = geom.join([rod, clevis, eye_l], "shock_rod_eye")
    add_lo("rod_and_eye", "Hard-chromed 14 mm damper rod & lower eye", rod_eye, None, axis, 0.0)

    bumper = hardware.bush("shock_bump_stop", 0.0145, 0.030, 0.024)
    place_on_shock(bumper, length - 0.076)
    add_lo("bump_stop", "Polyurethane jounce bump stop", bumper, "rubber", -axis, 0.09)

    l_seat = hardware.washer("shock_lower_seat", 0.024, 0.068, 0.008)
    place_on_shock(l_seat, length - 0.050)
    add_lo("lower_spring_seat", "Lower spring retainer dish", l_seat, "black_anodised", -axis, 0.06)

    l_nb = hardware.needle_bearing("shock_lower_nb", 0.017, 0.024, 0.020, rollers=15)
    hardware.place(l_nb, lower + Vector((-0.010, 0, 0)), (1, 0, 0))
    add_lo("lower_needle_bearing", "Lower shock eye needle bearing (92046, 17 x 24 x 20 mm)",
           l_nb, "bearing_steel", (-1, 0, 0), 0.10)

    for sgn, side in ((-1, "right"), (1, "left")):
        gs = hardware.oil_seal(f"shock_lower_seal_{side}", 0.017, 0.024, 0.004)
        hardware.place(gs, lower + Vector((sgn * 0.011, 0, 0)), (sgn, 0, 0))
        add_lo(f"lower_grease_seal_{side}", f"Lower shock eye grease seal, {side} (92049)",
               gs, "rubber", (sgn, 0, 0), 0.15)

    l_sleeve = hardware.bush("shock_lower_sleeve", 0.0102, 0.017, 0.032)
    hardware.place(l_sleeve, lower + Vector((-0.016, 0, 0)), (1, 0, 0))
    add_lo("lower_bearing_sleeve", "Hardened lower eye sleeve (42036, 10 x 17 x 32 mm)",
           l_sleeve, "bearing_steel", (-1, 0, 0), 0.20)

    l_bolt = hardware.hex_bolt("shock_lower_bolt", 0.010, 0.054, flange=True)
    hardware.place(l_bolt, lower + Vector((-0.020, 0, 0)), (-1, 0, 0))
    add_lo("lower_mount_bolt", "Lower shock clevis bolt (92153, M10 x 1.25 x 54)",
           l_bolt, "zinc_steel", (-1, 0, 0), 0.27)

    l_nut = hardware.nut("shock_lower_nut", 0.010, flange=True, lock=True)
    hardware.place(l_nut, lower + Vector((0.020, 0, 0)), (1, 0, 0))
    add_lo("lower_mount_nut", "Lower shock clevis flange locknut (92015, M10 x 1.25)",
           l_nut, "zinc_steel", (1, 0, 0), 0.18)

    # ---------------- SYS-B_09: Remote hydraulic preload adjuster assembly
    asm_pr = parts.register_assembly(
        SYSTEM, 9, "preload_adjuster", "Remote hydraulic spring preload adjuster assembly (fiche F2151)",
        pivot=tuple(knob_centre), explode_dir=(-1, 0, 0.3), explode_dist=0.22,
        spec="Stepless hand-wheel hydraulic master cylinder on frame stay 55020")
    npr = 0

    def add_pr(slug, title, obj, mat, direction, dist, **meta):
        nonlocal npr
        npr += 1
        geom.smooth(obj, 34)
        parts.register_component(asm_pr, npr, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    mc_cyl = geom.cylinder_between("preload_mc_cyl", knob_centre - Vector((0, 0.022, 0)),
                                   knob_centre + Vector((0, 0.030, 0)), 0.0165, segments=28)
    add_pr("master_cylinder", "Preload hydraulic master cylinder", mc_cyl, "cast_aluminium", (-1, 0, 0), 0.06)

    knob = geom.cylinder_between("preload_knob_grip", knob_centre - Vector((0, 0.044, 0)),
                                 knob_centre - Vector((0, 0.022, 0)), 0.021, segments=12)
    geom.bevel(knob, 0.0025, segments=2)
    geom.apply_modifiers(knob)
    add_pr("adjuster_handwheel", "Fluted preload adjuster handwheel", knob, "plastic_black_textured", (0, -1, 0), 0.12)

    k_screw = hardware.jis_screw("preload_knob_screw", 0.005, 0.014)
    hardware.place(k_screw, knob_centre - Vector((0, 0.0445, 0)), (0, -1, 0))
    add_pr("handwheel_screw", "Handwheel retaining JIS cross screw (M5 x 0.8 x 14)", k_screw, "zinc_steel", (0, -1, 0), 0.18)

    stay = geom.box("preload_bracket_55020", (0.004, 0.046, 0.044),
                    center=tuple(knob_centre + Vector((0.020, 0.010, 0.016))))
    geom.bevel(stay, 0.002, segments=2)
    geom.apply_modifiers(stay)
    add_pr("mounting_bracket", "Remote adjuster frame bracket (55020)", stay, "satin_black_frame", (-1, 0, 0), 0.02)

    damp = hardware.bush("preload_grommet", 0.0085, 0.018, 0.010)
    hardware.place(damp, knob_centre + Vector((0.016, 0.014, 0.028)), (-1, 0, 0))
    add_pr("rubber_grommet", "Bracket vibration grommet (92160A)", damp, "rubber", (-1, 0, 0), 0.09)

    col = hardware.bush("preload_collar", 0.0082, 0.012, 0.013)
    hardware.place(col, knob_centre + Vector((0.015, 0.014, 0.028)), (-1, 0, 0))
    add_pr("bracket_collar", "Grommet steel collar (92027)", col, "zinc_steel", (-1, 0, 0), 0.13)

    b1 = hardware.socket_bolt("preload_mount_bolt_1", 0.008, 0.030)
    hardware.place(b1, knob_centre + Vector((0.014, 0.014, 0.028)), (-1, 0, 0))
    add_pr("frame_mount_bolt", "Adjuster frame mount Allen bolt (92151, M8 x 1.25 x 30)", b1, "zinc_steel", (-1, 0, 0), 0.19)

    b2 = hardware.hex_bolt("preload_cyl_bolt", 0.006, 0.020, flange=True, af=0.008)
    hardware.place(b2, knob_centre + Vector((0.023, 0.004, 0.002)), (1, 0, 0))
    add_pr("cylinder_mount_bolt", "Cylinder bracket flange bolt (M6 x 1.0 x 20)", b2, "zinc_steel", (1, 0, 0), 0.11)

    m_banjo = hardware.banjo_bolt("preload_master_banjo", 0.008, 0.018)
    hardware.place(m_banjo, knob_centre + Vector((0, 0.038, 0)), (0, 1, 0))
    add_pr("master_banjo_bolt", "Master cylinder cross-drilled banjo bolt (M8 x 1.25)", m_banjo, "zinc_steel", (0, 1, 0), 0.15)
    for k, dy in enumerate((0.030, 0.0365)):
        cw = hardware.washer(f"preload_mc_cw_{k}", 0.0082, 0.013, 0.0012)
        hardware.place(cw, knob_centre + Vector((0, dy, 0)), (0, 1, 0))
        add_pr(f"master_copper_washer_{k + 1}", f"Master banjo copper washer {k + 1}", cw, "copper_washer", (0, 1, 0), 0.09 + 0.03 * k)
