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

from kv650 import geom, materials, parts, refs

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

def _fork_outer(s):
    side = "right" if s < 0 else "left"
    top_u = (FORK_TOP_Z - AXLE.z) / AXIS.z
    length = top_u - SEAL_U
    # Outer tube: seal housing at the bottom, then a slimmer tube with two clamp bands.
    profile = [(INNER_R + 0.001, 0.0), (OUTER_R + 0.0025, 0.0), (OUTER_R + 0.0025, 0.045),
               (OUTER_R, 0.060), (OUTER_R, length - 0.004), (OUTER_R - 0.003, length),
               (INNER_R + 0.001, length)]
    tube = geom.material(_tube_z(f"fork_outer_{side}", profile), materials.get("black_anodised"))
    _along_fork(tube, s, SEAL_U)
    dust = geom.material(_tube_z(f"fork_dust_seal_{side}", [
        (INNER_R + 0.0005, -0.012), (OUTER_R + 0.001, -0.012), (OUTER_R + 0.002, 0.0),
        (INNER_R + 0.0005, 0.0)], segments=32), materials.get("rubber"))
    _along_fork(dust, s, SEAL_U)
    # Fork cap with its adjuster: preload on the left leg, rebound on the right (spec).
    cap = geom.material(_tube_z(f"fork_cap_{side}", [
        (0.0, 0.0), (OUTER_R - 0.002, 0.0), (OUTER_R - 0.002, 0.010), (0.017, 0.014),
        (0.0, 0.014)], segments=6), materials.get("zinc_steel"))
    _along_fork(cap, s, top_u)
    knob = geom.material(_tube_z(f"fork_adjuster_{side}", [
        (0.0, 0.0), (0.008, 0.0), (0.008, 0.010), (0.0, 0.010)], segments=16),
        materials.get("polished_aluminium"))
    _along_fork(knob, s, top_u + 0.014)
    leg = geom.join([tube, dust, cap, knob], f"fork_outer_{side}")
    geom.smooth(leg, 40)
    adjuster = "rebound damping" if s < 0 else "spring preload"
    parts.register(
        leg, SYSTEM, 1 if s < 0 else 2, f"fork_outer_{side}", f"Fork outer tube, {side}",
        pivot=tuple(_fork_point(s, SEAL_U)), explode_dir=(s, 0, 0.6), explode_dist=0.30,
        spec=f"41 mm inverted fork, {adjuster} adjuster in the cap",
        assumed="Outer tube diameter, leg spacing and the top height",
    )


def _fork_inner(s):
    side = "right" if s < 0 else "left"
    chrome = materials.get("chrome")
    cast = materials.get("caliper_black")
    # Inner tube from the axle bracket up into the outer tube (overlap hidden inside).
    tube = geom.material(_tube_z(f"fork_inner_{side}", [
        (0.0, 0.0), (INNER_R, 0.0), (INNER_R, SEAL_U - BRACKET_TOP_U + 0.15), (0.0, SEAL_U - BRACKET_TOP_U + 0.15)]),
        chrome)
    _along_fork(tube, s, BRACKET_TOP_U)
    # Axle bracket: a cast sleeve around the tube bottom, an axle boss, and the
    # rear lug with two axial caliper bolts.
    sleeve = geom.material(_tube_z(f"fork_bracket_{side}", [
        (0.0, -0.030), (0.029, -0.030), (0.031, 0.0), (0.028, BRACKET_TOP_U - 0.005),
        (INNER_R + 0.003, BRACKET_TOP_U + 0.004), (0.0, BRACKET_TOP_U + 0.004)], segments=32), cast)
    _along_fork(sleeve, s, 0.0)
    boss = geom.material(geom.cylinder(f"fork_axle_boss_{side}", 0.025, 0.050, segments=32,
                                       center=tuple(_fork_point(s, 0.0))), cast)
    # Caliper lug: reaches back towards the caliper, 16 degrees above the axle (see wheels_brakes).
    caliper_dir = Vector((0.0, math.cos(math.radians(16.0)), math.sin(math.radians(16.0))))
    lug_a = _fork_point(s, 0.035) + Vector((-s * 0.012, 0, 0))
    lug_b = AXLE + Vector((s * FORK_X - s * 0.012, 0, 0)) + caliper_dir * 0.085
    lug = geom.material(geom.cylinder_between(f"fork_caliper_lug_{side}", lug_a, lug_b, 0.013,
                                              segments=20), cast)
    bolts = []
    for k, d in enumerate((0.060, 0.090)):
        p = AXLE + Vector((s * FORK_X - s * 0.012, 0, 0)) + caliper_dir * d + Vector((0, 0, 0.02 * (k - 0.5)))
        bolts.append(geom.material(geom.cylinder(f"fork_caliper_bolt_{side}_{k}", 0.006, 0.040,
                                                 segments=6, center=tuple(p)),
                                   materials.get("zinc_steel")))
    leg = geom.join([tube, sleeve, boss, lug] + bolts, f"fork_inner_{side}")
    geom.smooth(leg, 40)
    parts.register(
        leg, SYSTEM, 3 if s < 0 else 4, f"fork_inner_{side}",
        f"Fork inner tube and axle bracket, {side}",
        pivot=tuple(_fork_point(s, 0.0)), explode_dir=(s, 0, -0.2), explode_dist=0.30,
        spec="41 mm inner tube, cast axle bracket with axial caliper mounts",
        travel_mm=round(refs.FRONT_TRAVEL * 1000),
        assumed="Bracket shape and caliper lug position",
    )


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


