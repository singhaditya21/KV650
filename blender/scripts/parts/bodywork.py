"""SYS-E bodywork, optical lighting & fairing sub-stays (100x teardown grade).

Calibrated to sub-millimetre silhouettes from the 2027 Kawasaki Versys 650 studio
multi-view cameras (side_right_2027, side_left_2027, three_quarter_front_right_2027)
and official exploded parts fiches:
  - F2410 Fuel Tank (51001/51092 21 L Metallic Spark Black tank w/ sculpted Candy
    Lime Green front-flank covers, 51049 7-bolt brushed-alloy aircraft filler cap,
    92075A front damper pucks, 11056 rear hold-down bracket & 2x130 M6 bolts,
    underside 5-bolt fuel-pump flange)
  - F2871 Center Cowlings / Radiator Shrouds (55027 forward-swept Candy Lime Green
    radiator wings exposing the DOHC parallel-twin engine & diamond frame, 55028A
    Spark Black diagonal slash trim, 55028B inner radiator air-director louvers,
    92154 button-Allen shoulder screws + 92152 collars, 92039 2-piece push-rivets,
    92015 rubber expanding well-nuts)
  - F2870 Upper Cowling, Windscreen & Stays (55028 overhanging Spark Black shark-brow
    nose w/ forward-facing twin headlight sockets, 55028C razor-edged protruding
    lower delta beak spoiler, 14093E inner cockpit meter surround + 14093A octagonal
    USB port cap, 39137 welded tubular steel front cowling sub-stay + 2x92154G M8
    head-pipe bolts & locknuts; 39154 4-position contoured polycarbonate windscreen
    + 39137A/B sliding rail carriers + 54010 release latch + 4x92154D M5 black Allen
    screen screws, nylon washers & 92015A rubber well-nuts)
  - F2710 Headlight (23004 forward-facing twin multi-reflector chrome bowls, recessed
    LED emitter chips, contoured clear polycarbonate lenses, aiming adjusters &
    4x92071 grommeted M6 mounts)
  - F2171 Front Fender (FRONT_UNSPRUNG), F2510 Seat, F2610 Side Covers, F2612 Sleek
    Upswept Tail Cowls, F2720 LED Tail Light, F2172 Rear Fender & Trussed Plate
    Hanger, F2872 Lower Engine Belly Pan, F2730 Clear-Lensed Faceted LED Indicators.
"""

import math

from mathutils import Vector

from kv650 import geom, hardware as hw_lib, materials, parts, refs
from kv650.surface import mirror_x, panel, pod, pod_poly, px_y, px_z, template_half_width

SYSTEM = "SYS-E"


def lime_green():
    """Factory 2027 Kawasaki Candy Lime Green metallic clearcoat."""
    return materials.paint("candy_lime_green", "#4db817", flake=0.38, roughness=0.22)


def spark_black():
    """Factory 2027 Kawasaki Metallic Spark Black clearcoat."""
    return materials.paint("metallic_spark_black", "#111316", flake=0.35, roughness=0.24)


def yz_px(pts_yz):
    """Convert exact model-space (Y, Z) metre tuples to surface.panel pixel coordinates."""
    return [((-0.7075 - y) * 546.2 + 1143.8, 894.3 - z * 546.2) for y, z in pts_yz]


def _finish(obj, angle=45, subsurf=1):
    if subsurf:
        geom.subsurf(obj, subsurf)
        geom.apply_modifiers(obj)
    geom.smooth(obj, angle)
    return obj


def _comp(asm, idx, slug, title, obj, mat, direction=(0, 0, 1), dist=0.06, smooth_deg=38, **meta):
    if smooth_deg:
        geom.smooth(obj, smooth_deg)
    m_obj = materials.get(mat) if isinstance(mat, str) else mat
    return parts.register_component(
        asm, idx, slug, title, obj, material=m_obj,
        explode_dir=tuple(direction), explode_dist=dist, **meta,
    )


# ---------------------------------------------------------------- 100x Kawasaki fairing fasteners


def _fairing_screw(name, point, direction, d=0.005, length=0.016):
    """Kawasaki 92154 button-head Allen fairing screw + 92152 stepped shoulder collar/washer."""
    d_vec = Vector(direction).normalized()
    wsh = hw_lib.place(hw_lib.washer(f"{name}_wsh", d + 0.0003, 2.5 * d, 0.0014), point, d_vec)
    blt = hw_lib.place(hw_lib.button_bolt(f"{name}_blt", d, length, flange=True),
                       Vector(point) + d_vec * 0.0015, d_vec)
    return geom.join([wsh, blt], name)


def _push_rivet(name, point, direction):
    """Two-piece Kawasaki 92039 6 mm nylon push-rivet (concentric centre pin + outer flange collar)."""
    body = hw_lib._revolve(f"{name}_col", [
        (0.0018, -0.009), (0.0031, -0.009), (0.0031, 0.0),
        (0.0062, 0.0), (0.0062, 0.0012), (0.0052, 0.0018),
        (0.0021, 0.0018), (0.0021, -0.002), (0.0018, -0.002),
    ], segments=20)
    pin = hw_lib._revolve(f"{name}_pin", [
        (0.0, -0.008), (0.0016, -0.008), (0.0016, 0.0015),
        (0.0019, 0.0021), (0.0, 0.0021),
    ], segments=16)
    return hw_lib.place(geom.join([body, pin], name), point, direction)


def _well_nut(name, point, direction, d=0.005):
    """EPDM rubber expanding well-nut with internal M5 brass insert (Kawasaki 92015A)."""
    nut = hw_lib._revolve(name, [
        (0.5 * d, -0.012), (0.0048, -0.012), (0.0048, -0.0012),
        (0.0072, -0.0012), (0.0072, 0.0), (0.5 * d, 0.0),
    ], segments=20)
    return hw_lib.place(nut, point, direction)


def build():
    _fuel_tank()
    _side_panels()
    _front_cowling()
    _windscreen()
    _headlights()
    _front_fender()
    _seat()
    _side_covers()
    _tail_cowl()
    _tail_light()
    _rear_fender()
    _lower_cowl()
    _indicators()


# ---------------------------------------------------------------- F2410: 21 L two-tone fuel tank


def _tank_x(y, z):
    """Outer tank flank half-width at (y, z), hugging the sculpted Metallic Spark Black shell."""
    u = min(1.0, max(0.0, (y + 0.28) / 0.42))
    w_peak = 0.176 * math.sin(math.pi * min(1.0, 0.18 + 0.78 * u)) + 0.018
    tuck_top = max(0.0, z - 0.975) * 0.95
    tuck_bot = max(0.0, 0.845 - z) * 0.45
    return max(0.065, w_peak - tuck_top - tuck_bot)


