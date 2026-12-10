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
