"""Bill-of-materials systems and part naming.

Every part mesh is named with its BOM code, for example ``SYS-B_07_rear_shock``.
The web app finds parts by these names, so they must stay stable.
"""

import re

SYSTEMS = {
    "SYS-A": "Frame and chassis",
    "SYS-B": "Suspension and steering",
    "SYS-C": "Wheels and brakes",
    "SYS-D": "Engine and drivetrain",
    "SYS-E": "Bodywork and lighting",
    "SYS-F": "Controls and electrics",
    "SYS-G": "Touring accessories",
    "TEST": "Pipeline test parts (never shipped)",
}

CODE_RE = re.compile(r"^(SYS-[A-G]|TEST)_(\d{2})_([a-z0-9]+(?:_[a-z0-9]+)*)$")


def code(system, index, slug):
    """Build a BOM code and check it follows the naming convention."""
    if system not in SYSTEMS:
        raise ValueError(f"Unknown system {system!r}; expected one of {sorted(SYSTEMS)}")
    if not 1 <= index <= 99:
        raise ValueError(f"Part index must be 1-99, got {index}")
    result = f"{system}_{index:02d}_{slug}"
    if not CODE_RE.match(result):
        raise ValueError(f"{result!r} is not a valid BOM code (slug must be lower_snake_case)")
    if len(result) > 63:
        raise ValueError(f"{result!r} is longer than Blender's 63-character name limit")
    return result


def system_of(bom_code):
    match = CODE_RE.match(bom_code)
    if not match:
        raise ValueError(f"{bom_code!r} is not a valid BOM code")
    return match.group(1)
