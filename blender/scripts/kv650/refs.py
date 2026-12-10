"""Official dimensions from references/dimensions.json, in metres where useful."""

import json
import os
import re

from . import REFERENCES_DIR

INCH = 0.0254

with open(os.path.join(REFERENCES_DIR, "dimensions.json")) as _f:
    DATA = json.load(_f)

WHEELBASE = DATA["dimensions_mm"]["wheelbase"] / 1000.0
RAKE_DEG = DATA["chassis"]["rake_deg"]
TRAIL = DATA["chassis"]["trail_mm"] / 1000.0


def tyre(size):
    """Parse a tyre size such as '120/70ZR17M/C (58W)'.

    Returns (section_width_m, section_height_m, bead_radius_m, outer_radius_m).
    """
    match = re.match(r"(\d+)/(\d+)\D*?(\d+)", size)
    if not match:
        raise ValueError(f"Can't read tyre size {size!r}")
    width_mm, aspect, rim_in = (int(g) for g in match.groups())
    width = width_mm / 1000.0
    height = width * aspect / 100.0
    bead_r = rim_in * INCH / 2.0
    return width, height, bead_r, bead_r + height


FRONT_TYRE = tyre(DATA["chassis"]["front_tyre"])
REAR_TYRE = tyre(DATA["chassis"]["rear_tyre"])

# Wheel centres in Blender space: Y = 0 is mid-wheelbase, nose towards -Y,
# axle height equals the unloaded tyre radius (the studio photo agrees within 1%).
FRONT_AXLE = (0.0, -WHEELBASE / 2.0, FRONT_TYRE[3])
REAR_AXLE = (0.0, WHEELBASE / 2.0, REAR_TYRE[3])


def _steering_axis():
    """Steering axis from rake and trail.

    It meets the ground `trail` ahead of the front tyre's contact point and
    leans back by the rake angle. Returns (ground_point, unit_direction_up).
    """
    import math
    rake = math.radians(RAKE_DEG)
    ground = (0.0, FRONT_AXLE[1] - TRAIL, 0.0)
    return ground, (0.0, math.sin(rake), math.cos(rake))


STEERING_GROUND, STEERING_DIR = _steering_axis()


def steering_point(z):
    """Point on the steering axis at height z."""
    t = z / STEERING_DIR[2]
    return (0.0, STEERING_GROUND[1] + STEERING_DIR[1] * t, z)


BORE = DATA["engine"]["bore_mm"] / 1000.0
STROKE = DATA["engine"]["stroke_mm"] / 1000.0

# Engine points traced in the studio side photo (Y, Z), right side:
# crank end plug (806.7, 683.3) px and clutch cover centre (751.7, 635) px.
# Their spacing, 134 mm, fits the official 88/42 primary gears at module ~2.06.
CRANK = (-0.090, 0.386)
CLUTCH = (0.010, 0.475)
CYLINDER_TILT_DEG = 25.0         # forward inclination (estimate, fits the exhaust ports)

# Drive: 15T front and 46T rear sprockets (spec), 520 chain (15.875 mm pitch).
FRONT_SPROCKET_T, REAR_SPROCKET_T = (int(t) for t in DATA["drivetrain"]["final_reduction"]["teeth"].split("/")[::-1])
CHAIN_PITCH = 0.015875
# Output shaft (estimate), solved for packaging: the 39T first-gear wheel stays
# inside the crankcase ahead of the swingarm pivot, and the chain's top run
# clears the pivot tube.
OUTPUT_SHAFT = (0.072, 0.440)
CHAIN_X = 0.083                  # chain line: clears the tyre, left arm and crankcase

FRONT_TRAVEL = DATA["chassis"]["front_wheel_travel_mm"] / 1000.0
REAR_TRAVEL = DATA["chassis"]["rear_wheel_travel_mm"] / 1000.0
STEERING_LOCK_DEG = DATA["chassis"]["steering_angle_deg"]["left"]


def fork_offset():
    """Perpendicular distance from the steering axis to the fork axis (through the axle)."""
    import math
    rake = math.radians(RAKE_DEG)
    return FRONT_TYRE[3] * math.sin(rake) - TRAIL * math.cos(rake)


# Rear shock eyes, traced in the studio side photo: lower eye on top of the
# swingarm's right arm, upper eye under the frame's upper cross member.
SHOCK_LOWER = (-0.110, 0.398, 0.548)
SHOCK_UPPER = (-0.090, 0.118, 0.690)

# Swingarm pivot: centre of the round pivot cover in the studio side photo,
# (667, 653) px, converted with the camera match in references/views.json.
SWINGARM_PIVOT = (0.0, 0.1654, 0.4418)