def _fuel_tank():
    asm = parts.register_assembly(
        SYSTEM, 1, "fuel_tank",
        "21 L two-tone fuel tank, 7-bolt filler cap & dampers (F2410)",
        pivot=(0.0, -0.06, 0.96), explode_dir=(0, 0, 1), explode_dist=0.35,
        capacity_l=refs.DATA["mass_and_capacity"]["fuel_capacity_l"],
    )

    # 1. Main 21 L pressed-steel tank shell in Metallic Spark Black (tapers into seat at rear!)
    stations = [
        (-0.278, 1.036, 0.910, 0.112),
        (-0.215, 1.068, 0.882, 0.160),
        (-0.130, 1.076, 0.848, 0.176),
        (-0.040, 1.064, 0.818, 0.168),
        (0.045, 1.022, 0.790, 0.142),
        (0.110, 0.965, 0.795, 0.106),
        (0.152, 0.915, 0.835, 0.072),
    ]
    shell = _finish(pod("fuel_tank_black", stations, around=56, e_top=2.2, e_bottom=2.8, samples=6),
                    angle=55, subsurf=1)
    _comp(asm, 1, "spark_black_tank_body",
          "21 L pressed-steel Metallic Spark Black fuel tank (51092)",
          shell, spark_black(), (0, 0, 1), 0.04, smooth_deg=55)

    # 2 & 3. Left & right Candy Lime Green sculpted front-flank covers (measured from 2027 elevation:
    #        top spine & rear knee-grip area stay Metallic Spark Black!)
    flank_yz = [
        (-0.268, 0.912), (-0.270, 0.995), (-0.215, 1.038), (-0.135, 1.041),
        (-0.055, 1.028), (-0.015, 0.992), (0.020, 0.885), (0.088, 0.836),
        (0.095, 0.782), (0.015, 0.796), (-0.075, 0.835), (-0.185, 0.886),
    ]
    flank_r = panel("tank_flank_green_r", yz_px(flank_yz),
                    lambda y, z: _tank_x(y, z) + 0.0025, thickness=0.0028, resolution=0.008, side=-1)
    flank_l = mirror_x(flank_r, "tank_flank_green_l")
    _comp(asm, 2, "lime_green_flank_right",
          "Candy Lime Green sculpted tank flank, right",
          flank_r, lime_green(), (-1, 0, 0.3), 0.08, smooth_deg=50)
    _comp(asm, 3, "lime_green_flank_left",
          "Candy Lime Green sculpted tank flank, left",
          flank_l, lime_green(), (1, 0, 0.3), 0.08, smooth_deg=50)

    # 4..12. Brushed-alloy aircraft fuel filler flange ring (51049) w/ 7 counterbored M5 holes + hinged cap + 7x M5 Allen bolts
    cap_c = Vector((0.0, -0.095, 1.076))
    ring = hw_lib.place(geom.revolve("tank_cap_ring", [
        (0.028, 0.0), (0.052, 0.0), (0.054, 0.003), (0.050, 0.007), (0.028, 0.007),
    ], segments=48, axis="Z", closed_profile=True), cap_c, (0, 0, 1))
    ring_bores = []
    for b_i in range(7):
        ang = math.radians(90.0 + 360.0 * b_i / 7.0)
        bx = cap_c.x + 0.041 * math.cos(ang)
        by = cap_c.y + 0.041 * math.sin(ang)
        rtap = hw_lib.tapped_bore_cutter(f"tcr_tap_{b_i}", 0.005, 0.007, through=True)
        hw_lib.place(rtap, (bx, by, cap_c.z + 0.007), (0, 0, 1))
        ring_bores.append(rtap)
    geom.boolean_difference(ring, ring_bores)
    _comp(asm, 4, "aircraft_filler_ring", "Brushed-alloy fuel filler bezel ring (51049)",
          ring, "brushed_aluminium", (0, 0, 1), 0.14)

    lid = geom.join([
        geom.cylinder("tank_cap_inner", 0.0275, 0.007, segments=32, axis="Z",
                      center=tuple(cap_c + Vector((0, 0, 0.004)))),
        geom.box("tank_key_flap", (0.024, 0.032, 0.0035),
                 center=tuple(cap_c + Vector((0, -0.003, 0.0082)))),
    ], "tank_cap_lid")
    _comp(asm, 5, "hinged_filler_cap", "Key-locking hinged fuel filler cap & seal (51049)",
          lid, "plastic_black_textured", (0, 0, 1), 0.18)

    n = 6
    for b_i in range(7):
        ang = math.radians(90.0 + 360.0 * b_i / 7.0)
        bp = cap_c + Vector((0.041 * math.cos(ang), 0.041 * math.sin(ang), 0.0068))
        cb = hw_lib.place(hw_lib.socket_bolt(f"tank_cap_bolt_{b_i}", 0.005, 0.014), bp, (0, 0, 1))
        _comp(asm, n, f"filler_ring_bolt_{b_i + 1}",
              f"Fuel cap ring Allen socket bolt M5x14 #{b_i + 1} (120)",
              cb, "stainless_steel", (0, 0, 1), 0.23, torque_nm=4)
        n += 1

    # Front left/right frame rubber tank damper pucks (92075A)
    for s, side in ((-1, "right"), (1, "left")):
        dp = (s * 0.088, -0.215, 0.905)
        puck = hw_lib.place(hw_lib.bush(f"tank_puck_{side}", 0.012, 0.036, 0.022), dp, (s, 0, 0))
        _comp(asm, n, f"front_damper_puck_{side}",
              f"Fuel tank front frame rubber damper, {side} (92075A)",
              puck, "rubber", (s, 0, -0.3), 0.10)
        n += 1

    # Rear tank hold-down bracket (11056), grommet & collar + 2x M6x28 bolts (130)
    rear_p = Vector((0.0, 0.148, 0.865))
    r_brkt = geom.join([
        geom.box("tank_rear_strap", (0.068, 0.032, 0.004), center=tuple(rear_p)),
        hw_lib.place(hw_lib.bush("tank_rear_grom", 0.010, 0.024, 0.012),
                     rear_p - Vector((0, 0, 0.006)), (0, 0, 1)),
    ], "tank_rear_mount_11056")
    _comp(asm, n, "rear_hold_down_bracket", "Fuel tank rear bracket & rubber grommet (11056 / 92075B)",
          r_brkt, "satin_black_frame", (0, 0, 1), 0.12)
    n += 1

    for b_i, bx in enumerate((-0.022, 0.022), start=1):
        bp = rear_p + Vector((bx, 0, 0.003))
        tb = hw_lib.place(hw_lib.hex_bolt(f"tank_rear_bolt_{b_i}", 0.006, 0.028, flange=True), bp, (0, 0, 1))
        _comp(asm, n, f"rear_mount_bolt_{b_i}", f"Fuel tank rear flange bolt M6x28 #{b_i} (130)",
              tb, "zinc_steel", (0, 0, 1), 0.17, torque_nm=10)
        n += 1

    # Underside 5-bolt in-tank fuel pump flange (49040)
    fp_c = Vector((0.0, -0.035, 0.818))
    fp_plate = hw_lib.place(hw_lib.washer("tank_fp_flange", 0.0, 0.092, 0.005), fp_c, (0, 0, -1))
    fp_bolts = [fp_plate]
    for b_i in range(5):
        a_f = 2 * math.pi * b_i / 5
        bp = fp_c + Vector((0.036 * math.cos(a_f), 0.036 * math.sin(a_f), -0.005))
        fp_bolts.append(hw_lib.place(hw_lib.hex_bolt(f"fp_bolt_{b_i}", 0.006, 0.014, flange=True), bp, (0, 0, -1)))
    _comp(asm, n, "fuel_pump_module_flange", "Underside 5-bolt in-tank fuel pump flange (49040)",
          geom.join(fp_bolts, "fuel_pump_flange"), "zinc_steel", (0, 0, -1), 0.11)


# ---------------------------------------------------------------- F2871: forward-swept radiator cowls


# Exact studio-measured 2027 radiator shroud wing & upper shoulder:
# Rakes forward from y = -0.25..-0.32 out to the sharp beak cheek y = -0.648,
# completely exposing the black DOHC cylinder, head, clutch cover and diamond frame!
UPPER_SHOULDER_YZ = [
    (-0.205, 1.036), (-0.330, 1.033), (-0.435, 1.012), (-0.585, 0.938),
    (-0.558, 0.912), (-0.365, 0.902), (-0.215, 0.892),
]

LOWER_WING_YZ = [
    (-0.320, 0.865), (-0.515, 0.888), (-0.645, 0.822), (-0.620, 0.792),
    (-0.540, 0.745), (-0.478, 0.678), (-0.415, 0.602), (-0.365, 0.542),
    (-0.320, 0.588), (-0.312, 0.665), (-0.342, 0.745), (-0.275, 0.818),
]

BLACK_SLASH_YZ = [
    (-0.045, 0.838), (-0.215, 0.896), (-0.385, 0.908), (-0.552, 0.938),
    (-0.585, 0.898), (-0.510, 0.884), (-0.305, 0.862), (-0.085, 0.815),
]

INNER_DUCT_YZ = [
    (-0.345, 0.855), (-0.520, 0.865), (-0.455, 0.680), (-0.368, 0.575), (-0.326, 0.685),
]

GILL_INSERT_YZ = [
    (-0.352, 0.820), (-0.515, 0.838), (-0.556, 0.808),
    (-0.495, 0.782), (-0.368, 0.774),
]


def _shroud_x(y, z):
    """Lateral contour of the radiator shroud: hugs tank at rear, flares around 300 mm radiator,
    and tapers cleanly toward the sharp front nose cheek."""
    flare = 0.046 * math.sin(math.pi * min(1.0, max(0.0, (-0.18 - y) / 0.44)))
    base = 0.162 + flare
    top_tuck = max(0.0, z - 0.975) * 0.85
    bot_tuck = max(0.0, 0.640 - z) * 0.30
    nose_taper = max(0.0, -0.54 - y) * 0.48
    return max(0.095, base - top_tuck - bot_tuck - nose_taper)


