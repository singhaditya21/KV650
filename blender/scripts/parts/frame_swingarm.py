"""SYS-A frame and swingarm.

Layout from Kawasaki's 2022 Versys 650 parts diagrams (F2120 frame, F2141
swingarm; local reference only). The frame is one welded steel-pipe assembly:
  - steering head pipe on the 25 degree steering axis (rake and trail from the
    spec sheet);
  - main pipes from the head back over the engine to pressed pivot plates;
  - down pipes from the main pipes to the front engine mounts, side rails from
    there back to the pivot plates (a diamond on each side), and short lower
    pipes from the head pipe to the down pipes;
  - a welded rear frame: seat rails, lower stays and braces.
The swingarm is a steel box-section unit with axle slots, chain adjusters, a
long pivot shaft and a chain slider on the left arm.

Traced from the studio side photo (converted with the camera match in
references/views.json): swingarm pivot and right-arm profile, the down pipe
and side rail, and the three rear-frame tubes visible under the seat.
Everything hidden by bodywork (head pipe height, main pipe path, cross
members) is an estimate, marked in the parts' metadata.
"""

import math

from mathutils import Vector

from kv650 import geom, materials, parts, refs

SYSTEM = "SYS-A"
PIPE_R = 0.0175          # main frame pipes, about 35 mm (estimate)
SMALL_PIPE_R = 0.0125    # rear frame pipes, about 25 mm (estimate)
PIVOT = Vector(refs.SWINGARM_PIVOT)
REAR_AXLE = Vector(refs.REAR_AXLE)

# Swingarm arms: centre planes at +-110 mm, 34 mm wide, which clears the
# 160 mm tyre, the rear disc and the caliper bracket. The frame's pivot plates
# sit outside them at +-137 mm.
ARM_X = 0.110
ARM_WIDTH = 0.034
PLATE_X = 0.137

# Right-arm side profile (Y, Z) traced in the studio side photo: a tall box whose
# bottom edge follows the pivot-to-axle line and drops at the end to take the
# axle. Measured: about 133 mm tall at Y 0.40 and 139 mm at Y 0.69.
ARM_PROFILE = [(0.135, 0.475), (0.148, 0.418), (0.190, 0.404), (0.400, 0.390),
               (0.660, 0.327), (0.700, 0.288), (0.748, 0.290), (0.758, 0.335),
               (0.752, 0.405), (0.690, 0.462), (0.400, 0.524), (0.250, 0.530),
               (0.170, 0.505)]

# Front engine mount: bolt at (933, 610) px in the side photo.
FRONT_MOUNT = (0.100, -0.316, 0.522)


def build():
    _frame()
    _swingarm()
    _pivot_shaft()
    _chain_adjusters()
    _chain_slider()


# ---------------------------------------------------------------- frame

def _head_pipe():
    """Steering head pipe on the steering axis, about Z 0.80 to 0.956 m (estimate)."""
    bottom, top = Vector(refs.steering_point(0.802)), Vector(refs.steering_point(0.956))
    length = (top - bottom).length
    pipe = geom.revolve("head_pipe", [(0.019, -length / 2), (0.026, -length / 2),
                                       (0.026, length / 2), (0.019, length / 2)],
                        segments=40, axis="Z", closed_profile=True)
    # Lean the pipe back by the rake: rotating -rake about X sends +Z towards +Y.
    geom.transform(pipe, rotation_deg=(-refs.RAKE_DEG, 0, 0), location=(bottom + top) / 2)
    return pipe


