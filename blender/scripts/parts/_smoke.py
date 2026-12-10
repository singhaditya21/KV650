"""Pipeline test parts. They exercise every helper and material type.

Built only with --test; the checks reject TEST parts in a real build.
"""

from kv650 import geom, materials, parts


def build():
    # Revolve: a tyre-like ring spinning on an axle along X, pivot on the axle.
    tyre_profile = [(0.20, -0.06), (0.27, -0.07), (0.31, -0.05), (0.32, 0.0),
                    (0.31, 0.05), (0.27, 0.07), (0.20, 0.06)]
    tyre = geom.revolve("tyre", tyre_profile, segments=96, axis="X", closed_profile=True)
    geom.transform(tyre, location=(0.0, 0.7, 0.32))
    geom.smooth(tyre, 40)
    parts.register(tyre, "TEST", 1, "tyre", "Test tyre", materials.get("tyre_rubber"),
                   pivot=(0.0, 0.7, 0.32), explode_dir=(0, 1, 0), explode_dist=0.3,
                   spec="Revolve helper check")

    # Revolve with poles: a closed hub, polished.
    hub_profile = [(0.0, -0.05), (0.05, -0.05), (0.06, -0.02), (0.06, 0.02),
                   (0.05, 0.05), (0.0, 0.05)]
    hub = geom.revolve("hub", hub_profile, segments=48, axis="X")
    geom.transform(hub, location=(0.0, 0.7, 0.32))
    geom.smooth(hub, 30)
    parts.register(hub, "TEST", 2, "hub", "Test hub", materials.get("polished_aluminium"),
                   pivot=(0.0, 0.7, 0.32), explode_dir=(1, 0, 0), explode_dist=0.2)

    # Tube: a bent exhaust-like pipe with heat-blued thin film.
    pipe = geom.tube("pipe", [(0.12, -0.55, 0.55), (0.14, -0.35, 0.25), (0.16, 0.0, 0.18),
                              (0.18, 0.4, 0.22)], radius=0.022, segments=24)
    geom.smooth(pipe, 60)
    parts.register(pipe, "TEST", 3, "pipe", "Test bent pipe", materials.get("heat_blued_steel"),
                   pivot=(0.12, -0.55, 0.55), explode_dir=(1, 0, -0.3), explode_dist=0.25)

    # Box with bevel and subdivision modifiers: a painted panel.
    panel = geom.box("panel", (0.18, 0.5, 0.22), center=(0.0, -0.3, 0.85))
    geom.bevel(panel, 0.03, segments=4)
    geom.subsurf(panel, 1)
    geom.smooth(panel, 50)
    parts.register(panel, "TEST", 4, "panel", "Test painted panel",
                   materials.paint("test_red", "#a3121c"),
                   pivot=(0.0, -0.3, 0.85), explode_dir=(0, 0, 1), explode_dist=0.3,
                   torque_nm=9.8)

    # Transmission lens with an emissive LED behind it.
    lens = geom.revolve("lens", [(0.0, 0.0), (0.05, 0.0), (0.05, -0.01), (0.04, -0.025),
                                 (0.0, -0.03)], segments=48, axis="Y")
    geom.transform(lens, location=(0.0, -0.56, 0.95))
    geom.smooth(lens, 60)
    parts.register(lens, "TEST", 5, "lens", "Test lens", materials.get("lens_clear"),
                   pivot=(0.0, -0.56, 0.95), explode_dir=(0, -1, 0), explode_dist=0.15)

    led = geom.revolve("led", [(0.0, 0.0), (0.03, 0.0), (0.03, -0.004), (0.0, -0.004)],
                       segments=32, axis="Y")
    geom.transform(led, location=(0.0, -0.545, 0.95))
    parts.register(led, "TEST", 6, "led", "Test LED", materials.led("test_white", "#e8f1ff"),
                   pivot=(0.0, -0.545, 0.95), explode_dir=(0, -1, 0), explode_dist=0.08)