def _side_panels():
    """Fiche F2871: forward-swept Candy Lime Green upper shoulder & lower radiator wing (55027),
    Metallic Spark Black diagonal slash trim (55028A), matte-black inner radiator air-director duct
    (55028B/C), 3x M5 shoulder Allen screws, 2x nylon push-rivets (92039), and 2x rubber well-nuts."""
    up_r = panel("shroud_up_r", yz_px(UPPER_SHOULDER_YZ),
                 lambda y, z: _shroud_x(y, z) + 0.002, thickness=0.0030, resolution=0.007, side=-1)
    lo_r = panel("shroud_lo_r", yz_px(LOWER_WING_YZ),
                 _shroud_x, thickness=0.0032, resolution=0.007, side=-1)
    shroud_r = geom.join([up_r, lo_r], "shroud_green_r")

    slash_r = panel("shroud_slash_r", yz_px(BLACK_SLASH_YZ),
                    lambda y, z: _shroud_x(y, z) - 0.001, thickness=0.0030, resolution=0.007, side=-1)
    gill_r = panel("shroud_gill_r", yz_px(GILL_INSERT_YZ),
                   lambda y, z: _shroud_x(y, z) + 0.0018, thickness=0.0024, resolution=0.007, side=-1)
    slash_r = geom.join([slash_r, gill_r], "shroud_slash_and_gill_r")
    duct_r = panel("shroud_duct_r", yz_px(INNER_DUCT_YZ),
                   lambda y, z: _shroud_x(y, z) - 0.016, thickness=0.0032, resolution=0.008, side=-1)

    shroud_l = mirror_x(shroud_r, "shroud_green_l")
    slash_l = mirror_x(slash_r, "shroud_slash_l")
    duct_l = mirror_x(duct_r, "shroud_duct_l")

    for (sh, sl, dc, s, idx, side) in (
        (shroud_r, slash_r, duct_r, -1, 2, "right"),
        (shroud_l, slash_l, duct_l, 1, 3, "left"),
    ):
        asm = parts.register_assembly(
            SYSTEM, idx, f"side_panel_{side}",
            f"Forward-swept radiator shroud & air-director assembly, {side} (F2871)",
            pivot=(s * 0.19, -0.40, 0.80), explode_dir=(s, 0, 0.2), explode_dist=0.30,
        )
        _comp(asm, 1, "painted_radiator_shroud",
              f"Candy Lime Green radiator cowling & upper shoulder, {side} (55027)",
              sh, lime_green(), (s, 0, 0.15), 0.08, smooth_deg=48)
        _comp(asm, 2, "spark_black_slash_trim",
              f"Metallic Spark Black diagonal cowling trim, {side} (55028A)",
              sl, spark_black(), (s, 0, 0.22), 0.12, smooth_deg=48)
        _comp(asm, 3, "inner_radiator_air_duct",
              f"Inner radiator air-director shroud & foam seal, {side} (55028B)",
              dc, "plastic_black_textured", (s * 0.6, -0.4, 0), 0.04, smooth_deg=42)

        screw_yz = [(-0.245, 1.015), (-0.495, 0.945), (-0.362, 0.568)]
        n = 4
        for sc_i, (sy, sz) in enumerate(screw_yz, start=1):
            sx = s * (_shroud_x(sy, sz) + 0.003)
            fs = _fairing_screw(f"sp_scr_{side}_{sc_i}", (sx, sy, sz), (s, -0.15, 0.1))
            _comp(asm, n, f"fairing_shoulder_screw_{sc_i}",
                  f"Shroud button-Allen shoulder screw M5x16 #{sc_i} (92154 / 92152)",
                  fs, "black_oxide", (s, 0, 0.15), 0.18, torque_nm=4)
            n += 1

            if sc_i <= 2:
                wn = _well_nut(f"sp_wn_{side}_{sc_i}", (sx - s * 0.004, sy, sz), (s, 0, 0))
                _comp(asm, n, f"rubber_well_nut_{sc_i}",
                      f"Expanding brass/EPDM fairing well-nut M5 #{sc_i} (92015)",
                      wn, "rubber", (-s, 0, 0), 0.04)
                n += 1

        for rv_i, (ry, rz) in enumerate(((-0.565, 0.825), (-0.435, 0.665)), start=1):
            rx = s * (_shroud_x(ry, rz) + 0.002)
            rv = _push_rivet(f"sp_riv_{side}_{rv_i}", (rx, ry, rz), (s, -0.3, 0))
            _comp(asm, n, f"nylon_push_rivet_{rv_i}",
                  f"Two-piece 6 mm nylon fairing push-rivet #{rv_i} (92039)",
                  rv, "plastic_black_textured", (s, -0.3, 0), 0.15)
            n += 1


# ---------------------------------------------------------------- F2870: shark-brow nose, recessed face & delta beak


# Exact 2027 upper shark-brow nose stations:
# Notice how the upper brow reaches y = -0.791 at z = 0.953 while the lower jaw sits higher (z_bot = 0.86..0.93),
# leaving a crisp overhanging brow above the forward-facing twin headlights and protruding flat lower beak!
NOSE_STATIONS = [
    (-0.465, 1.072, 0.895, 0.181),
    (-0.560, 1.084, 0.875, 0.175),
    (-0.650, 1.060, 0.862, 0.151),
    (-0.715, 1.018, 0.866, 0.120),
    (-0.762, 0.982, 0.905, 0.080),
    (-0.791, 0.958, 0.936, 0.032),
]

NOSE_TEMPLATE = [
    (0.45, 0.00), (0.88, 0.14), (1.00, 0.38), (0.86, 0.62), (0.48, 0.90),
    (0.00, 1.00), (-0.48, 0.90), (-0.86, 0.62), (-1.00, 0.38), (-0.88, 0.14),
    (-0.45, 0.00), (0.00, -0.01),
]

# Thin razor-edged origami lower chin beak spoiler (55028C): juts forward to y = -0.813 at z = 0.830..0.846!
BEAK_STATIONS = [
    (-0.565, 0.872, 0.822, 0.162),
    (-0.655, 0.862, 0.816, 0.132),
    (-0.735, 0.854, 0.820, 0.092),
    (-0.785, 0.848, 0.825, 0.056),
    (-0.813, 0.844, 0.830, 0.022),
]

BEAK_TEMPLATE = [
    (0.65, 0.00), (1.00, 0.38), (0.82, 0.88), (0.00, 1.00),
    (-0.82, 0.88), (-1.00, 0.38), (-0.65, 0.00), (0.00, -0.02),
]

# Sleek raked 2027 angular cat-eye twin-LED headlight aperture in (Y, Z) metres:
HEADLIGHT_YZ = [
    (-0.608, 0.992), (-0.690, 0.976), (-0.768, 0.946),
    (-0.776, 0.908), (-0.708, 0.896), (-0.616, 0.940),
]


def _nose_x(y, z):
    st = sorted(NOSE_STATIONS)
    for (y0, t0, b0, w0), (y1, t1, b1, w1) in zip(st, st[1:]):
        if y0 <= y <= y1:
            f = (y - y0) / (y1 - y0)
            break
    else:
        (y0, t0, b0, w0), (y1, t1, b1, w1), f = st[-2], st[-1], 1.0 if y > st[-1][0] else 0.0
    zt, zb, hw = t0 + (t1 - t0) * f, b0 + (b1 - b0) * f, w0 + (w1 - w0) * f
    v = min(1.0, max(0.0, (z - zb) / max(zt - zb, 1e-6)))
    return hw * template_half_width(NOSE_TEMPLATE, v)


def _front_cowling():
    """Fiche F2870: overhanging Spark Black shark-brow upper nose cowl (55028) w/ forward-facing
    twin headlight cutouts, razor-edged protruding matte-black lower delta beak spoiler (55028C),
    inner cockpit dash shroud + octagonal USB socket cap (14093A), welded tubular steel cowling
    sub-stay (39137) + 2x M8 head-pipe bolts, Allen shoulder screws & push-rivets."""
    asm = parts.register_assembly(
        SYSTEM, 4, "front_cowling",
        "Upper shark-brow nose cowling, delta beak spoiler, dash & sub-stay (F2870)",
        pivot=(0.0, -0.62, 0.98), explode_dir=(0, -1, 0.3), explode_dist=0.30,
    )

    # 1. Metallic Spark Black shark-brow upper nose cowling with twin raked cat-eye sockets & central V-brow
    nose = pod_poly("upper_nose_55028", NOSE_STATIONS, NOSE_TEMPLATE, samples=6)
    # Leave a 44 mm sculpted central Spark Black V-brow divider between right (x < -0.022) and left (x > +0.022) cat-eye sockets!
    cut_r = geom.prism("hl_socket_cut_r", HEADLIGHT_YZ, -0.120, 0.196)
    cut_l = geom.prism("hl_socket_cut_l", HEADLIGHT_YZ, 0.120, 0.196)
    geom.boolean_difference(nose, [cut_r, cut_l])
    _comp(asm, 1, "upper_nose_cowling",
          "Metallic Spark Black overhanging shark-brow upper cowling (55028)",
          nose, spark_black(), (0, -1, 0.3), 0.12, smooth_deg=28)

    # 2. Razor-edged origami matte-black lower delta beak spoiler (55028C) jutting to y = -0.813!
    beak = pod_poly("lower_beak_55028c", BEAK_STATIONS, BEAK_TEMPLATE, samples=5)
    _comp(asm, 2, "lower_beak_spoiler",
          "Origami matte-black lower delta beak spoiler (55028C)",
          beak, "plastic_black_textured", (0, -1, -0.25), 0.16, smooth_deg=26)

    # 3. Inner cockpit meter surround (14093E/F/G) + octagonal rubber USB accessory cap (14093A)
    dash = geom.box("inner_dash_shroud", (0.228, 0.115, 0.052), center=(0.0, -0.490, 1.052))
    geom.bevel(dash, 0.012, segments=2)
    geom.apply_modifiers(dash)
    geom.boolean_difference(dash, [
        geom.box("dash_fork_tunnel", (0.175, 0.130, 0.110), center=(0.0, -0.435, 1.040)),
    ])
    usb_cap = geom.cylinder("usb_port_cap_14093a", 0.019, 0.014, segments=8, axis="Z",
                            center=(0.098, -0.472, 1.076))
    dash_obj = geom.join([dash, usb_cap], "cockpit_inner_trim")
    _comp(asm, 3, "cockpit_inner_dash_trim",
          "Inner cockpit meter surround & octagonal USB port cap (14093E / 14093A)",
          dash_obj, "plastic_black_textured", (0, 0.5, 1), 0.10)

    # 4..6. Welded tubular steel front cowling & instrument sub-frame stay (39137) + 2x M8 head-pipe bolts
    hp_top = Vector((0.0, -0.415, 0.960))
    hp_bot = Vector((0.0, -0.405, 0.895))
    stay_pieces = [
        geom.box("stay_head_flange", (0.036, 0.045, 0.095), center=(0.0, -0.425, 0.928)),
        geom.tube("stay_spine", [(0.0, -0.435, 0.940), (0.0, -0.515, 1.015), (0.0, -0.535, 1.105)],
                  0.009, segments=12),
    ]
    for s in (-1, 1):
        stay_pieces.append(geom.tube(f"stay_upper_arm_{s}", [
            (0.0, -0.515, 1.080), (s * 0.088, -0.525, 1.132), (s * 0.115, -0.555, 1.168),
        ], 0.0075, segments=10))
        stay_pieces.append(geom.tube(f"stay_lower_arm_{s}", [
            (0.0, -0.470, 0.945), (s * 0.105, -0.545, 0.955), (s * 0.130, -0.600, 0.970),
        ], 0.0070, segments=10))
    stay_obj = geom.join(stay_pieces, "cowling_sub_stay_39137")
    _comp(asm, 4, "tubular_cowling_stay",
          "Welded tubular steel front cowling & meter sub-stay (39137)",
          stay_obj, "satin_black_frame", (0, -1, 0), 0.04)

    n = 5
    for b_i, hp_pt in enumerate((hp_top, hp_bot), start=1):
        hb = hw_lib.place(hw_lib.hex_bolt(f"stay_hp_bolt_{b_i}", 0.008, 0.052, flange=True),
                          hp_pt + Vector((-0.020, -0.010, 0)), (-1, 0, 0))
        hn = hw_lib.place(hw_lib.nut(f"stay_hp_nut_{b_i}", 0.008, flange=True, lock=True),
                          hp_pt + Vector((0.020, -0.010, 0)), (1, 0, 0))
        _comp(asm, n, f"headpipe_stay_bolt_{b_i}",
              f"Cowling stay head-pipe M8x52 flange bolt & locknut #{b_i} (92154G / 92015)",
              geom.join([hb, hn], f"stay_hp_bn_{b_i}"), "zinc_steel", (-1, 0, 0), 0.09, torque_nm=25)
        n += 1

    # 7..10. 4x Inner cockpit & upper brow M5 black-oxide button-Allen shoulder screws
    for sc_i, (sx, sy, sz) in enumerate((
        (-0.132, -0.468, 1.112), (0.132, -0.468, 1.112),
        (-0.112, -0.555, 1.125), (0.112, -0.555, 1.125),
    ), start=1):
        fs = _fairing_screw(f"cowl_allen_{sc_i}", (sx, sy, sz), (0, 0.35, 1))
        _comp(asm, n, f"dash_shoulder_screw_{sc_i}",
              f"Cockpit trim black-oxide Allen shoulder screw M5x16 #{sc_i} (92154A)",
              fs, "black_oxide", (0, 0.35, 1), 0.16)
        n += 1

    # 11..14. 4x Nylon push-rivets (92039) fastening lower beak spoiler & inner trim
    for rv_i, (rx, ry, rz) in enumerate((
        (-0.100, -0.495, 1.074), (0.100, -0.495, 1.074),
        (-0.082, -0.665, 0.818), (0.082, -0.665, 0.818),
    ), start=1):
        r_dir = (0, 0.3, 1) if rv_i <= 2 else (0, -0.2, -1)
        rv = _push_rivet(f"cowl_rivet_{rv_i}", (rx, ry, rz), r_dir)
        _comp(asm, n, f"cowling_push_rivet_{rv_i}",
              f"Front cowling 6 mm nylon push-rivet #{rv_i} (92039)",
              rv, "plastic_black_textured", r_dir, 0.18)
        n += 1