def _side_pipes(s):
    """All pipes on one side; s = +1 for the rider's left (+X), -1 for the right."""
    head_upper = Vector(refs.steering_point(0.915)) + Vector((0, 0.012, 0))
    head_lower = Vector(refs.steering_point(0.83)) + Vector((0, 0.010, 0))
    fx, fy, fz = FRONT_MOUNT
    front_mount = (s * fx, fy, fz)
    pipes = []
    # Main pipe: head -> splays wide around the tank/airbox -> pivot plate top.
    pipes.append(geom.tube(f"main_pipe_{s}", [
        tuple(head_upper + Vector((s * 0.012, 0, 0))),
        (s * 0.080, -0.26, 0.875),
        (s * 0.118, -0.12, 0.800),
        (s * 0.128, 0.05, 0.730),
        (s * 0.132, 0.12, 0.655),
    ], PIPE_R, segments=20))
    # Down pipe (traced: Y -0.164, Z 0.758 down to the front engine mount).
    pipes.append(geom.tube(f"down_pipe_{s}", [
        (s * 0.116, -0.150, 0.790), (s * 0.110, -0.164, 0.758), front_mount,
    ], PIPE_R * 0.9, segments=20, smooth=False))
    # Short lower pipe from the head pipe to the top of the down pipe.
    pipes.append(geom.tube(f"lower_pipe_{s}", [
        tuple(head_lower + Vector((s * 0.010, 0, 0))),
        (s * 0.070, -0.300, 0.800),
        (s * 0.112, -0.170, 0.770),
    ], PIPE_R * 0.8, segments=18))
    # Side rail: straight from the front mount back to the pivot plate (traced
    # from Y -0.248, Z 0.534 to Y 0.032, Z 0.667).
    rail_dir = Vector((0, 0.032 + 0.248, 0.667 - 0.534)).normalized()
    rail_end = Vector((0, 0.032, 0.667)) + rail_dir * 0.085
    pipes.append(geom.tube(f"side_rail_{s}", [
        front_mount, (s * 0.108, -0.248, 0.534), (s * 0.124, 0.032, 0.667),
        (s * 0.132, rail_end.y, rail_end.z),
    ], PIPE_R * 0.85, segments=20, smooth=False))
    # Rear frame. Seat rail: pivot plate top -> tail.
    pipes.append(geom.tube(f"seat_rail_{s}", [
        (s * 0.130, 0.10, 0.650),
        (s * 0.115, 0.22, 0.705),
        (s * 0.104, 0.40, 0.720),
        (s * 0.098, 0.46, 0.725),
        (s * 0.085, 0.78, 0.800),
        (s * 0.070, 1.00, 0.845),
    ], SMALL_PIPE_R, segments=16))
    # Lower stay (traced: Y 0.325, Z 0.521 -> Y 0.576, Z 0.753) up to the seat rail.
    pipes.append(geom.tube(f"lower_stay_{s}", [
        (s * 0.132, 0.230, 0.470),
        (s * 0.118, 0.325, 0.521),
        (s * 0.100, 0.576, 0.753),
        (s * 0.090, 0.660, 0.790),
    ], SMALL_PIPE_R, segments=16, smooth=False))
    # Braces (traced): seat rail down to the passenger footrest mount, and a short
    # diagonal from the seat rail to the lower stay.
    pipes.append(geom.tube(f"brace_vertical_{s}", [
        (s * 0.100, 0.455, 0.725), (s * 0.106, 0.487, 0.515)], SMALL_PIPE_R * 0.9,
        segments=14, smooth=False))
    pipes.append(geom.tube(f"brace_diagonal_{s}", [
        (s * 0.100, 0.456, 0.722), (s * 0.106, 0.410, 0.600)], SMALL_PIPE_R * 0.9,
        segments=14, smooth=False))
    return pipes


def _pivot_plate(s):
    """Pressed pivot plate with bosses for the swingarm pivot and rear engine mounts.

    Outline from the black plate around the pivot cover in the side photo
    (about Y 0.12-0.25, Z 0.33-0.66).
    """
    x = s * PLATE_X
    # Front edge sits against the crankcase, behind the clutch cover and oil filler.
    outline = [(0.120, 0.660), (0.150, 0.665), (0.205, 0.610), (0.245, 0.545),
               (0.250, 0.430), (0.225, 0.345), (0.160, 0.330), (0.130, 0.360),
               (0.120, 0.450)]
    plate = geom.prism(f"pivot_plate_{s}", outline, x, 0.014)
    geom.bevel(plate, 0.004, segments=2, angle_deg=40)
    geom.apply_modifiers(plate)
    pieces = [plate]
    bosses = [(tuple(PIVOT.yz), 0.026, 0.030),        # swingarm pivot
              ((0.128, 0.530), 0.018, 0.024),           # upper rear engine mount
              ((0.136, 0.405), 0.018, 0.024)]           # lower rear engine mount
    for k, ((y, z), r, length) in enumerate(bosses):
        pieces.append(geom.cylinder(f"pivot_boss_{s}_{k}", r, length, segments=28,
                                    center=(x, y, z)))
    return pieces