def _lower_yoke():
    yoke = geom.slab("lower_yoke", _yoke_outline(0.040, 0.034, 0.030), 0.0, 0.034)
    geom.bevel(yoke, 0.006, segments=3, angle_deg=40)
    geom.apply_modifiers(yoke)
    geom.material(yoke, materials.get("caliper_black"))
    # Steering stem up through the head pipe to the top yoke.
    stem_len = (TOP_YOKE_Z - LOWER_YOKE_Z) / AXIS.z
    stem = geom.material(_tube_z("steering_stem", [(0.0, 0.0), (0.0125, 0.0), (0.0125, stem_len),
                                                   (0.0, stem_len)], segments=24),
                         materials.get("zinc_steel"))
    for obj in (yoke, stem):
        _on_steering_axis(obj, LOWER_YOKE_Z)
    lower = geom.join([yoke, stem], "lower_yoke")
    geom.smooth(lower, 40)
    parts.register(lower, SYSTEM, 5, "lower_yoke", "Lower yoke and steering stem",
                   pivot=refs.steering_point(LOWER_YOKE_Z), explode_dir=(0, -0.3, -1),
                   explode_dist=0.20, steering_lock_deg=refs.STEERING_LOCK_DEG,
                   fork_offset_mm=round(OFFSET * 1000, 1),
                   assumed="Plan shape, thickness and height on the axis")


def _top_yoke():
    yoke = geom.slab("top_yoke", _yoke_outline(0.038, 0.030, 0.026), 0.0, 0.024)
    geom.bevel(yoke, 0.005, segments=3, angle_deg=40)
    geom.apply_modifiers(yoke)
    pieces = [geom.material(yoke, materials.get("caliper_black"))]
    # Handlebar pedestals (diagram F2340) and the stem nut.
    for k, x in enumerate((-0.036, 0.036)):
        ped = geom.box(f"handlebar_pedestal_{k}", (0.030, 0.034, 0.034), center=(x, 0.012, 0.028))
        geom.bevel(ped, 0.005, segments=2)
        geom.apply_modifiers(ped)
        pieces.append(geom.material(ped, materials.get("caliper_black")))
    pieces.append(geom.material(_tube_z("stem_nut", [(0.0, 0.0), (0.016, 0.0), (0.016, 0.018),
                                                     (0.0, 0.018)], segments=6),
                                materials.get("zinc_steel")))
    geom.transform(pieces[-1], location=(0, 0, 0.010))
    for obj in pieces:
        _on_steering_axis(obj, TOP_YOKE_Z)
    top = geom.join(pieces, "top_yoke")
    geom.smooth(top, 40)
    parts.register(top, SYSTEM, 6, "top_yoke", "Top yoke with handlebar pedestals",
                   pivot=refs.steering_point(TOP_YOKE_Z), explode_dir=(0, -0.3, 1),
                   explode_dist=0.22, assumed="Plan shape, thickness and height on the axis")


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