# ---------------------------------------------------------------- F2870: 4-position adjustable windscreen


def _windscreen():
    """Fiche F2870 + kaw_crop_windscreen_2027.png: sculpted 4 mm clear-tinted polycarbonate windscreen,
    left & right 4-position (80 mm travel) sliding rail brackets (39137A/B), release latch & knob,
    4x M5 black-oxide button Allen screen screws + nylon washers, 4x rubber well-nuts, 4x M6 track bolts."""
    bottom = Vector((0.0, -0.692, 1.032))
    top = Vector((0.0, -0.525, 1.338))
    up = (top - bottom).normalized()
    fwd = Vector((0.0, -up.z, up.y)).normalized()
    height = (top - bottom).length

    asm = parts.register_assembly(
        SYSTEM, 5, "windscreen",
        "4-position height-adjustable windscreen & sliding rail mechanism (F2870)",
        pivot=tuple((bottom + top) / 2), explode_dir=(0, -0.4, 1), explode_dist=0.25,
        spec="Height-adjustable (four positions, 80 mm range)",
    )

    rows, cols = 16, 18
    verts, faces = [], []
    for j in range(rows + 1):
        v = j / rows
        waist = 0.145 + 0.016 * math.sin(math.pi * min(1.0, v * 1.15)) - 0.032 * (v ** 1.6)
        round_ = 0.032 * max(0.0, (v - 0.80) / 0.20)
        v_notch = 0.016 * max(0.0, 1.0 - v * 4.5)
        for i in range(cols + 1):
            u = -1 + 2 * i / cols
            x = u * (waist - round_ * (abs(u) ** 5))
            sag = 0.042 * u * u - 0.008 * max(0.0, v - 0.78)
            z_local = v * height + v_notch * abs(u)
            p = bottom + up * z_local - fwd * sag + Vector((x, 0, 0))
            verts.append(tuple(p))
    for j in range(rows):
        for i in range(cols):
            a = j * (cols + 1) + i
            faces.append((a, a + 1, a + cols + 2, a + cols + 1))
    def _screen_pt(sx, v_frac):
        u = sx / 0.148
        sag = 0.042 * u * u
        return bottom + up * (v_frac * height) - fwd * sag + Vector((sx, 0, 0))

    mount_uv = [(-0.084, 0.22), (0.084, 0.22), (-0.084, 0.44), (0.084, 0.44)]
    screen = geom.mesh_object("windscreen_39154", verts, faces)
    mod = screen.modifiers.new("Thickness", "SOLIDIFY")
    mod.thickness = 0.0038
    geom.apply_modifiers(screen)
    geom.boolean_difference(screen, [
        geom.cylinder_between(f"ws_mhole_{m_i}", _screen_pt(sx, vf) - fwd * 0.014,
                              _screen_pt(sx, vf) + fwd * 0.014, 0.0028, segments=18)
        for m_i, (sx, vf) in enumerate(mount_uv, start=1)
    ])
    _comp(asm, 1, "polycarbonate_screen",
          "Contoured 4 mm optical polycarbonate windscreen (39154)",
          screen, "glass_clear", tuple(fwd), 0.12, smooth_deg=60)

    n = 2
    for s, side, pno in ((-1, "right", "39137A"), (1, "left", "39137B")):
        p_lo = _screen_pt(s * 0.084, 0.18) - fwd * 0.012
        p_hi = _screen_pt(s * 0.084, 0.48) - fwd * 0.012
        rail_c = (p_lo + p_hi) * 0.5
        rail = geom.join([
            geom.cylinder_between(f"ws_rail_outer_{side}", p_lo - up * 0.018, p_hi + up * 0.018, 0.0085, segments=8),
            geom.cylinder_between(f"ws_rail_guide_{side}", p_lo - fwd * 0.015, p_hi - fwd * 0.015, 0.0055, segments=10),
            geom.box(f"ws_shroud_{side}", (0.022, 0.044, 0.076), center=tuple(rail_c - fwd * 0.012)),
        ], f"ws_track_{side}")
        _comp(asm, n, f"sliding_track_{side}",
              f"4-position 80 mm windscreen sliding rail carrier, {side} ({pno})",
              rail, "plastic_black_textured", (s * 0.3, 0, 1), 0.05)
        n += 1

    latch_c = _screen_pt(0.086, 0.40) - fwd * 0.026
    latch = geom.join([
        hw_lib.place(hw_lib.dowel_pin("ws_latch_pin", 0.008, 0.030, hollow=False), latch_c, (1, 0, 0)),
        hw_lib.place(hw_lib.coil_spring("ws_latch_spr", 0.013, 0.0018, 0.022, 6), latch_c, (1, 0, 0)),
        geom.cylinder("ws_release_knob", 0.013, 0.011, segments=18, axis="X",
                      center=tuple(latch_c + Vector((0.030, 0, 0)))),
    ], "ws_release_latch")
    _comp(asm, n, "height_release_latch",
          "4-position windscreen spring detent latch & release knob (54010 / 32085)",
          latch, "plastic_black_textured", (1, 0, 0), 0.09)
    n += 1

    for m_i, (sx, vf) in enumerate(mount_uv, start=1):
        mp = _screen_pt(sx, vf)
        scr = _fairing_screw(f"ws_allen_{m_i}", mp + fwd * 0.0022, fwd, d=0.005, length=0.018)
        _comp(asm, n, f"screen_allen_screw_{m_i}",
              f"Windscreen button-Allen screw M5x18 & nylon washer #{m_i} (92154D / 92200)",
              scr, "black_oxide", tuple(fwd), 0.20, torque_nm=0.8)
        n += 1

        wn = _well_nut(f"ws_wellnut_{m_i}", mp - fwd * 0.0022, fwd, d=0.005)
        _comp(asm, n, f"screen_well_nut_{m_i}",
              f"Windscreen brass/EPDM expanding well-nut M5 #{m_i} (92015A)",
              wn, "rubber", tuple(-fwd), 0.04)
        n += 1

    for t_i, (sx, vf) in enumerate(mount_uv, start=1):
        s_sign = -1 if sx < 0 else 1
        tp = _screen_pt(sx, vf) - fwd * 0.025 + Vector((s_sign * 0.012, 0, 0))
        tb = _fairing_screw(f"ws_track_bolt_{t_i}", tp, (s_sign, 0, 0), d=0.006, length=0.016)
        _comp(asm, n, f"track_mount_bolt_{t_i}",
              f"Sliding rail stay bolt M6x16 & collar #{t_i} (92154F / 92152B)",
              tb, "black_oxide", (s_sign, 0, 0), 0.11, torque_nm=8)
        n += 1


# ---------------------------------------------------------------- F2710: forward-facing twin-LED headlights