def _frame():
    black = materials.get("satin_black_frame")
    pieces = [_head_pipe()]
    fx, fy, fz = FRONT_MOUNT
    for s in (-1, 1):
        pieces += _side_pipes(s)
        pieces += _pivot_plate(s)
        pieces.append(geom.cylinder(f"front_mount_boss_{s}", 0.019, 0.030, segments=24,
                                    center=(s * fx, fy, fz)))
    # Cross tube behind the airbox (top shock-mount area) and rear-frame cross members.
    pieces.append(geom.tube("cross_upper", [(-0.130, 0.085, 0.700), (0.130, 0.085, 0.700)],
                            0.020, segments=20, smooth=False))
    pieces.append(geom.tube("cross_head", [(-0.075, -0.30, 0.800), (0.075, -0.30, 0.800)],
                            0.014, segments=16, smooth=False))
    # Clevis tabs under the upper cross tube for the rear shock's upper eye.
    upper = Vector(refs.SHOCK_UPPER)
    for k, dx in enumerate((-0.016, 0.016)):
        pieces.append(geom.box(f"shock_upper_tab_{k}", (0.005, 0.045, 0.040),
                               center=tuple(upper + Vector((dx, -0.010, 0.006)))))
    for y, z, half in ((0.62, 0.775, 0.090), (0.98, 0.843, 0.072)):
        pieces.append(geom.tube(f"cross_rear_{y}", [(-half, y, z), (half, y, z)],
                                SMALL_PIPE_R, segments=14, smooth=False))
    for p in pieces:
        geom.smooth(p, 40)
        geom.material(p, black)
    frame = geom.join(pieces, "main_frame")
    centre = Vector(refs.steering_point(0.879))
    parts.register(
        frame, SYSTEM, 1, "main_frame", "Main frame with welded rear frame",
        pivot=tuple(centre), explode_dir=(0, 0, 0), explode_dist=0.0,
        spec="Diamond frame, high-tensile steel pipe",
        assumed="Pipe diameters, head pipe height, and every pipe hidden by bodywork",
        rake_deg=refs.RAKE_DEG, trail_mm=round(refs.TRAIL * 1000),
    )


# ---------------------------------------------------------------- swingarm

def _along():
    """Unit vector from the pivot to the rear axle, and the angle it makes (degrees)."""
    along = (REAR_AXLE - PIVOT).normalized()
    return along, math.degrees(math.atan2(along.z, along.y))


def _arm(s):
    """One arm: the traced side profile extruded 34 mm wide, with an axle slot."""
    arm = geom.prism(f"arm_{s}", ARM_PROFILE, s * ARM_X, ARM_WIDTH)
    along, angle = _along()
    # Axle slot: 22 mm tall, 50 mm long along the swingarm, centred just behind the axle.
    slot = geom.box(f"arm_slot_{s}", (ARM_WIDTH + 0.01, 0.050, 0.022))
    geom.transform(slot, rotation_deg=(angle, 0, 0),
                   location=tuple(REAR_AXLE + along * 0.012 + Vector((s * ARM_X, 0, 0))))
    geom.boolean_difference(arm, [slot])
    return arm


