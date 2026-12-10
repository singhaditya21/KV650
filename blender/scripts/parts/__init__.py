"""Part scripts. Each module defines ``build()``, which creates and registers its parts.

BUILD_ORDER lists the modules built for the bike, in order. It follows the
modelling order in PLAN.md (phase 2): mechanical parts first, bodywork late,
engine internals last. Add each module here as it is written, for example:

    BUILD_ORDER = [
        "wheels_brakes",       # SYS-C
        "frame_swingarm",      # SYS-A
        "suspension",          # SYS-B
        "engine_exterior",     # SYS-D
        ...
    ]

``_smoke`` holds pipeline test parts and is only built with --test.
"""

BUILD_ORDER = [
    "wheels_brakes",       # SYS-C
    "frame_swingarm",      # SYS-A
    "suspension",          # SYS-B
    "engine",              # SYS-D engine exterior and exhaust
    "drivetrain",          # SYS-D sprockets and chain
    "cooling_intake",      # SYS-D radiator, fan, hoses, airbox, throttle bodies
    "internals",           # SYS-D crank, pistons, valvetrain, clutch, gearbox (cutaway)
    "bodywork",            # SYS-E bodywork and lighting
    "controls",            # SYS-F controls, footrests, instruments
    "hydraulics_electrics",  # SYS-C ABS & brake lines; SYS-F ignition, charging, ECU & cables
    "finishes",            # UVs and normal-map textures (no parts; runs last)
]