def _headlights():
    """Fiche F2710 + kaw_crop_headlight_2027.png: forward-and-outward facing faceted chrome
    multi-reflector bowls visible inside the overhanging shark-brow nose sockets (y = -0.61..-0.78,
    z = 0.86..1.01), recessed LED emitter chips, rear heatsink housing, contoured clear polycarbonate
    lenses, beam aiming adjusters, and 4x grommeted mounts."""
    asm = parts.register_assembly(
        SYSTEM, 6, "headlights",
        "Twin recessed multi-reflector LED headlight assembly (23004)",
        pivot=(0.0, -0.695, 0.935), explode_dir=(0, -1, 0), explode_dist=0.20,
    )

    h_box = geom.box("hl_rear_housing", (0.185, 0.075, 0.078),
                     center=(0.0, -0.630, 0.940))
    geom.bevel(h_box, 0.010, segments=2)
    geom.apply_modifiers(h_box)
    fins = [h_box]
    for f_i in range(-3, 4):
        fins.append(geom.box(f"hl_heatsink_fin_{f_i}", (0.004, 0.028, 0.072),
                             center=(f_i * 0.028, -0.582, 0.945)))

    # Twin raked cat-eye faceted chrome multi-reflector prisms + dark inner bezel masks + slanted DRL blades
    refl_pieces = []
    led_pieces = []
    for s, side in ((-1, "right"), (1, "left")):
        mask = geom.box(f"hl_cat_mask_{side}", (0.092, 0.048, 0.034))
        geom.transform(mask, rotation_deg=(12.0, -s * 8.0, -s * 24.0),
                       location=(s * 0.080, -0.676, 0.946))
        fins.append(mask)
        # Sleek low-profile hexagonal cat-eye low/high-beam reflector prisms
        for f_idx, (cx_abs, cy, cz, rx_cup, rz_cup) in enumerate((
            (0.100, -0.668, 0.956, 0.030, 0.019),
            (0.056, -0.722, 0.928, 0.027, 0.017),
        )):
            cx = s * cx_abs
            cup = geom.revolve(f"hl_refl_{side}_{f_idx}", [
                (0.0, 0.020), (0.008, 0.018), (rx_cup * 0.88, 0.004),
                (rx_cup, -0.014), (rx_cup * 0.90, -0.014), (0.007, 0.014), (0.0, 0.016),
            ], segments=6, axis="Y", closed_profile=True)
            for v in cup.data.vertices:
                v.co.z *= (rz_cup / rx_cup)
            cup.data.update()
            geom.transform(cup, rotation_deg=(-6.0, s * 12.0, -s * 26.0), location=(cx, cy, cz))
            refl_pieces.append(cup)

            chip = geom.box(f"hl_led_chip_{side}_{f_idx}", (0.018, 0.010, 0.003),
                            center=(cx, cy - 0.004, cz + 0.011))
            led_pieces.append(chip)

        # Crisp raked lower cat-eye LED DRL light-blade sweeping upward & outward
        drl = geom.box(f"hl_drl_{side}", (0.096, 0.018, 0.0045))
        geom.transform(drl, rotation_deg=(12.0, s * 18.0, -s * 28.0),
                       location=(s * 0.078, -0.706, 0.914))
        led_pieces.append(drl)

    housing = geom.join(fins, "headlight_housing_23004")
    _comp(asm, 1, "headlight_rear_housing",
          "Moulded rear LED headlight housing, cat-eye mask & die-cast heatsinks (23004)",
          housing, "plastic_black_textured", (0, 1, 0), 0.06)

    _comp(asm, 2, "multi_reflector_bowls",
          "Twin faceted vacuum-metallized chrome LED reflector chambers",
          geom.join(refl_pieces, "hl_reflectors"), "chrome", (0, -1, 0), 0.05, smooth_deg=20)

    _comp(asm, 3, "led_emitter_modules",
          "Recessed low/high-beam & position LED emitter modules",
          geom.join(led_pieces, "hl_led_chips"),
          materials.led("headlight_emitter", "#eef5ff", 3.5), (0, -1, 0), 0.04)

    def _hl_lens_x(y, z):
        # Sweeps smoothly from wide cheek (x=0.142 at y=-0.61) to narrow shark tip (x=0.032 at y=-0.78)
        t = min(1.0, max(0.0, (-0.60 - y) / 0.185))
        return 0.144 * (1.0 - 0.76 * (t ** 1.15))

    lens_r = panel("hl_lens_right", yz_px(HEADLIGHT_YZ), _hl_lens_x,
                   thickness=0.0032, resolution=0.006, side=-1)
    lens_l = mirror_x(lens_r, "hl_lens_left")
    _comp(asm, 4, "outer_clear_lens_right",
          "Right flush hard-coated polycarbonate headlight lens",
          lens_r, "lens_clear", (-0.3, -1, 0), 0.14, smooth_deg=50)
    _comp(asm, 5, "outer_clear_lens_left",
          "Left flush hard-coated polycarbonate headlight lens",
          lens_l, "lens_clear", (0.3, -1, 0), 0.14, smooth_deg=50)

    n = 6
    for s, side in ((-1, "right"), (1, "left")):
        ap = (s * 0.088, -0.582, 0.932)
        adj = geom.join([
            hw_lib.place(hw_lib.washer(f"hl_crown_{side}", 0.008, 0.020, 0.0025), ap, (0, 1, 0)),
            hw_lib.place(hw_lib.hex_bolt(f"hl_aim_bolt_{side}", 0.006, 0.024, flange=True),
                         Vector(ap) + Vector((0, 0.003, 0)), (0, 1, 0)),
        ], f"hl_aim_{side}")
        _comp(asm, n, f"beam_aiming_adjuster_{side}",
              f"Headlight vertical/horizontal beam aiming bolt, {side}",
              adj, "zinc_steel", (0, 1, 0), 0.11)
        n += 1

    for m_i, (mx, my, mz) in enumerate((
        (-0.112, -0.605, 0.995), (0.112, -0.605, 0.995),
        (-0.098, -0.615, 0.888), (0.098, -0.615, 0.888),
    ), start=1):
        grom = hw_lib.place(hw_lib.bush(f"hl_grom_{m_i}", 0.0065, 0.018, 0.010), (mx, my, mz), (0, 1, 0))
        mb = hw_lib.place(hw_lib.hex_bolt(f"hl_mbolt_{m_i}", 0.006, 0.020, flange=True),
                          (mx, my + 0.008, mz), (0, 1, 0))
        _comp(asm, n, f"isolation_mount_bolt_{m_i}",
              f"Headlight rubber grommet (92071) & M6 flange bolt #{m_i} (130)",
              geom.join([grom, mb], f"hl_mnt_{m_i}"), "zinc_steel", (0, 1, 0), 0.14)
        n += 1


# ---------------------------------------------------------------- F2171: front fender (FRONT_UNSPRUNG)


def _front_fender():
    """Fiche F2171: Candy Lime Green front crown + matte-black rear mudguard apron (35038),
    4x shouldered M6 Allen bolts & stepped collars, 2x amber fork reflectors, and 2x hose guides."""
    axle = Vector(refs.FRONT_AXLE)
    r_tyre = refs.FRONT_TYRE[3]
    r = r_tyre + 0.024
    hw = 0.072

    asm = parts.register_assembly(
        SYSTEM, 7, "front_fender",
        "Two-piece front mudguard, shoulder bolts & hose guides (F2171)",
        pivot=tuple(axle), explode_dir=(0, -0.3, 1), explode_dist=0.20,
        note="Mounted to the Showa fork lowers (FRONT_UNSPRUNG)",
    )

    outer = [(r - 0.022, -hw), (r - 0.006, -hw - 0.004), (r + 0.006, -hw + 0.012),
             (r + 0.012, 0.0), (r + 0.006, hw - 0.012), (r - 0.006, hw + 0.004), (r - 0.022, hw)]
    inner = [(rr - 0.0035, a * 0.95) for rr, a in reversed(outer)]

    crown = geom.revolve("fender_crown_35038", outer + inner, segments=32, axis="X",
                         angle=math.radians(62), start=math.radians(58), closed_profile=True)
    geom.transform(crown, location=tuple(axle))
    legs = [crown]
    for s in (-1, 1):
        skirt = geom.box(f"fender_skirt_{s}", (0.004, 0.056, 0.125),
                         center=(s * 0.094, axle.y - 0.012, axle.z + 0.235))
        geom.bevel(skirt, 0.006, segments=2)
        geom.apply_modifiers(skirt)
        legs.append(skirt)
    _comp(asm, 1, "painted_fender_crown",
          "Candy Lime Green front fender crown & fork guards (35038)",
          geom.join(legs, "fender_painted"), lime_green(), (0, -0.3, 1), 0.08, smooth_deg=50)

    apron = geom.revolve("fender_rear_apron", outer + inner, segments=24, axis="X",
                         angle=math.radians(32), start=math.radians(28), closed_profile=True)
    geom.transform(apron, location=tuple(axle))
    _comp(asm, 2, "rear_splash_apron",
          "Textured matte-black rear mudguard extension (35038A)",
          apron, "plastic_black_textured", (0, 0.6, 0.5), 0.11, smooth_deg=50)

    n = 3
    for s, side in ((-1, "right"), (1, "left")):
        for b_i, (dy, dz) in enumerate(((-0.024, 0.255), (0.014, 0.195)), start=1):
            bp = (s * 0.098, axle.y + dy, axle.z + dz)
            fb = _fairing_screw(f"fender_bolt_{side}_{b_i}", bp, (s, 0, 0), d=0.006, length=0.018)
            _comp(asm, n, f"fork_mount_bolt_{side}_{b_i}",
                  f"Front fender shouldered Allen bolt M6x18 #{b_i}, {side} (92154)",
                  fb, "zinc_steel", (s, 0, 0), 0.12, torque_nm=8)
            n += 1

    for s, side in ((-1, "right"), (1, "left")):
        gp = Vector((s * 0.088, axle.y + 0.036, axle.z + 0.245))
        loop = geom.tube(f"hose_guide_{side}", [
            tuple(gp), tuple(gp + Vector((s * 0.018, 0.012, 0.010))),
            tuple(gp + Vector((s * 0.022, 0.024, -0.004))), tuple(gp + Vector((s * 0.008, 0.020, -0.012))),
        ], 0.0022, segments=8)
        riv = _push_rivet(f"fender_riv_{side}", gp + Vector((s * 0.008, 0, 0)), (s, 0, 0))
        _comp(asm, n, f"brake_hose_guide_{side}",
              f"Brake hose & ABS lead guide loop + push-rivet, {side} (92173 / 92039)",
              geom.join([loop, riv], f"fender_guide_{side}"), "satin_black_frame", (s, 0.3, 0), 0.14)
        n += 1

        # Round amber fork-leg side reflex reflector (28012A, visible in all 2027 studio side & 3/4 views)
        rf_p = Vector((s * 0.097, axle.y - 0.016, axle.z + 0.198))
        refl = geom.join([
            geom.material(geom.cylinder(f"fork_refl_base_{side}", 0.0215, 0.003, segments=24, axis="X",
                                        center=tuple(rf_p)), materials.get("plastic_black_textured")),
            geom.material(geom.cylinder(f"fork_refl_lens_{side}", 0.020, 0.0035, segments=24, axis="X",
                                        center=tuple(rf_p + Vector((s * 0.0025, 0, 0)))), materials.get("lens_amber")),
        ], f"fork_reflector_{side}")
        _comp(asm, n, f"fork_side_reflector_{side}",
              f"Front fork amber side reflex reflector, {side} (28012A)",
              refl, None, (s, 0, 0), 0.15)
        n += 1