def _swingarm():
    along, angle = _along()
    pieces = [_arm(-1), _arm(1)]
    # Pivot tube spanning both arms.
    pieces.append(geom.cylinder("swingarm_pivot_tube", 0.024, 2 * ARM_X + ARM_WIDTH,
                                segments=32, center=tuple(PIVOT)))
    # Cross member just behind the pivot, ahead of the tyre.
    cross = geom.box("swingarm_cross", (2 * ARM_X, 0.060, 0.070), center=(0, 0.235, 0.455))
    pieces.append(cross)
    # Clevis tabs for the offset laydown shock's lower eye, on top of the right arm
    # (eye position traced in the side photo).
    shock_mount = Vector(refs.SHOCK_LOWER)
    for k, dx in enumerate((-0.016, 0.016)):
        pieces.append(geom.box(f"shock_tab_{k}", (0.005, 0.040, 0.050),
                               center=tuple(shock_mount + Vector((dx, 0, -0.012)))))
    for p in pieces:
        geom.bevel(p, 0.004, segments=2, angle_deg=35)
        geom.apply_modifiers(p)
        geom.smooth(p, 40)
        geom.material(p, materials.get("satin_black_frame"))
    arm = geom.join(pieces, "swingarm")
    length = (REAR_AXLE - PIVOT).length
    parts.register(
        arm, SYSTEM, 2, "swingarm", "Swingarm", pivot=tuple(PIVOT),
        explode_dir=(0, 1, -0.35), explode_dist=0.25,
        spec="Steel box section",
        length_mm=round(length * 1000),
        assumed="Left arm copies the right arm's profile; cross member",
        shock_lower_mount=",".join(f"{v:.4f}" for v in shock_mount),
    )


def _pivot_shaft():
    length = 2 * PLATE_X + 0.040
    profile = [(0.0, -length / 2), (0.0095, -length / 2), (0.0095, length / 2 - 0.010),
               (0.017, length / 2 - 0.010), (0.017, length / 2), (0.0, length / 2)]
    shaft = geom.revolve("pivot_shaft", profile, segments=32, axis="X")
    nut = geom.cylinder("pivot_nut", 0.016, 0.012, segments=6, center=(-length / 2 + 0.002, 0, 0))
    shaft = geom.join([geom.material(shaft, materials.get("zinc_steel")),
                       geom.material(nut, materials.get("zinc_steel"))], "pivot_shaft")
    geom.transform(shaft, location=tuple(PIVOT))
    geom.smooth(shaft, 40)
    parts.register(shaft, SYSTEM, 3, "swingarm_pivot_shaft", "Swingarm pivot shaft",
                   pivot=tuple(PIVOT), explode_dir=(1, 0, 0), explode_dist=0.40,
                   spec="Steel, 19 mm", assumed="Diameter")


def _chain_adjusters():
    """Silver adjuster blocks on the outer face of each arm end, with adjuster bolts."""
    along, angle = _along()
    pieces = []
    for s in (-1, 1):
        x = s * (ARM_X + ARM_WIDTH / 2 + 0.004)
        block = geom.box(f"adjuster_{s}", (0.008, 0.034, 0.030))
        geom.transform(block, rotation_deg=(angle, 0, 0), location=tuple(REAR_AXLE + Vector((x, 0, 0))))
        geom.bevel(block, 0.002, segments=2)
        geom.apply_modifiers(block)
        pieces.append(geom.material(block, materials.get("polished_aluminium")))
        bolt = geom.cylinder(f"adjuster_bolt_{s}", 0.004, 0.040, segments=12, axis="Y")
        geom.transform(bolt, rotation_deg=(angle, 0, 0),
                       location=tuple(REAR_AXLE + along * 0.050 + Vector((s * ARM_X, 0, 0))))
        pieces.append(geom.material(bolt, materials.get("zinc_steel")))
    adjusters = geom.join(pieces, "chain_adjusters")
    geom.smooth(adjusters, 40)
    parts.register(adjusters, SYSTEM, 4, "chain_adjusters", "Chain adjusters, left and right",
                   pivot=tuple(REAR_AXLE), explode_dir=(0, 1, 0), explode_dist=0.12,
                   assumed="Block size")


def _chain_slider():
    """Black plastic chain slider along the top of the left arm, near the pivot."""
    centre = (ARM_X, 0.300, 0.534)
    slider = geom.box("chain_slider", (ARM_WIDTH + 0.006, 0.200, 0.010), center=centre)
    geom.bevel(slider, 0.003, segments=3)
    geom.apply_modifiers(slider)
    geom.smooth(slider, 40)
    parts.register(slider, SYSTEM, 5, "chain_slider", "Chain slider",
                   materials.get("plastic_black_textured"), pivot=centre,
                   explode_dir=(1, 0, 0.5), explode_dist=0.15,
                   assumed="Size and position")