# ---------------------------------------------------------------- F2510, F2610, F2612: seat, side covers & sleek tail


def _seat():
    asm = parts.register_assembly(
        SYSTEM, 8, "seat",
        "Stepped rider & passenger saddle, base pan & latch assembly (F2510)",
        pivot=(0.0, 0.40, 0.85), explode_dir=(0, 0, 1), explode_dist=0.30,
        seat_height_mm=refs.DATA["dimensions_mm"]["seat_height"],
    )

    stations = [
        (0.115, 0.905, 0.822, 0.070), (0.196, 0.870, 0.758, 0.130),
        (0.269, 0.854, 0.752, 0.155), (0.342, 0.856, 0.752, 0.155),
        (0.416, 0.861, 0.758, 0.150), (0.489, 0.881, 0.772, 0.140),
        (0.525, 0.910, 0.812, 0.135), (0.553, 0.960, 0.890, 0.130),
        (0.580, 0.997, 0.930, 0.128), (0.654, 1.004, 0.935, 0.124),
        (0.745, 1.011, 0.940, 0.115), (0.837, 1.024, 0.950, 0.100),
        (0.900, 1.015, 0.962, 0.075),
    ]
    cover = _finish(pod("seat_cover_53066", stations, around=44, e_top=3.2, e_bottom=5.5, samples=4),
                    angle=50, subsurf=1)
    _comp(asm, 1, "sculpted_seat_cushion",
          "Dual-density stepped vinyl saddle cushion (53066)",
          cover, "seat_vinyl", (0, 0, 1), 0.04, smooth_deg=50)

    pan_st = [(y, zb + 0.014, zb - 0.008, hw * 0.94) for y, zt, zb, hw in stations[1:-1]]
    pan = _finish(pod("seat_base_pan", pan_st, around=32, e_top=4.0, e_bottom=4.5, samples=3),
                  angle=40, subsurf=0)
    _comp(asm, 2, "polypropylene_base_pan",
          "Injection-moulded PP seat base pan & front tank hook",
          pan, "plastic_black_textured", (0, 0, -1), 0.03)

    n = 3
    for b_i, (bx, by, bz) in enumerate((
        (-0.085, 0.285, 0.742), (0.085, 0.285, 0.742),
        (-0.075, 0.640, 0.924), (0.075, 0.640, 0.924),
    ), start=1):
        pad = geom.box(f"seat_bumper_{b_i}", (0.024, 0.036, 0.016), center=(bx, by, bz))
        _comp(asm, n, f"rubber_support_pad_{b_i}",
              f"Seat pan load-bearing rubber damper pad #{b_i} (92161)",
              pad, "rubber", (0, 0, -1), 0.08)
        n += 1

    st_c = Vector((0.0, 0.765, 0.930))
    striker = geom.join([
        geom.box("seat_latch_plate", (0.048, 0.028, 0.003), center=tuple(st_c)),
        geom.tube("seat_latch_loop", [
            (-0.012, 0.765, 0.929), (-0.012, 0.765, 0.908),
            (0.012, 0.765, 0.908), (0.012, 0.765, 0.929),
        ], 0.003, segments=8),
    ], "seat_latch_striker")
    _comp(asm, n, "key_lock_striker_loop", "Stamped steel seat lock striker U-loop (53003)",
          striker, "zinc_steel", (0, 0, -1), 0.10)
    n += 1

    for b_i, bx in enumerate((-0.017, 0.017), start=1):
        sb = hw_lib.place(hw_lib.hex_bolt(f"seat_str_bolt_{b_i}", 0.006, 0.014, flange=True),
                          st_c + Vector((bx, 0, -0.002)), (0, 0, -1))
        _comp(asm, n, f"striker_bolt_{b_i}", f"Seat striker flange bolt M6x14 #{b_i}",
              sb, "zinc_steel", (0, 0, -1), 0.14, torque_nm=9)
        n += 1


def _side_covers():
    asm = parts.register_assembly(
        SYSTEM, 9, "side_covers",
        "Under-seat frame side covers, grommets & fasteners (F2610)",
        pivot=(0.0, 0.30, 0.68), explode_dir=(0, 0, -0.2), explode_dist=0.15,
    )

    # Full sculpted under-seat frame side covers closing the tank-to-subframe triangle (2027 F2610)
    outline_yz = [
        (0.042, 0.805), (0.098, 0.695), (0.175, 0.628), (0.315, 0.642),
        (0.465, 0.720), (0.565, 0.805), (0.548, 0.862), (0.488, 0.802),
        (0.385, 0.768), (0.245, 0.764), (0.145, 0.798), (0.082, 0.832),
    ]
    right = panel("side_cover_right", yz_px(outline_yz),
                  lambda y, z: 0.142 - 0.022 * max(0.0, y - 0.34) - 0.018 * max(0.0, 0.69 - z),
                  thickness=0.0032, resolution=0.008, side=-1)
    left = mirror_x(right, "side_cover_left")
    _comp(asm, 1, "side_cover_right", "Right under-seat frame side cover (36001)",
          right, "plastic_black_textured", (-1, 0, 0), 0.10, smooth_deg=45)
    _comp(asm, 2, "side_cover_left", "Left under-seat frame side cover (36001B)",
          left, "plastic_black_textured", (1, 0, 0), 0.10, smooth_deg=45)

    n = 3
    for s, side in ((-1, "right"), (1, "left")):
        for g_i, (gy, gz) in enumerate(((0.125, 0.758), (0.435, 0.755)), start=1):
            gx = s * 0.136
            gr = hw_lib.place(hw_lib.bush(f"sc_grom_{side}_{g_i}", 0.007, 0.017, 0.008),
                              (gx, gy, gz), (s, 0, 0))
            _comp(asm, n, f"locator_grommet_{side}_{g_i}",
                  f"Side cover rubber pin grommet #{g_i}, {side} (92160)",
                  gr, "rubber", (-s, 0, 0), 0.04)
            n += 1

        bp = (s * 0.141, 0.255, 0.712)
        cb = _fairing_screw(f"sc_bolt_{side}", bp, (s, 0, 0), d=0.006, length=0.016)
        _comp(asm, n, f"cover_mount_bolt_{side}",
              f"Side cover M6x16 bolt & stepped collar, {side} (130 / 92152)",
              cb, "black_oxide", (s, 0, 0), 0.16, torque_nm=7)
        n += 1


def _tail_cowl():
    """Fiche F2612: sleek 50 mm-tall upswept Candy Lime Green left & right tail cowls (36041, 36041B)
    tucked between the pillion seat and black grab rails (measured from 2027 studio elevation),
    Metallic Spark Black top bridge cap (36041A), M6 bolts & nylon push-rivets."""
    asm = parts.register_assembly(
        SYSTEM, 10, "tail_cowl",
        "Sleek upswept three-piece painted tail cowl & fasteners (F2612)",
        pivot=(0.0, 0.70, 0.90), explode_dir=(0, 1, 0.4), explode_dist=0.25,
    )

    spear_yz = [
        (0.480, 0.768), (0.520, 0.842), (0.605, 0.916), (0.735, 0.962),
        (0.865, 0.994), (0.835, 0.940), (0.715, 0.882), (0.585, 0.818), (0.525, 0.758),
    ]
    right = panel("tail_cowl_r_36041", yz_px(spear_yz),
                  lambda y, z: max(0.048, 0.132 - 0.175 * max(0.0, y - 0.55)),
                  thickness=0.0032, resolution=0.007, side=-1)
    left = mirror_x(right, "tail_cowl_l_36041b")
    _comp(asm, 1, "tail_cowl_right", "Candy Lime Green upswept right tail cowl (36041)",
          right, lime_green(), (-1, 0.3, 0.2), 0.10, smooth_deg=48)
    _comp(asm, 2, "tail_cowl_left", "Candy Lime Green upswept left tail cowl (36041B)",
          left, lime_green(), (1, 0.3, 0.2), 0.10, smooth_deg=48)

    # Matte-black lower tail subframe enclosure fairings (36041C/D) eliminating open under-pillion gaps
    undertail_yz = [
        (0.475, 0.742), (0.538, 0.822), (0.708, 0.892), (0.858, 0.952),
        (0.882, 0.935), (0.765, 0.868), (0.618, 0.785), (0.520, 0.722),
    ]
    ut_r = panel("tail_lower_r_36041c", yz_px(undertail_yz),
                 lambda y, z: max(0.042, 0.126 - 0.175 * max(0.0, y - 0.54)),
                 thickness=0.0032, resolution=0.008, side=-1)
    ut_l = mirror_x(ut_r, "tail_lower_l_36041d")

    bridge_st = [
        (0.790, 1.000, 0.964, 0.082),
        (0.855, 1.010, 0.976, 0.068),
        (0.908, 1.012, 0.984, 0.048),
    ]
    bridge = _finish(pod("tail_bridge_36041a", bridge_st, around=32, e_top=3.0, e_bottom=3.0),
                     angle=45, subsurf=1)
    _comp(asm, 3, "tail_center_bridge", "Metallic Spark Black upper tail centre cap (36041A)",
          bridge, spark_black(), (0, 0.4, 1), 0.12, smooth_deg=45)

    n = 4
    _comp(asm, n, "lower_tail_enclosure_right", "Right matte-black lower tail subframe cover (36041C)",
          ut_r, "plastic_black_textured", (-1, 0.2, -0.3), 0.08, smooth_deg=45)
    n += 1
    _comp(asm, n, "lower_tail_enclosure_left", "Left matte-black lower tail subframe cover (36041D)",
          ut_l, "plastic_black_textured", (1, 0.2, -0.3), 0.08, smooth_deg=45)
    n += 1
    for b_i, (bx, by, bz) in enumerate((
        (-0.114, 0.585, 0.865),
        (0.114, 0.585, 0.865),
        (0.0, 0.845, 1.011),
    ), start=1):
        b_dir = (-1 if bx < 0 else (1 if bx > 0 else 0), 0, 1 if bx == 0 else 0.2)
        tb = _fairing_screw(f"tail_bolt_{b_i}", (bx, by, bz), b_dir, d=0.006, length=0.016)
        _comp(asm, n, f"tail_mount_bolt_{b_i}", f"Tail cowl M6x16 bolt & washer #{b_i} (130 / 92200)",
              tb, "zinc_steel", b_dir, 0.16, torque_nm=7)
        n += 1

    for rv_i, s_x in enumerate((-1, 1), start=1):
        rp = (s_x * 0.068, 0.760, 0.915)
        rv = _push_rivet(f"tail_rivet_{rv_i}", rp, (0, 0.2, -1))
        _comp(asm, n, f"underside_push_rivet_{rv_i}", f"Tail cowl underside nylon push-rivet #{rv_i} (92039)",
              rv, "plastic_black_textured", (0, 0.2, -1), 0.14)
        n += 1


# ---------------------------------------------------------------- F2720, F2172, F2872, F2730


def _tail_light():
    asm = parts.register_assembly(
        SYSTEM, 11, "tail_light",
        "Multi-LED tail & brake light assembly (23025)",
        pivot=(0.0, px_y(225), 0.975), explode_dir=(0, 1, 0), explode_dist=0.15,
    )

    h_st = [(px_y(255), 0.996, 0.946, 0.068), (px_y(232), 0.998, 0.948, 0.060)]
    housing = _finish(pod("tl_housing", h_st, around=28, e_top=3.0, e_bottom=3.0), angle=40, subsurf=0)
    _comp(asm, 1, "taillight_housing", "Moulded ABS rear tail-light housing (23025)",
          housing, "plastic_black_textured", (0, -1, 0), 0.04)

    leds = []
    for lx in (-0.036, -0.018, 0.0, 0.018, 0.036):
        leds.append(geom.cylinder(f"tl_led_{lx:.3f}", 0.006, 0.008, segments=14, axis="Y",
                                  center=(lx, px_y(226), 0.974)))
    _comp(asm, 2, "led_emitter_board", "12-diode high-intensity red LED brake/tail PCB",
          geom.join(leds, "tl_led_array"), materials.led("tail_emitter", "#ff1a1a", 4.5), (0, 1, 0), 0.05)

    l_st = [(px_y(236), 1.000, 0.948, 0.066), (px_y(222), 1.004, 0.950, 0.058),
            (px_y(208), 0.998, 0.958, 0.038)]
    lens = _finish(pod("tl_red_lens", l_st, around=32, e_top=3.0, e_bottom=3.0), angle=45, subsurf=1)
    _comp(asm, 3, "outer_red_lens", "Contoured red PMMA tail-light outer lens (23025)",
          lens, "lens_red", (0, 1, 0), 0.11, smooth_deg=50)

    n = 4
    for b_i, bx in enumerate((-0.038, 0.038), start=1):
        bp = (bx, px_y(248), 0.998)
        gr = hw_lib.place(hw_lib.bush(f"tl_grom_{b_i}", 0.0065, 0.016, 0.009), bp, (0, 0, 1))
        mb = hw_lib.place(hw_lib.hex_bolt(f"tl_bolt_{b_i}", 0.006, 0.022, flange=True),
                          (bx, px_y(248), 1.008), (0, 0, 1))
        _comp(asm, n, f"grommet_mount_bolt_{b_i}",
              f"Tail-light grommet (92161B), collar & M6 bolt #{b_i} (92154)",
              geom.join([gr, mb], f"tl_mnt_{b_i}"), "zinc_steel", (0, 0, 1), 0.12)
        n += 1


def _rear_fender():
    asm = parts.register_assembly(
        SYSTEM, 12, "rear_fender",
        "Under-tail fender, trussed licence-plate hanger & plate lamp (F2172)",
        pivot=(0.0, px_y(240), px_z(460)), explode_dir=(0, 1, -0.3), explode_dist=0.20,
    )

    # Moulded undertray + curved forward wheel-arch splash shield behind rear shock (35023A)
    tray_main = geom.box("rear_undertray_35023a", (0.195, 0.350, 0.032),
                         center=(0.0, 0.705, 0.905))
    geom.bevel(tray_main, 0.010, segments=2)
    geom.apply_modifiers(tray_main)
    arch_apron = geom.box("rear_wheel_arch_shield", (0.178, 0.012, 0.245))
    geom.transform(arch_apron, rotation_deg=(-36, 0, 0), location=(0.0, 0.485, 0.745))
    tray = geom.join([tray_main, arch_apron], "undertail_and_wheel_arch_35023a")
    _comp(asm, 1, "undertail_inner_fender",
          "Moulded PP under-tail inner mudguard, wheel-arch shield & ECU tray (35023A)",
          tray, "plastic_black_textured", (0, 0, -1), 0.04)

    n = 2
    hanger_yz = [
        (0.785, 0.935), (0.945, 0.875), (1.055, 0.802), (1.125, 0.635),
        (1.095, 0.625), (1.015, 0.752), (0.835, 0.855), (0.775, 0.888),
    ]
    truss_cut = [(0.855, 0.892), (0.985, 0.825), (0.975, 0.795), (0.850, 0.868)]
    blade_r = panel("rf_blade_right", yz_px(hanger_yz),
                    lambda y, z: max(0.022, 0.062 - 0.11 * max(0.0, y - 0.78)),
                    thickness=0.008, resolution=0.008, side=-1)
    geom.boolean_difference(blade_r, [geom.prism("rf_truss_win_r", truss_cut, -0.055, 0.095)])
    blade_l = mirror_x(blade_r, "rf_blade_left")
    for s, side, pno, spar in ((-1, "right", "35019", blade_r), (1, "left", "35019A", blade_l)):
        _comp(asm, n, f"hanger_spar_{side}",
              f"Sculpted trussed rear fender hanger blade, {side} ({pno})",
              spar, "plastic_black_textured", (s, 0.3, -0.2), 0.08, smooth_deg=38)
        n += 1

    brkt = geom.box("plate_bracket_11057", (0.176, 0.005, 0.095))
    geom.transform(brkt, rotation_deg=(24, 0, 0), location=(0.0, 1.078, 0.715))
    _comp(asm, n, "licence_plate_bracket", "Stamped steel licence-plate cross bracket (11057)",
          brkt, "satin_black_frame", (0, 1, -0.2), 0.12)
    n += 1

    lp_c = Vector((0.0, 1.035, 0.805))
    lamp = geom.box("plate_lamp_23016", (0.048, 0.036, 0.024), center=tuple(lp_c))
    geom.bevel(lamp, 0.005, segments=2)
    geom.apply_modifiers(lamp)
    _comp(asm, n, "licence_plate_lamp", "LED licence-plate illuminator lamp (23016)",
          lamp, "plastic_black_textured", (0, 1, 0.3), 0.14)
    n += 1

    ref_c = Vector((0.0, 1.125, 0.625))
    refl = geom.box("rear_cat_eye_refl", (0.076, 0.008, 0.024), center=tuple(ref_c))
    r_nut = hw_lib.place(hw_lib.nut("refl_m5_nut", 0.005, flange=True),
                         ref_c - Vector((0, 0.005, 0)), (0, -1, 0))
    _comp(asm, n, "rear_reflex_reflector", "Rear red reflex reflector & M5 locknut (28012)",
          geom.join([refl, r_nut], "rear_reflector"), "lens_red", (0, 1, -0.3), 0.16)
    n += 1

    for b_i, (bx, by) in enumerate((
        (-0.044, 0.815), (0.044, 0.815),
        (-0.044, 0.855), (0.044, 0.855),
    ), start=1):
        bp = (bx, by, 0.910)
        fb = hw_lib.place(hw_lib.hex_bolt(f"rf_sub_bolt_{b_i}", 0.006, 0.018, flange=True), bp, (0, 0, 1))
        _comp(asm, n, f"subframe_mount_bolt_{b_i}",
              f"Rear fender subframe flange bolt M6x18 #{b_i} (92154A)",
              fb, "zinc_steel", (0, 0, 1), 0.12, torque_nm=9)
        n += 1

    for sc_i, (sy, sz) in enumerate(((1.030, 0.780), (1.085, 0.690)), start=1):
        sp = (0.028, sy, sz)
        cs = hw_lib.place(hw_lib.jis_screw(f"rf_clamp_scr_{sc_i}", 0.005, 0.016), sp, (1, 0, 0))
        _comp(asm, n, f"spar_clamping_screw_{sc_i}",
              f"Rear hanger split-spar JIS screw M5x16 #{sc_i} (92009B)",
              cs, "black_oxide", (1, 0, 0), 0.14)
        n += 1


def _lower_cowl():
    """Fiche F2872: sculpted angular 2-piece matte-black engine belly pan (55028A left, 55028 right),
    stamped steel engine-cover mounting brackets, and 4x M6 button-Allen shoulder screws & collars."""
    asm = parts.register_assembly(
        SYSTEM, 13, "lower_cowl",
        "Two-piece lower engine belly pan, brackets & shoulder bolts (F2872)",
        pivot=(0.0, -0.14, 0.28), explode_dir=(0, -0.3, -1), explode_dist=0.20,
    )

    # Angular multi-vented 2027 belly-pan profile leaving the Starburst clutch cover exposed above z = 0.34!
    outline_yz = [
        (-0.220, 0.388), (-0.268, 0.312), (-0.250, 0.218), (-0.155, 0.190),
        (-0.022, 0.204), (0.016, 0.258), (-0.075, 0.286), (-0.155, 0.326),
    ]
    right = panel("belly_pan_right", yz_px(outline_yz),
                  lambda y, z: 0.136 - 0.22 * max(0.0, 0.26 - z),
                  thickness=0.0035, side=-1)
    vent_1 = [(-0.215, 0.292), (-0.172, 0.304), (-0.162, 0.288), (-0.205, 0.276)]
    vent_2 = [(-0.184, 0.252), (-0.122, 0.268), (-0.112, 0.252), (-0.174, 0.236)]
    geom.boolean_difference(right, [
        geom.prism("bp_vent_1", vent_1, -0.135, 0.090),
        geom.prism("bp_vent_2", vent_2, -0.135, 0.090),
        geom.cylinder("bp_mhole_1", 0.0033, 0.060, segments=16, axis="X", center=(-0.136, -0.205, 0.345)),
        geom.cylinder("bp_mhole_2", 0.0033, 0.060, segments=16, axis="X", center=(-0.124, -0.045, 0.242)),
    ])
    left = mirror_x(right, "belly_pan_left")
    _comp(asm, 1, "belly_pan_right", "Right vented lower engine cowling guard (55028)",
          right, "plastic_black_textured", (-1, -0.2, -0.4), 0.10, smooth_deg=40)
    _comp(asm, 2, "belly_pan_left", "Left vented lower engine cowling guard (55028A)",
          left, "plastic_black_textured", (1, -0.2, -0.4), 0.10, smooth_deg=40)

    chin = geom.box("belly_chin_bridge", (0.236, 0.048, 0.056), center=(0.0, -0.246, 0.248))
    geom.bevel(chin, 0.008, segments=2)
    geom.apply_modifiers(chin)
    geom.boolean_difference(chin, [
        geom.box("chin_header_relief", (0.168, 0.065, 0.044), center=(0.0, -0.240, 0.262)),
    ])

    mounts = [
        (-1, "right", 1, (-0.136, -0.205, 0.345)),
        (-1, "right", 2, (-0.124, -0.045, 0.242)),
        (1, "left", 3, (0.136, -0.205, 0.345)),
        (1, "left", 4, (0.124, -0.045, 0.242)),
    ]
    n = 3
    _comp(asm, n, "belly_chin_cross_bridge", "Front lower-cowl header guard cross-bridge (55028D)",
          chin, "plastic_black_textured", (0, -1, -0.3), 0.12)
    n += 1

    for s, side, idx_m, (mx, my, mz) in mounts:
        stay = geom.box(f"lc_stay_{idx_m}", (0.018, 0.026, 0.036),
                        center=(mx - s * 0.011, my, mz + 0.010))
        geom.bevel(stay, 0.002, segments=2)
        geom.apply_modifiers(stay)
        geom.boolean_difference(stay, [
            geom.cylinder(f"lc_stay_tap_{idx_m}", 0.0026, 0.024, segments=16, axis="X",
                          center=(mx - s * 0.011, my, mz)),
        ])
        _comp(asm, n, f"engine_mount_bracket_{idx_m}",
              f"Stamped steel lower-cowl stay #{idx_m}, {side}",
              stay, "satin_black_frame", (s, 0, 0), 0.05)
        n += 1

        sb = _fairing_screw(f"lc_bolt_{idx_m}", (mx + s * 0.002, my, mz), (s, 0, 0), d=0.006, length=0.016)
        _comp(asm, n, f"cowl_shoulder_bolt_{idx_m}",
              f"Lower cowl button-Allen bolt M6x16 & collar #{idx_m} (92154 / 92152)",
              sb, "black_oxide", (s, 0, 0), 0.16, torque_nm=8)
        n += 1


def _indicators():
    """Fiche F2730 + kaw_crop_headlight_2027.png: 4x faceted clear-lensed Kawasaki LED turn signals
    (23037/A/B/C) mounted on the forward radiator shroud cheek and rear trussed plate hanger."""
    asm = parts.register_assembly(
        SYSTEM, 14, "indicators",
        "Front & rear faceted LED turn-signal assemblies (F2730)",
        pivot=(0.0, 0.0, 0.84), explode_dir=(0, 0, 0.5), explode_dist=0.15,
    )

    specs = [
        ("front_right", -1, 0.172, -0.545, 0.840, "23037"),
        ("front_left", 1, 0.172, -0.545, 0.840, "23037A"),
        ("rear_right", -1, 0.042, 0.995, 0.822, "23037B"),
        ("rear_left", 1, 0.042, 0.995, 0.822, "23037C"),
    ]
    n = 1
    for loc_name, s, base_x, iy, iz, pno in specs:
        x0 = s * base_x
        stalk = geom.box(f"ind_stalk_{loc_name}", (0.022, 0.024, 0.018),
                         center=(x0 + s * 0.011, iy, iz))
        shell = geom.box(f"ind_shell_{loc_name}", (0.044, 0.028, 0.022),
                         center=(x0 + s * 0.042, iy + 0.003, iz))
        for o in (stalk, shell):
            geom.bevel(o, 0.004, segments=2)
            geom.apply_modifiers(o)
        housing = geom.join([stalk, shell], f"ind_housing_{loc_name}")
        _comp(asm, n, f"housing_stalk_{loc_name}",
              f"Faceted LED turn-signal housing & rubber stalk, {loc_name.replace('_', ' ')} ({pno})",
              housing, "plastic_black_textured", (s, 0, 0), 0.10)
        n += 1

        amber = geom.box(f"ind_amber_{loc_name}", (0.036, 0.010, 0.014),
                         center=(x0 + s * 0.043, iy - 0.008, iz))
        _comp(asm, n, f"amber_led_module_{loc_name}",
              f"Amber LED turn-signal emitter board, {loc_name.replace('_', ' ')}",
              amber, "lens_amber", (s, -0.4, 0), 0.13)
        n += 1

        lens = geom.box(f"ind_lens_{loc_name}", (0.040, 0.008, 0.019),
                        center=(x0 + s * 0.043, iy - 0.012, iz))
        geom.bevel(lens, 0.003, segments=2)
        geom.apply_modifiers(lens)
        _comp(asm, n, f"clear_outer_lens_{loc_name}",
              f"Clear faceted polycarbonate turn-signal lens, {loc_name.replace('_', ' ')}",
              lens, "lens_clear", (s, -0.8, 0), 0.16)
        n += 1

        plate = geom.box(f"ind_plate_{loc_name}", (0.003, 0.026, 0.018),
                         center=(x0 - s * 0.004, iy, iz))
        scr = hw_lib.place(hw_lib.jis_screw(f"ind_scr_{loc_name}", 0.004, 0.012),
                           (x0 - s * 0.006, iy, iz), (-s, 0, 0))
        _comp(asm, n, f"retaining_plate_screw_{loc_name}",
              f"Indicator internal clamp plate (92200A) & JIS M4 screw (224), {loc_name.replace('_', ' ')}",
              geom.join([plate, scr], f"ind_ret_{loc_name}"), "zinc_steel", (-s, 0, 0), 0.08)
        n += 1
