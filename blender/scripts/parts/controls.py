"""SYS-F controls: handlebar, grips, switchgear, hydraulic master cylinders, levers,
mirrors, TFT instrument cluster, footrests, shift linkage, brake pedal & side stand (100x grade).

Rebuilt against official Kawasaki KLE650 parts fiches & macro studio views:
  - F2310 Handlebar, Riser Bridge, Grips, Switchgear, Clutch Perch & Mirrors
  - F2870 TFT Instrument Housing, Isolation Grommets & GPS Accessory Bar
  - F2131 / F2160 Rider & Passenger Trussed Footrest Stays, Detent Mechanisms & Pegs
  - Nissin Front & Rear Brake Master Cylinders, Cross-Drilled Banjo Bolts & Copper Washers
  - Twin-Heim Hexagonal Shift Linkage & Concentric-Spring Side Stand w/ Safety Switch

Dimensional corrections verified against 2027 multi-view studio cameras & kaw_top_cockpit.png:
  - Handlebar width narrowed 25 mm per side (bar end X = +/-0.390 m, 780 mm bar inside 840 mm mirrors).
  - Mirror heads lowered 48 mm to match side_right_2027, side_left_2027 & 3Q_front_right_2027.

Rig & Dashboard contracts preserved:
  - Steered assemblies SYS-F_01..07 all carry pivot=STEER and steers=True.
  - SYS-F_15_tft_display remains a standalone simple mesh quad with 0-1 UVs and tft_display material.
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, hardware as hw_lib, materials, parts, refs
from kv650.surface import px_y, px_z

SYSTEM = "SYS-F"
CLAMP = Vector((0.0, -0.360, 1.030))
BAR_END = Vector((0.390, px_y(845), px_z(268)))
STEER = refs.steering_point(1.03)
PEG_Y, PEG_Z = 0.200, 0.350


def build():
    _handlebar()
    _grips()
    _switches()
    _master_cylinder_and_lever()
    _clutch_lever()
    _mirrors()
    _instruments()
    _rider_footrests()
    _passenger_footrests()
    _brake_pedal()
    _gear_lever()
    _side_stand()


def _bar_point(s, t):
    """Point along right (s=-1) or left (s=+1) half of the 22.2 mm handlebar, t in [0, 1]."""
    pts = [
        CLAMP,
        Vector((0.110, -0.345, 1.075)),
        Vector((0.225, -0.292, 1.122)),
        Vector((0.282, -0.248, 1.140)),
        Vector((BAR_END.x, BAR_END.y, BAR_END.z)),
    ]
    seg = t * (len(pts) - 1)
    i = min(int(seg), len(pts) - 2)
    f = seg - i
    p = pts[i] + (pts[i + 1] - pts[i]) * f
    return Vector((s * p.x, p.y, p.z))


def _bar_dir(s, t):
    a, b = _bar_point(s, max(0.0, t - 0.01)), _bar_point(s, min(1.0, t + 0.01))
    return (b - a).normalized()


def _steer_assembly(idx, slug, title, explode=(0, 0, 1), dist=0.22, **meta):
    return parts.register_assembly(
        SYSTEM, idx, slug, title,
        pivot=STEER, explode_dir=explode, explode_dist=dist, steers=True, **meta,
    )


def _comp(asm, idx, slug, title, obj, mat_name, direction=(0, 0, 1), dist=0.06, **meta):
    geom.smooth(obj, 34)
    return parts.register_component(
        asm, idx, slug, title, obj,
        material=materials.get(mat_name) if mat_name else None,
        explode_dir=tuple(direction), explode_dist=dist, **meta,
    )


# ---------------------------------------------------------------- F2310: handlebar, bridge clamp & risers


def _handlebar():
    asm = _steer_assembly(
        1, "handlebar",
        "Tubular handlebar, bridge clamp & rubber-damped risers (F2310)",
        explode=(0, 0.2, 1), dist=0.25, width_mm=780,
    )

    path = [tuple(_bar_point(-1, t)) for t in (1.0, 0.75, 0.5, 0.25)]
    path.append(tuple(CLAMP))
    path += [tuple(_bar_point(1, t)) for t in (0.25, 0.5, 0.75, 1.0)]
    bar = geom.tube("handlebar_46003", path, 0.0111, segments=20)
    _comp(asm, 1, "handlebar_tube", "22.2 mm tubular steel handlebar (46003)",
          bar, "black_anodised", (0, 0, 1), 0.06)

    # 2 & 3. Forged lower riser pedestals (46012A) w/ M8 tapped female bores bolted through top yoke on rubber dampers
    n = 2
    for s, side in ((-1, "right"), (1, "left")):
        rx = s * 0.042
        ped = geom.box(f"riser_lower_{side}", (0.028, 0.046, 0.036),
                       center=(rx, CLAMP.y, CLAMP.z - 0.018))
        geom.bevel(ped, 0.004, segments=2)
        geom.apply_modifiers(ped)
        geom.boolean_difference(ped, [
            geom.cylinder(f"riser_saddle_{side}", 0.0113, 0.040, segments=20, axis="X",
                          center=(rx, CLAMP.y, CLAMP.z)),
        ])
        geom.boolean_difference(ped, [
            hw_lib.place(hw_lib.tapped_bore_cutter(f"riser_tap_{side}_{ti}", 0.008, 0.020, through=False),
                         (rx, CLAMP.y + dy_t, CLAMP.z), (0, 0, 1))
            for ti, dy_t in enumerate((-0.0155, 0.0155))
        ])
        stud = hw_lib.threaded_shank(f"riser_stud_{side}", 0.010, 0.032)
        hw_lib.place(stud, (rx, CLAMP.y, CLAMP.z - 0.036), (0, 0, 1))
        riser = geom.join([ped, stud], f"riser_46012a_{side}")
        _comp(asm, n, f"lower_riser_{side}", f"Forged lower handlebar riser, {side} (46012A)",
              riser, "black_anodised", (0, 0, -1), 0.05)
        n += 1

    # 4. Sculpted bridge-style upper handlebar clamp (46012, kaw_top_cockpit.png) w/ 4 x M8 clearance bores
    bridge = geom.box("bar_bridge_clamp", (0.114, 0.048, 0.018),
                      center=(0.0, CLAMP.y, CLAMP.z + 0.009))
    geom.bevel(bridge, 0.004, segments=2)
    geom.apply_modifiers(bridge)
    geom.boolean_difference(bridge, [
        geom.cylinder("bridge_bar_bore", 0.0112, 0.130, segments=20, axis="X", center=tuple(CLAMP)),
    ])
    geom.boolean_difference(bridge, [
        geom.box("bridge_center_pocket", (0.044, 0.020, 0.012), center=(0.0, CLAMP.y, CLAMP.z + 0.015)),
    ])
    geom.boolean_difference(bridge, [
        geom.cylinder(f"bridge_bolt_bore_{b_k}", 0.0040, 0.030, segments=16, axis="Z",
                      center=(rx, CLAMP.y + dy, CLAMP.z + 0.009))
        for b_k, (rx, dy) in enumerate(((-0.042, -0.0155), (-0.042, 0.0155), (0.042, -0.0155), (0.042, 0.0155)))
    ])
    _comp(asm, n, "upper_bridge_clamp", "Sculpted bridge handlebar upper clamp (46012)",
          bridge, "black_anodised", (0, 0, 1), 0.11)
    n += 1

    # 5..8. 4x M8x28 stainless socket-head Allen cap bolts (120B)
    b_idx = 1
    for rx in (-0.042, 0.042):
        for dy in (-0.0155, 0.0155):
            bp = (rx, CLAMP.y + dy, CLAMP.z + 0.018)
            sb = hw_lib.place(hw_lib.socket_bolt(f"riser_allen_{b_idx}", 0.008, 0.028), bp, (0, 0, 1))
            _comp(asm, n, f"clamp_socket_bolt_{b_idx}",
                  f"Handlebar clamp Allen socket bolt M8x28 #{b_idx} (120B)",
                  sb, "stainless_steel", (0, 0, 1), 0.16, torque_nm=25)
            n += 1
            b_idx += 1

    # 9..12. Rubber riser dampers (92161) & underside washers + M10 locknuts (92022 / 92015B)
    for s, side in ((-1, "right"), (1, "left")):
        rx = s * 0.042
        dmp = hw_lib.place(hw_lib.bush(f"riser_dmp_{side}", 0.0105, 0.024, 0.010),
                           (rx, CLAMP.y, CLAMP.z - 0.046), (0, 0, 1))
        _comp(asm, n, f"riser_damper_{side}", f"Handlebar riser rubber isolation bush, {side} (92161)",
              dmp, "rubber", (0, 0, -1), 0.09)
        n += 1

        wsh = hw_lib.place(hw_lib.washer(f"riser_wsh_{side}", 0.0105, 0.026, 0.0025),
                           (rx, CLAMP.y, CLAMP.z - 0.056), (0, 0, 1))
        lnut = hw_lib.place(hw_lib.nut(f"riser_nut_{side}", 0.010, lock=True),
                            (rx, CLAMP.y, CLAMP.z - 0.056), (0, 0, -1))
        _comp(asm, n, f"riser_locknut_{side}", f"Riser underside washer & M10 locknut, {side} (92015B)",
              geom.join([wsh, lnut], f"riser_nut_w_{side}"), "zinc_steel", (0, 0, -1), 0.14, torque_nm=34)
        n += 1


# ---------------------------------------------------------------- F2310: grips, throttle reel & bar-end weights


def _grips():
    asm = _steer_assembly(
        2, "grips",
        "Handlebar rubber grips, throttle tube & bar-end weights (F2310)",
        explode=(0, 0, 1), dist=0.22,
    )

    # 1. Left bonded rubber grip (46075) with inner flange collar
    a_l, b_l = _bar_point(1, 0.78), _bar_point(1, 1.0)
    d_l = _bar_dir(1, 0.92)
    g_left = geom.join([
        geom.cylinder_between("grip_left_body", a_l, b_l, 0.0162, segments=24),
        geom.cylinder_between("grip_left_flange", a_l, a_l + d_l * 0.006, 0.022, segments=24),
    ], "grip_left_46075")
    _comp(asm, 1, "left_rubber_grip", "Left moulded rubber handlebar grip (46075)",
          g_left, "rubber", tuple(d_l), 0.08)

    # 2 & 3. Right nylon dual-cable throttle tube sleeve & outer rubber throttle grip (46019)
    a_r, b_r = _bar_point(-1, 0.78), _bar_point(-1, 1.0)
    d_r = _bar_dir(-1, 0.92)
    reel = geom.join([
        geom.cylinder_between("throttle_sleeve", a_r - d_r * 0.012, b_r - d_r * 0.002, 0.0126, segments=20),
        geom.cylinder_between("throttle_cable_reel", a_r - d_r * 0.014, a_r - d_r * 0.004, 0.021, segments=24),
    ], "throttle_tube_sleeve")
    _comp(asm, 2, "throttle_tube_sleeve", "Nylon dual-cable throttle twist sleeve (46019)",
          reel, "plastic_black_gloss", tuple(d_r), 0.06)

    g_right = geom.join([
        geom.cylinder_between("grip_right_body", a_r, b_r, 0.0164, segments=24),
        geom.cylinder_between("grip_right_flange", a_r, a_r + d_r * 0.006, 0.022, segments=24),
    ], "grip_right_46019")
    _comp(asm, 3, "right_throttle_grip", "Right moulded rubber throttle grip (46019)",
          g_right, "rubber", tuple(d_r), 0.11)

    # 4..7. Turned steel bar-end damper weights (13042) & recessed M8x35 socket Allen bolts (120)
    n = 4
    for s, side in ((-1, "right"), (1, "left")):
        b_pt = _bar_point(s, 1.0)
        d_end = _bar_dir(s, 1.0)
        w_prof = [
            (0.0045, 0.0), (0.0145, 0.0), (0.0172, 0.003), (0.0172, 0.026),
            (0.0155, 0.029), (0.0080, 0.029), (0.0080, 0.017), (0.0045, 0.017),
        ]
        weight = hw_lib.place(geom.revolve(f"bar_weight_{side}", w_prof, segments=28,
                                           axis="Z", closed_profile=True), b_pt, d_end)
        _comp(asm, n, f"bar_end_weight_{side}", f"Turned steel bar-end damper weight, {side} (13042)",
              weight, "black_anodised", tuple(d_end), 0.16)
        n += 1

        eb = hw_lib.place(hw_lib.socket_bolt(f"bar_end_bolt_{side}", 0.008, 0.035),
                          b_pt + d_end * 0.018, d_end)
        _comp(asm, n, f"bar_end_bolt_{side}", f"Bar-end weight Allen socket bolt M8x35, {side} (120)",
              eb, "stainless_steel", tuple(d_end), 0.22, torque_nm=20)
        n += 1


# ---------------------------------------------------------------- F2310: split switchgear clamshells & JIS screws


def _switches():
    asm = _steer_assembly(
        3, "switch_housings",
        "Left & right split handlebar switchgear housings (46091 / 46091A)",
        explode=(0, 0, 1), dist=0.20,
    )

    n = 1
    for s, side, pno in ((-1, "right", "46091"), (1, "left", "46091A")):
        c = _bar_point(s, 0.70)
        bar_ax = _bar_dir(s, 0.70)
        w_x = 0.038 if s < 0 else 0.048

        # Split front & rear clamshell halves bored around the 22.2 mm handlebar
        front_half = geom.box(f"sw_front_{side}", (w_x, 0.025, 0.054),
                              center=tuple(c + Vector((0, -0.014, 0.003))))
        rear_half = geom.box(f"sw_rear_{side}", (w_x, 0.025, 0.054),
                             center=tuple(c + Vector((0, 0.011, 0.003))))
        for h_obj in (front_half, rear_half):
            geom.bevel(h_obj, 0.006, segments=2)
            geom.apply_modifiers(h_obj)
            geom.boolean_difference(h_obj, [
                geom.cylinder_between(f"sw_bore_{side}_{h_obj.name}",
                                      c - bar_ax * 0.04, c + bar_ax * 0.04, 0.0114, segments=20),
            ])
        _comp(asm, n, f"{side}_switch_front_shell",
              f"{side.title()} switchgear front clamshell ({pno})",
              front_half, "plastic_black_textured", (0, -1, 0.2), 0.06)
        n += 1
        _comp(asm, n, f"{side}_switch_rear_shell",
              f"{side.title()} switchgear rear clamshell ({pno})",
              rear_half, "plastic_black_textured", (0, 1, 0.2), 0.06)
        n += 1

        if s < 0:
            # Red integrated engine stop / starter rocker on right housing
            kill = geom.box("rh_kill_rocker", (0.014, 0.016, 0.018),
                            center=tuple(c + Vector((0.004, 0.019, 0.014))))
            geom.bevel(kill, 0.002, segments=2)
            geom.apply_modifiers(kill)
            _comp(asm, n, "engine_stop_rocker", "Red engine stop / starter rocker switch (46091)",
                  kill, "switch_red", (0, 1, 0.4), 0.10)
            n += 1
        else:
            # Left multi-function buttons: SEL mode rocker, turn-signal slider, horn & pass trigger
            btns = geom.join([
                geom.box("lh_sel_rocker", (0.011, 0.008, 0.020), center=tuple(c + Vector((-0.010, 0.021, 0.012)))),
                geom.box("lh_turn_slider", (0.012, 0.010, 0.008), center=tuple(c + Vector((0.004, 0.022, -0.006)))),
                geom.box("lh_horn_btn", (0.014, 0.008, 0.008), center=tuple(c + Vector((0.002, 0.021, -0.019)))),
                geom.box("lh_pass_trig", (0.014, 0.012, 0.012), center=tuple(c + Vector((-0.006, -0.026, 0.014)))),
            ], "lh_control_buttons")
            _comp(asm, n, "left_switch_buttons",
                  "Left switchgear SEL/turn/horn/pass buttons (46091A)",
                  btns, "plastic_black_gloss", (0, 1, 0.3), 0.10)
            n += 1

        # 2x underside/rear JIS M5x28 clamping screws (220 / 92172A)
        for sc_i, dz in enumerate((-0.018, 0.018), start=1):
            sp = c + Vector((0.0, 0.023, dz))
            sc = hw_lib.place(hw_lib.jis_screw(f"sw_scr_{side}_{sc_i}", 0.005, 0.028), sp, (0, 1, 0))
            _comp(asm, n, f"{side}_clamp_screw_{sc_i}",
                  f"{side.title()} switchgear JIS clamping screw M5x28 #{sc_i} (92172A)",
                  sc, "zinc_steel", (0, 1, 0), 0.13)
            n += 1


# ---------------------------------------------------------------- front brake master cylinder & clutch perch


def _sculpted_lever(name, pivot, s):
    """Forged ergonomic brake/clutch lever with pivot clevis boss, dog-leg bend and ball-end tip."""
    tip = _bar_point(s, 0.98) + Vector((0, -0.062, -0.008))
    dog = pivot + Vector((s * 0.024, -0.022, -0.002))
    mid = pivot + (tip - pivot) * 0.52 + Vector((0, -0.008, 0))
    blade = geom.tube(f"{name}_blade", [tuple(pivot), tuple(dog), tuple(mid), tuple(tip)], 0.0052, segments=10)
    boss = geom.cylinder(f"{name}_boss", 0.0085, 0.011, segments=18, axis="Z", center=tuple(pivot))
    ball = hw_lib._uv_sphere(f"{name}_ball", 0.0072, tuple(tip))
    obj = geom.join([blade, boss, ball], name)
    geom.boolean_difference(obj, [
        geom.cylinder(f"{name}_piv_bore", 0.0032, 0.030, segments=14, axis="Z", center=tuple(pivot)),
    ])
    return obj


def _master_cylinder_and_lever():
    s = -1
    c = _bar_point(s, 0.58)
    bar_ax = _bar_dir(s, 0.58)
    asm = _steer_assembly(
        4, "front_brake_master",
        "Nissin front brake master cylinder, reservoir & adjustable lever",
        explode=(-1, -0.3, 0.6), dist=0.22,
    )

    # 1. Master cylinder bore casting + trapezoidal DOT4 fluid reservoir
    mc_body = geom.box("fmc_body", (0.052, 0.036, 0.028), center=tuple(c + Vector((0, -0.014, 0.006))))
    res_box = geom.box("fmc_reservoir", (0.054, 0.038, 0.026), center=tuple(c + Vector((-0.004, -0.012, 0.030))))
    mirror_boss = geom.cylinder("fmc_mirror_boss", 0.009, 0.018, segments=18, axis="Z",
                                center=tuple(c + Vector((0.016, 0.002, 0.022))))
    for o in (mc_body, res_box):
        geom.bevel(o, 0.004, segments=2)
        geom.apply_modifiers(o)
    geom.boolean_difference(mc_body, [
        geom.cylinder_between("fmc_bar_cut", c - bar_ax * 0.04, c + bar_ax * 0.04, 0.0113, segments=20),
    ])
    casting = geom.join([mc_body, res_box, mirror_boss], "fmc_casting")
    _comp(asm, 1, "master_cylinder_body",
          "Nissin axial front brake master cylinder & reservoir (43015)",
          casting, "black_anodised", (0, -1, 0.3), 0.05)

    # 2..4. Die-cast reservoir cap w/ 3D embossed 'DOT 4' warning stamp + rubber diaphragm + 2x M4x12 screws
    cap_c = c + Vector((-0.004, -0.012, 0.0445))
    cap_base = geom.box("fmc_res_cap_base", (0.055, 0.039, 0.005), center=tuple(cap_c))
    geom.bevel(cap_base, 0.002, segments=2)
    geom.apply_modifiers(cap_base)
    dot4_lbl = hw_lib.place_planar(
        hw_lib.embossed_label("fmc_dot4_stamp", "DOT 4", char_h=0.0044, stroke_w=0.00068, relief=0.00055),
        cap_c + Vector((0.0, 0.0038, 0.0025)), (0, 0, 1), (-1, 0, 0),
    )
    use_only = hw_lib.place_planar(
        hw_lib.embossed_label("fmc_use_only_stamp", "USE ONLY", char_h=0.0027, stroke_w=0.00048, relief=0.00045),
        cap_c + Vector((0.0, -0.0052, 0.0025)), (0, 0, 1), (-1, 0, 0),
    )
    cap = geom.join([cap_base, dot4_lbl, use_only], "fmc_res_cap")
    _comp(asm, 2, "reservoir_cap_diaphragm", "Brake reservoir cap w/ embossed DOT 4 warning & EPDM diaphragm (43026)",
          cap, "black_anodised", (0, 0, 1), 0.09)

    n = 3
    for sc_i, dx in enumerate((-0.020, 0.020), start=1):
        sp = cap_c + Vector((dx, 0.0, 0.0026))
        cs = hw_lib.place(hw_lib.countersunk_bolt(f"fmc_cap_scr_{sc_i}", 0.004, 0.012), sp, (0, 0, 1))
        _comp(asm, n, f"reservoir_cap_screw_{sc_i}",
              f"Reservoir lid countersunk screw M4x12 #{sc_i} (92009)",
              cs, "black_oxide", (0, 0, 1), 0.14)
        n += 1

    # 5..7. Split handlebar half-clamp (43034) + 2x M6x22 Allen socket bolts
    clamp = geom.box("fmc_clamp", (0.022, 0.016, 0.038), center=tuple(c + Vector((0.012, 0.012, 0.0))))
    geom.bevel(clamp, 0.003, segments=2)
    geom.apply_modifiers(clamp)
    geom.boolean_difference(clamp, [
        geom.cylinder_between("fmc_cl_cut", c - bar_ax * 0.03, c + bar_ax * 0.03, 0.0113, segments=20),
    ])
    _comp(asm, n, "split_bar_clamp", "Master cylinder split bar clamp (43034)",
          clamp, "black_anodised", (0, 1, 0), 0.07)
    n += 1

    for b_i, dz in enumerate((0.013, -0.013), start=1):
        bp = c + Vector((0.012, 0.020, dz))
        cb = hw_lib.place(hw_lib.socket_bolt(f"fmc_cl_bolt_{b_i}", 0.006, 0.022), bp, (0, 1, 0))
        _comp(asm, n, f"clamp_bolt_{b_i}", f"Master cylinder clamp Allen bolt M6x22 #{b_i}",
              cb, "stainless_steel", (0, 1, 0), 0.12, torque_nm=10)
        n += 1

    # 8..11. Adjustable forged brake lever + 5-position reach dial + M6 shoulder pivot bolt & locknut
    piv = c + Vector((-0.024, -0.034, 0.002))
    lever = _sculpted_lever("front_brake_lever", piv, s)
    _comp(asm, n, "brake_lever_blade", "Forged adjustable front brake lever (46092)",
          lever, "polished_aluminium", (-1, -1, 0), 0.09)
    n += 1

    dial = hw_lib.place(hw_lib.washer("fmc_reach_dial", 0.004, 0.016, 0.0045),
                        piv + Vector((-0.014, -0.010, 0.007)), (0, 0, 1))
    _comp(asm, n, "reach_adjuster_dial", "5-position brake lever reach dial (43094)",
          dial, "zinc_steel", (0, 0, 1), 0.11)
    n += 1

    p_bolt = hw_lib.place(hw_lib.hex_bolt("fmc_piv_bolt", 0.006, 0.026, flange=True),
                          piv + Vector((0, 0, 0.009)), (0, 0, 1))
    _comp(asm, n, "lever_pivot_bolt", "Brake lever shouldered pivot bolt M6 (112)",
          p_bolt, "zinc_steel", (0, 0, 1), 0.13, torque_nm=6)
    n += 1

    p_nut = hw_lib.place(hw_lib.nut("fmc_piv_nut", 0.006, flange=True, lock=True),
                         piv + Vector((0, 0, -0.010)), (0, 0, -1))
    _comp(asm, n, "lever_pivot_locknut", "Brake lever pivot locknut M6 (92015)",
          p_nut, "zinc_steel", (0, 0, -1), 0.13, torque_nm=6)
    n += 1

    # 12..14. Hollow cross-drilled M10x1.25 hydraulic banjo bolt + 2 copper crush washers
    banjo_p = c + Vector((0.027, -0.016, 0.004))
    cw1 = hw_lib.place(hw_lib.washer("fmc_cw_in", 0.0102, 0.0155, 0.0015), banjo_p, (1, 0, 0))
    _comp(asm, n, "copper_washer_inner", "Banjo inner copper sealing washer 10x15.5 (43067)",
          cw1, "copper_washer", (1, 0, 0), 0.07)
    n += 1

    cw2 = hw_lib.place(hw_lib.washer("fmc_cw_out", 0.0102, 0.0155, 0.0015),
                       banjo_p + Vector((0.011, 0, 0)), (1, 0, 0))
    _comp(asm, n, "copper_washer_outer", "Banjo outer copper sealing washer 10x15.5 (43067)",
          cw2, "copper_washer", (1, 0, 0), 0.11)
    n += 1

    bj = hw_lib.place(hw_lib.banjo_bolt("fmc_banjo_bolt", 0.010, 0.022),
                      banjo_p + Vector((0.0126, 0, 0)), (1, 0, 0))
    _comp(asm, n, "hydraulic_banjo_bolt", "Hollow cross-drilled brake banjo bolt M10x1.25 (92153)",
          bj, "zinc_steel", (1, 0, 0), 0.15, torque_nm=25)
    n += 1

    # 15 & 16. Front brake light microswitch & JIS M4x12 screw
    sw_p = c + Vector((-0.012, -0.022, -0.012))
    msw = geom.box("fmc_microswitch", (0.022, 0.018, 0.010), center=tuple(sw_p))
    _comp(asm, n, "brake_light_switch", "Front brake stop-lamp microswitch (27010)",
          msw, "plastic_black_textured", (0, 0, -1), 0.09)
    n += 1

    sw_s = hw_lib.place(hw_lib.jis_screw("fmc_sw_scr", 0.004, 0.012),
                        sw_p + Vector((0, 0, -0.0052)), (0, 0, -1))
    _comp(asm, n, "switch_mounting_screw", "Brake microswitch JIS screw M4x12 (92172)",
          sw_s, "zinc_steel", (0, 0, -1), 0.13)


def _clutch_lever():
    """Fiche F2310 (46076): 13280 perch, 13280A clamp + 2x120A M6 bolts, 92009 slotted cable adjuster
    + 92015A knurled thumbwheel, 46092 adjustable lever + 43094 dial, 112 pivot bolt + 92015 nut, 27010 switch."""
    s = 1
    c = _bar_point(s, 0.58)
    bar_ax = _bar_dir(s, 0.58)
    asm = _steer_assembly(
        5, "clutch_lever",
        "Clutch lever perch, cable barrel adjuster & lockout switch (46076)",
        explode=(1, -0.3, 0.6), dist=0.22, spec=refs.DATA["drivetrain"]["clutch"],
    )

    p_body = geom.box("cl_perch_body", (0.042, 0.028, 0.026), center=tuple(c + Vector((0, -0.012, 0.004))))
    geom.bevel(p_body, 0.003, segments=2)
    geom.apply_modifiers(p_body)
    geom.boolean_difference(p_body, [
        geom.cylinder_between("cl_bar_cut", c - bar_ax * 0.04, c + bar_ax * 0.04, 0.0113, segments=20),
    ])
    m_boss = geom.cylinder("cl_mirror_boss", 0.009, 0.018, segments=18, axis="Z",
                           center=tuple(c + Vector((-0.012, 0.002, 0.021))))
    perch = geom.join([p_body, m_boss], "clutch_perch_13280")
    _comp(asm, 1, "clutch_perch", "Die-cast clutch lever holder perch (13280)",
          perch, "black_anodised", (0, -1, 0.2), 0.05)

    clamp = geom.box("cl_clamp_13280a", (0.020, 0.016, 0.036), center=tuple(c + Vector((-0.010, 0.012, 0.0))))
    geom.bevel(clamp, 0.003, segments=2)
    geom.apply_modifiers(clamp)
    geom.boolean_difference(clamp, [
        geom.cylinder_between("cl_cl_cut", c - bar_ax * 0.03, c + bar_ax * 0.03, 0.0113, segments=20),
    ])
    _comp(asm, 2, "perch_split_clamp", "Clutch perch rear split clamp (13280A)",
          clamp, "black_anodised", (0, 1, 0), 0.07)

    n = 3
    for b_i, dz in enumerate((0.012, -0.012), start=1):
        bp = c + Vector((-0.010, 0.020, dz))
        cb = hw_lib.place(hw_lib.socket_bolt(f"cl_cl_bolt_{b_i}", 0.006, 0.022), bp, (0, 1, 0))
        _comp(asm, n, f"clamp_socket_bolt_{b_i}", f"Clutch clamp Allen bolt M6x22 #{b_i} (120A)",
              cb, "stainless_steel", (0, 1, 0), 0.12, torque_nm=10)
        n += 1

    # Slotted hollow M8 cable barrel adjuster (92009) & knurled thumbwheel locknut (92015A)
    adj_p = c + Vector((-0.022, -0.018, 0.004))
    adj_dir = (-bar_ax + Vector((0, -0.25, 0))).normalized()
    barrel = hw_lib.place(hw_lib.hex_bolt("cl_cable_adj", 0.008, 0.024, flange=False),
                          adj_p + adj_dir * 0.014, adj_dir)
    _comp(asm, n, "cable_barrel_adjuster", "Slotted hollow clutch cable adjuster M8 (92009)",
          barrel, "zinc_steel", tuple(adj_dir), 0.11)
    n += 1

    thumb = hw_lib.place(hw_lib.washer("cl_thumb_lock", 0.0082, 0.024, 0.0045),
                         adj_p + adj_dir * 0.002, adj_dir)
    _comp(asm, n, "adjuster_thumbwheel", "Knurled cable adjuster lockring (92015A)",
          thumb, "zinc_steel", tuple(adj_dir), 0.07)
    n += 1

    # Adjustable clutch lever (46092) + 5-position reach dial (43094) + pivot bolt (112) & locknut (92015)
    piv = c + Vector((0.022, -0.032, 0.002))
    lever = _sculpted_lever("clutch_lever_46092", piv, s)
    _comp(asm, n, "clutch_lever_blade", "Forged adjustable clutch lever (46092)",
          lever, "polished_aluminium", (1, -1, 0), 0.09)
    n += 1

    dial = hw_lib.place(hw_lib.washer("cl_reach_dial", 0.004, 0.016, 0.0045),
                        piv + Vector((0.014, -0.010, 0.007)), (0, 0, 1))
    _comp(asm, n, "reach_adjuster_dial", "5-position clutch reach dial & spring (43094 / 92144)",
          dial, "zinc_steel", (0, 0, 1), 0.11)
    n += 1

    p_bolt = hw_lib.place(hw_lib.hex_bolt("cl_piv_bolt", 0.006, 0.026, flange=True),
                          piv + Vector((0, 0, 0.009)), (0, 0, 1))
    _comp(asm, n, "lever_pivot_bolt", "Clutch lever shouldered pivot bolt M6 (112)",
          p_bolt, "zinc_steel", (0, 0, 1), 0.13, torque_nm=6)
    n += 1

    p_nut = hw_lib.place(hw_lib.nut("cl_piv_nut", 0.006, flange=True, lock=True),
                         piv + Vector((0, 0, -0.010)), (0, 0, -1))
    _comp(asm, n, "lever_pivot_locknut", "Clutch lever pivot locknut M6 (92015)",
          p_nut, "zinc_steel", (0, 0, -1), 0.13, torque_nm=6)
    n += 1

    # Starter lockout microswitch (27010) & JIS M3x12 mounting screw (92172)
    sw_p = c + Vector((0.010, -0.018, -0.011))
    msw = geom.box("cl_lockout_sw", (0.022, 0.018, 0.009), center=tuple(sw_p))
    _comp(asm, n, "starter_lockout_switch", "Clutch starter-interlock microswitch (27010)",
          msw, "plastic_black_textured", (0, 0, -1), 0.09)
    n += 1

    sw_s = hw_lib.place(hw_lib.jis_screw("cl_sw_scr", 0.003, 0.012),
                        sw_p + Vector((0, 0, -0.0048)), (0, 0, -1))
    _comp(asm, n, "switch_screw", "Starter-interlock switch JIS screw M3x12 (92172)",
          sw_s, "zinc_steel", (0, 0, -1), 0.13)


# ---------------------------------------------------------------- F2310: rear-view mirrors (lowered 48 mm)


def _mirrors():
    """Fiche F2310 (56001 / 56001A): kite-shaped mirror shell, anti-glare glass, ball-swivel stem,
    tapered rubber dust boot, M10x1.25 adapter stud & jam locknut."""
    head_c = Vector((0.352, px_y(880), px_z(150) - 0.048))
    for s, idx, pno in ((-1, 6, "56001A"), (1, 7, "56001")):
        side = "right" if s < 0 else "left"
        asm = _steer_assembly(
            idx, f"mirror_{side}",
            f"Rear-view mirror assembly, {side} ({pno})",
            explode=(s, 0, 1), dist=0.25,
        )

        base = _bar_point(s, 0.58) + Vector((-s * 0.014, 0.002, 0.028))
        top = Vector((s * (head_c.x - 0.018), head_c.y - 0.004, head_c.z - 0.036))

        outline = [(-0.098, 0.008), (-0.018, 0.048), (0.108, 0.038), (0.094, -0.032), (-0.010, -0.046)]
        shell = geom.slab(f"mirror_shell_{side}",
                          [(s * x, z) for x, z in outline][::(1 if s > 0 else -1)], 0.0, 0.026)
        glass = geom.slab(f"mirror_glass_{side}",
                          [(s * x * 0.90, z * 0.85) for x, z in outline][::(1 if s > 0 else -1)], 0.014, 0.002)
        for o in (shell, glass):
            for v in o.data.vertices:
                x, y, z = v.co
                v.co = (head_c.x * s + x, head_c.y + z, head_c.z + y)
            o.data.update()
            geom.recalc_normals(o)
        geom.bevel(shell, 0.005, segments=2)
        geom.apply_modifiers(shell)
        geom.triangulate(shell)
        geom.triangulate(glass)

        _comp(asm, 1, "mirror_housing", f"Sculpted ABS kite mirror housing, {side} ({pno})",
              shell, "plastic_black_textured", (s * 0.4, -0.5, 0.8), 0.12)
        _comp(asm, 2, "convex_mirror_glass", f"Convex anti-glare mirror glass, {side}",
              glass, "mirror_glass", (0, 1, 0), 0.08)

        stem = geom.join([
            geom.tube(f"mirror_arm_{side}",
                      [tuple(base + Vector((0, 0, 0.018))),
                       tuple(base + Vector((s * 0.026, 0.004, 0.095))),
                       tuple(top)], 0.0062, segments=12),
            hw_lib._uv_sphere(f"mirror_ball_{side}", 0.0105, tuple(top)),
        ], f"mirror_stem_{side}")
        _comp(asm, 3, "ball_joint_stem", "12 mm tubular steel mirror stem & ball swivel",
              stem, "black_anodised", (0, 0, 1), 0.06)

        boot = hw_lib.place(geom.revolve(f"mirror_boot_{side}", [
            (0.0064, 0.0), (0.013, 0.0), (0.012, 0.018), (0.0066, 0.026),
        ], segments=20, axis="Z", closed_profile=True), base + Vector((0, 0, 0.008)), (0, 0, 1))
        _comp(asm, 4, "rubber_dust_boot", "Tapered rubber mirror jam-nut weather boot",
              boot, "rubber", (0, 0, 1), 0.09)

        jam = hw_lib.place(hw_lib.nut(f"mirror_jam_{side}", 0.010, af=0.014),
                           base + Vector((0, 0, 0.010)), (0, 0, 1))
        _comp(asm, 5, "jam_lock_nut", "Mirror stem orientation jam nut M10x1.25 (92015)",
              jam, "black_oxide", (0, 0, 1), 0.04, torque_nm=18)

        adap = hw_lib.place(hw_lib.hex_bolt(f"mirror_adap_{side}", 0.010, 0.018, flange=False, af=0.014),
                            base + Vector((0, 0, 0.002)), (0, 0, 1))
        _comp(asm, 6, "mirror_adapter_bolt", "LH/RH thread mirror damper adapter M10x1.25",
              adap, "black_oxide", (0, 0, 1), 0.02, torque_nm=20)


# ---------------------------------------------------------------- F2870: 4.3" TFT cluster & GPS bar


def _instruments():
    """Fiche F2870 + kaw_top_cockpit.png: 4.3-inch TFT cluster assembly (front bezel, rear housing,
    6x JIS rear case screws, 3x rubber isolation grommets & washers, 22 mm tubular GPS/accessory hoop
    & 2x M6 bolts), keeping SYS-F_15_tft_display untouched as its standalone 0-1 UV LCD quad."""
    centre = Vector((0.0, -0.470, 1.118))
    tilt = 50.0
    rot_m = Matrix.Rotation(math.radians(tilt), 4, "X")
    back_dir = (rot_m.to_3x3() @ Vector((0, -1, 0))).normalized()
    front_dir = -back_dir

    asm = parts.register_assembly(
        SYSTEM, 8, "instrument_cluster",
        "4.3-inch TFT colour instrument cluster & GPS accessory bar (25031)",
        pivot=tuple(centre), explode_dir=(0, -0.5, 1), explode_dist=0.20,
        note="Mounted on 3 rubber isolation grommets to the front cowling stay",
    )

    # 1. Octagonal front bezel with recessed screen aperture & sun hood
    bezel = geom.box("tft_bezel", (0.154, 0.014, 0.106), center=(0, 0.008, 0))
    geom.bevel(bezel, 0.008, segments=2)
    geom.apply_modifiers(bezel)
    geom.boolean_difference(bezel, [
        geom.box("tft_lcd_window", (0.098, 0.030, 0.056), center=(0, 0.012, 0.006)),
    ])
    geom.transform(bezel, rotation_deg=(tilt, 0, 0), location=tuple(centre))
    _comp(asm, 1, "tft_front_bezel", "Faceted satin-black TFT front bezel & glare hood (25031)",
          bezel, "plastic_black_textured", tuple(front_dir), 0.06)

    # 2. Sealed rear ABS electronics housing + waterproof 16-pin connector boss
    rear_case = geom.join([
        geom.box("tft_rear_case", (0.146, 0.018, 0.098), center=(0, -0.006, 0)),
        geom.box("tft_conn_boss", (0.036, 0.018, 0.022), center=(0, -0.020, -0.018)),
    ], "tft_rear_housing")
    geom.transform(rear_case, rotation_deg=(tilt, 0, 0), location=tuple(centre))
    _comp(asm, 2, "tft_rear_housing", "Sealed ABS rear TFT electronics housing (25031)",
          rear_case, "plastic_black_textured", tuple(back_dir), 0.04)

    # 3..8. 6x Rear housing JIS M3.5x14 self-tapping assembly screws
    n = 3
    for sc_i, (sx, sz) in enumerate(((-0.058, 0.036), (0.0, 0.040), (0.058, 0.036),
                                     (-0.058, -0.036), (0.0, -0.040), (0.058, -0.036)), start=1):
        sp = centre + (rot_m.to_3x3() @ Vector((sx, -0.0155, sz)))
        sc = hw_lib.place(hw_lib.jis_screw(f"tft_case_scr_{sc_i}", 0.0035, 0.014), sp, back_dir)
        _comp(asm, n, f"housing_screw_{sc_i}", f"TFT rear housing JIS screw M3.5x14 #{sc_i}",
              sc, "black_oxide", tuple(back_dir), 0.09)
        n += 1

    # 9..11. 3x Rubber vibration-isolation grommets (92075) & retaining washer-screws
    for g_i, (gx, gz) in enumerate(((-0.046, 0.028), (0.046, 0.028), (0.0, -0.034)), start=1):
        gp = centre + (rot_m.to_3x3() @ Vector((gx, -0.022, gz)))
        grom = hw_lib.place(hw_lib.bush(f"tft_grom_{g_i}", 0.006, 0.016, 0.010), gp, back_dir)
        w_sc = hw_lib.place(hw_lib.jis_screw(f"tft_mnt_scr_{g_i}", 0.005, 0.016),
                            gp + back_dir * 0.011, back_dir)
        _comp(asm, n, f"isolation_mount_{g_i}",
              f"Instrument rubber grommet (92075) & JIS screw #{g_i}",
              geom.join([grom, w_sc], f"tft_iso_{g_i}"), "rubber", tuple(back_dir), 0.13)
        n += 1

    # 12..14. Arched 22 mm tubular steel accessory/GPS crossbar hoop above TFT (kaw_top_cockpit.png)
    hoop_pts = [
        (-0.088, -0.492, 1.138),
        (-0.082, -0.478, 1.196),
        (-0.056, -0.472, 1.210),
        (0.056, -0.472, 1.210),
        (0.082, -0.478, 1.196),
        (0.088, -0.492, 1.138),
    ]
    hoop = geom.tube("tft_gps_hoop", hoop_pts, 0.0085, segments=14)
    _comp(asm, n, "gps_accessory_bar", "Tubular steel cockpit GPS / accessory crossbar (39137)",
          hoop, "satin_black_frame", (0, 0, 1), 0.10)
    n += 1

    for b_i, s_x in enumerate((-1, 1), start=1):
        bp = (s_x * 0.089, -0.492, 1.138)
        hb = hw_lib.place(hw_lib.button_bolt(f"gps_hoop_bolt_{b_i}", 0.006, 0.016, flange=True),
                          bp, (s_x, 0, 0))
        _comp(asm, n, f"accessory_bar_bolt_{b_i}",
              f"Cockpit accessory bar button Allen bolt M6x16 #{b_i} (92154)",
              hb, "black_oxide", (s_x, 0, 0), 0.15)
        n += 1

    # MANDATORY CONTRACT: SYS-F_15_tft_display standalone 0-1 UV LCD quad for web/src/dashboard.js!
    hw, hh, y, zc = 0.047, 0.0265, 0.0155, 0.006
    verts = [(hw, y, zc - hh), (-hw, y, zc - hh), (-hw, y, zc + hh), (hw, y, zc + hh)]
    panel = geom.mesh_object("tft_display", verts, [(0, 1, 2, 3)], recalc_normals=False)
    uv_layer = panel.data.uv_layers.new(name="UVMap")
    for loop, uv in zip(panel.data.polygons[0].loop_indices, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv_layer.data[loop].uv = uv
    geom.transform(panel, rotation_deg=(tilt, 0, 0), location=tuple(centre))
    parts.register(panel, SYSTEM, 15, "tft_display", "TFT display panel (4.3 in, 16:9)",
                   materials.get("tft_display"), pivot=tuple(centre), explode_dir=(0, -0.5, 1),
                   explode_dist=0.26, screen_mm="94 x 53",
                   note="Shows live revs, speed, gear, coolant and fuel in the web app")


# ---------------------------------------------------------------- F2131 & F2160: footrests (Phase 3)


def _trussed_footrest_stay(name, s):
    """Open-window die-cast rider footrest / swingarm-pivot stay (35063A right, 35063 left; fiche F2131)."""
    x = s * 0.153
    outline = [
        (0.116, 0.585), (0.182, 0.605), (0.278, 0.505), (0.274, 0.402),
        (0.232, 0.322), (0.178, 0.308), (0.134, 0.348), (0.108, 0.455),
    ]
    plate = geom.prism(f"{name}_plate", outline, x, 0.011)
    geom.bevel(plate, 0.003, segments=2)
    geom.apply_modifiers(plate)

    win_a = geom.prism(f"{name}_win_a", [(0.145, 0.545), (0.232, 0.492), (0.165, 0.445)], x, 0.032)
    win_b = geom.prism(f"{name}_win_b", [(0.160, 0.415), (0.242, 0.448), (0.214, 0.356)], x, 0.032)
    cutters = [
        win_a, win_b,
        geom.cylinder(f"{name}_piv_hole", 0.017, 0.036, segments=24, center=(x, 0.1654, 0.4418)),
        geom.cylinder(f"{name}_mb1", 0.0085, 0.036, segments=18, center=(x, 0.154, 0.566)),
        geom.cylinder(f"{name}_mb2", 0.0085, 0.036, segments=18, center=(x, 0.218, 0.365)),
    ]
    geom.boolean_difference(plate, cutters)

    clevis_top = geom.box(f"{name}_clev_t", (0.022, 0.026, 0.006), center=(x + s * 0.011, PEG_Y, PEG_Z + 0.012))
    clevis_bot = geom.box(f"{name}_clev_b", (0.022, 0.026, 0.006), center=(x + s * 0.011, PEG_Y, PEG_Z - 0.012))
    stay = geom.join([plate, clevis_top, clevis_bot], name)
    geom.boolean_difference(stay, [
        geom.cylinder(f"{name}_clev_pin_h", 0.0042, 0.044, segments=16, axis="Z",
                      center=(x + s * 0.014, PEG_Y, PEG_Z))
    ])
    return stay


def _folding_peg_parts(prefix, s, x_clevis, y, z, bank_feeler=True):
    x_in = x_clevis + s * 0.006
    x_out = x_clevis + s * 0.094
    xc = 0.5 * (x_in + x_out)
    peg_body = geom.box(f"{prefix}_alloy", (abs(x_out - x_in), 0.032, 0.016), center=(xc, y, z - 0.003))
    geom.bevel(peg_body, 0.0035, segments=2)
    geom.apply_modifiers(peg_body)

    tread = geom.box(f"{prefix}_rubber", (abs(x_out - x_in) * 0.82, 0.030, 0.011),
                     center=(xc + s * 0.005, y, z + 0.009))
    geom.bevel(tread, 0.0025, segments=2)
    geom.apply_modifiers(tread)

    s1 = hw_lib.jis_screw(f"{prefix}_tread_sc1", 0.005, 0.012)
    hw_lib.place(s1, (xc - s * 0.016, y, z - 0.011), (0, 0, -1))
    s2 = hw_lib.jis_screw(f"{prefix}_tread_sc2", 0.005, 0.012)
    hw_lib.place(s2, (xc + s * 0.022, y, z - 0.011), (0, 0, -1))

    pin = hw_lib.dowel_pin(f"{prefix}_clevis_pin", 0.008, 0.034, hollow=False)
    hw_lib.place(pin, (x_clevis + s * 0.004, y, z - 0.017), (0, 0, 1))
    clip = hw_lib.circlip(f"{prefix}_circlip", 0.008, 0.0010, internal=False)
    hw_lib.place(clip, (x_clevis + s * 0.004, y, z - 0.018), (0, 0, -1))

    spring = hw_lib.coil_spring(f"{prefix}_spring", 0.013, 0.0018, 0.015, 4)
    hw_lib.place(spring, (x_clevis + s * 0.004, y, z - 0.008), (0, 0, 1))

    feeler = None
    if bank_feeler:
        feeler = hw_lib.hex_bolt(f"{prefix}_bank_sensor", 0.006, 0.022, flange=False)
        hw_lib.place(feeler, (x_out - s * 0.008, y, z - 0.026), (0, 0, -1))
    return peg_body, tread, s1, s2, pin, clip, spring, feeler


def _rider_footrests():
    for s, idx, fcode, hcode in ((-1, 9, "35063A", "55020A"), (1, 10, "35063", "55020")):
        side = "right" if s < 0 else "left"
        x = s * 0.153
        asm = parts.register_assembly(
            SYSTEM, idx, f"rider_footrest_{side}",
            f"Rider footrest stay, heel guard & peg assembly, {side} (fiche F2131 / F2160)",
            pivot=(x, 0.200, 0.450), explode_dir=(s, 0, 0), explode_dist=0.18,
            spec=f"Die-cast trussed stay ({fcode}) on rubber dampers (92161) with heel guard ({hcode}) & folding peg")
        n = 0

        def add(slug, title, obj, mat, direction, dist, **meta):
            nonlocal n
            n += 1
            geom.smooth(obj, 34)
            parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                     explode_dir=tuple(direction), explode_dist=dist, **meta)

        stay = _trussed_footrest_stay(f"rider_stay_{side}", s)
        add("stay_casting", f"Die-cast trussed footrest bracket ({fcode})", stay, "engine_black", (s, 0, 0), 0.05)

        plug = hw_lib.dowel_pin(f"pivot_cap_{side}", 0.032, 0.006, hollow=False)
        hw_lib.place(plug, (x + s * 0.004, 0.1654, 0.4418), (s, 0, 0))
        add("pivot_cap_plug", "Swingarm pivot decorative cap (92066)", plug, "plastic_black_textured", (s, 0, 0), 0.13)

        for j, (my, mz) in enumerate(((0.154, 0.566), (0.218, 0.365))):
            dmp = hw_lib.bush(f"rf_damp_{side}_{j}", 0.0105, 0.022, 0.014)
            hw_lib.place(dmp, (x - s * 0.007, my, mz), (s, 0, 0))
            add(f"rubber_damper_{j + 1}", f"Footrest bracket rubber damper {j + 1} (92161)", dmp, "rubber", (-s, 0, 0), 0.05)
            col = hw_lib.bush(f"rf_col_{side}_{j}", 0.0102, 0.015, 0.017)
            hw_lib.place(col, (x - s * 0.008, my, mz), (s, 0, 0))
            add(f"mount_collar_{j + 1}", f"Damper steel sleeve collar {j + 1} (92152)", col, "zinc_steel", (s, 0, 0), 0.11)
            mb = hw_lib.socket_bolt(f"rf_bolt_{side}_{j}", 0.010, 0.035)
            hw_lib.place(mb, (x + s * 0.009, my, mz), (s, 0, 0))
            add(f"mount_bolt_{j + 1}", f"Footrest stay mounting bolt {j + 1} (92154, M10 x 1.25 x 35 Allen)",
                mb, "zinc_steel", (s, 0, 0), 0.18)

        hg_outline = [(0.228, 0.510), (0.292, 0.482), (0.285, 0.388), (0.236, 0.382)]
        hguard = geom.prism(f"heel_guard_{side}", hg_outline, x + s * 0.009, 0.003)
        geom.bevel(hguard, 0.0015, segments=2)
        geom.apply_modifiers(hguard)
        add("heel_guard", f"Stamped heel guard plate ({hcode})", hguard, "satin_black_frame", (s, 0.2, 0.2), 0.14)
        for j, (hy, hz) in enumerate(((0.252, 0.486), (0.256, 0.402))):
            hb = hw_lib.button_bolt(f"hg_bolt_{side}_{j}", 0.006, 0.014, flange=True)
            hw_lib.place(hb, (x + s * 0.011, hy, hz), (s, 0, 0))
            add(f"heel_guard_screw_{j + 1}", f"Heel guard button Allen screw {j + 1} (92154A, M6 x 1.0 x 14)",
                hb, "zinc_steel", (s, 0, 0), 0.22)

        peg_b, tread, sc1, sc2, cpin, clip, spr, feeler = _folding_peg_parts(
            f"rider_peg_{side}", s, x + s * 0.010, PEG_Y, PEG_Z, bank_feeler=True)
        add("peg_body", "Cast aluminium folding footpeg (34028A/B)", peg_b, "cast_aluminium", (s, 0, 0), 0.16)
        add("peg_rubber", "Ribbed rubber footpeg damper pad (34028)", tread, "rubber", (0, 0, 1), 0.14)
        add("tread_screw_1", "Footpeg rubber retaining screw 1 (92172, M5 x 0.8 x 12)", sc1, "zinc_steel", (0, 0, -1), 0.13)
        add("tread_screw_2", "Footpeg rubber retaining screw 2 (92172, M5 x 0.8 x 12)", sc2, "zinc_steel", (0, 0, -1), 0.15)
        add("clevis_pin", "Footpeg pivot clevis pin (92043, 8 x 34 mm)", cpin, "zinc_steel", (0, 0, 1), 0.18)
        add("clevis_circlip", "Clevis pin retaining circlip (482)", clip, "zinc_steel", (0, 0, -1), 0.12)
        add("return_spring", "Footpeg torsion return spring (92145)", spr, "spring_steel", (0, 0, 1), 0.11)
        add("bank_sensor_bolt", "Lean bank-angle feeler bolt (92154, M6)", feeler, "zinc_steel", (0, 0, -1), 0.19)


def _passenger_footrests():
    outline = [(0.454, 0.660), (0.556, 0.664), (0.580, 0.555), (0.554, 0.498), (0.502, 0.504), (0.464, 0.582)]
    win = [(0.484, 0.635), (0.542, 0.636), (0.552, 0.562), (0.500, 0.565)]
    py, pz = px_y(463), px_z(610)
    asm = parts.register_assembly(
        SYSTEM, 11, "passenger_footrests",
        "Passenger footrest hangers, detent mechanisms & pegs assembly (fiche F2160)",
        pivot=(0.0, py, pz), explode_dir=(0, 0.3, -1), explode_dist=0.18,
        spec="Left & right pillion hangers with ball-detent folding pegs (34028C/D)")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    for s, side in ((-1, "right"), (1, "left")):
        x = s * 0.130
        plate = geom.prism(f"pillion_hanger_{side}", outline, x, 0.010)
        geom.bevel(plate, 0.003, segments=2)
        geom.apply_modifiers(plate)
        geom.boolean_difference(plate, [geom.prism(f"pil_win_{side}", win, x, 0.030)])
        add(f"hanger_{side}", f"Pillion footrest trussed hanger, {side}", plate, "satin_black_frame", (s, 0, 0), 0.05)

        for j, my in enumerate((0.476, 0.542)):
            mb = hw_lib.socket_bolt(f"pil_mbolt_{side}_{j}", 0.008, 0.025)
            hw_lib.place(mb, (x + s * 0.006, my, 0.654), (s, 0, 0))
            add(f"hanger_bolt_{side}_{j + 1}",
                f"Pillion hanger frame bolt {j + 1}, {side} (M8 x 1.25 x 25 Allen)",
                mb, "zinc_steel", (s, 0, 0), 0.13 + 0.02 * j)

        peg_b, tread, sc1, sc2, cpin, clip, _, _ = _folding_peg_parts(
            f"pillion_peg_{side}", s, x + s * 0.006, py, pz, bank_feeler=False)
        add(f"peg_body_{side}", f"Cast folding pillion peg, {side} (34028C/D)", peg_b, "cast_aluminium", (s, 0, 0), 0.14)
        add(f"peg_rubber_{side}", f"Pillion peg rubber tread, {side} (34028)", tread, "rubber", (0, 0, 1), 0.12)
        add(f"tread_screw_{side}_1", f"Pillion tread screw 1, {side} (92172, M5)", sc1, "zinc_steel", (0, 0, -1), 0.11)
        add(f"tread_screw_{side}_2", f"Pillion tread screw 2, {side} (92172, M5)", sc2, "zinc_steel", (0, 0, -1), 0.13)
        add(f"clevis_pin_{side}", f"Pillion peg clevis pin, {side} (92043B)", cpin, "zinc_steel", (0, 0, 1), 0.16)
        add(f"circlip_{side}", f"Pillion clevis retaining clip, {side} (482A)", clip, "zinc_steel", (0, 0, -1), 0.10)

        dplate = hw_lib.washer(f"pil_detent_plate_{side}", 0.0085, 0.020, 0.002)
        hw_lib.place(dplate, (x + s * 0.012, py, pz + 0.011), (0, 0, 1))
        add(f"detent_plate_{side}", f"Folding detent stop plate, {side} (32085)", dplate, "zinc_steel", (s, 0, 0.4), 0.18)
        dball = hw_lib._uv_sphere(f"pil_ball_{side}", 0.0032, (x + s * 0.018, py, pz - 0.004))
        add(f"detent_ball_{side}", f"Folding detent steel ball, {side} (92140, 6.35 mm)", dball, "bearing_steel", (s, 0, -0.4), 0.20)
        dspr = hw_lib.coil_spring(f"pil_dspr_{side}", 0.0055, 0.0009, 0.012, 5)
        hw_lib.place(dspr, (x + s * 0.021, py, pz - 0.004), (s, 0, 0))
        add(f"detent_spring_{side}", f"Detent compression spring, {side} (92145A)", dspr, "spring_steel", (s, 0, -0.4), 0.24)


# ---------------------------------------------------------------- rear brake pedal, shift linkage & side stand


def _brake_pedal():
    """Rear brake pedal, Nissin rear master cylinder, clevis/cotter linkage, banjo bolt & fluid cup."""
    pivot = Vector((-0.165, PEG_Y + 0.012, PEG_Z - 0.010))
    tip_y, tip_z = 0.032, 0.312
    asm = parts.register_assembly(
        SYSTEM, 12, "brake_pedal",
        "Rear brake pedal, Nissin rear master cylinder & reservoir assembly",
        pivot=tuple(pivot), explode_dir=(-1, -0.4, 0), explode_dist=0.15,
    )

    # 1. Forged brake pedal arm + serrated toe plate + pushrod bellcrank ear
    arm = geom.join([
        geom.tube("bp_arm", [tuple(pivot), (-0.172, (PEG_Y + tip_y) / 2, (PEG_Z + tip_z) / 2 - 0.018),
                             (-0.180, tip_y, tip_z)], 0.0072, segments=12),
        geom.box("bp_toe_plate", (0.032, 0.026, 0.006), center=(-0.194, tip_y, tip_z)),
        geom.cylinder("bp_piv_boss", 0.013, 0.018, segments=20, axis="X", center=tuple(pivot)),
        geom.box("bp_clevis_ear", (0.006, 0.016, 0.030), center=(-0.156, pivot.y + 0.026, pivot.z + 0.014)),
    ], "forged_brake_pedal")
    _comp(asm, 1, "forged_brake_pedal", "Forged steel rear brake pedal (43001)",
          arm, "satin_black_frame", (-1, 0, 0), 0.05)

    # 2 & 3. Shouldered pivot bolt + washer & pedal return spring
    pb = hw_lib.place(hw_lib.socket_bolt("bp_piv_bolt", 0.010, 0.032),
                      pivot + Vector((-0.010, 0, 0)), (-1, 0, 0))
    _comp(asm, 2, "pedal_pivot_bolt", "Brake pedal shouldered Allen pivot bolt M10 (92154)",
          pb, "zinc_steel", (-1, 0, 0), 0.12, torque_nm=25)

    rspr = hw_lib.place(hw_lib.coil_spring("bp_ret_spring", 0.014, 0.0020, 0.038, 8),
                        pivot + Vector((-0.004, 0.006, 0.018)), (0, 0.3, 1))
    _comp(asm, 3, "pedal_return_spring", "Brake pedal tension return spring (92145)",
          rspr, "spring_steel", (-1, 0, 0.4), 0.09)

    # 4..6. Vertical Nissin rear brake master cylinder (43015) + 2x M6x20 Allen mounting bolts
    rmc_c = Vector((-0.146, pivot.y + 0.028, pivot.z + 0.092))
    rmc = geom.join([
        geom.cylinder("rmc_cylinder", 0.014, 0.068, segments=24, axis="Z", center=tuple(rmc_c)),
        geom.box("rmc_ears", (0.012, 0.052, 0.016), center=tuple(rmc_c + Vector((-0.004, 0, -0.014)))),
        geom.cylinder("rmc_dust_boot", 0.011, 0.018, segments=18, axis="Z",
                      center=tuple(rmc_c + Vector((0, 0, -0.042)))),
    ], "nissin_rear_mc")
    _comp(asm, 4, "rear_master_cylinder", "Nissin vertical rear brake master cylinder (43015)",
          rmc, "cast_aluminium", (-1, 0.2, 0.4), 0.07)

    n = 5
    for b_i, dy in enumerate((-0.019, 0.019), start=1):
        bp = rmc_c + Vector((-0.011, dy, -0.014))
        mb = hw_lib.place(hw_lib.socket_bolt(f"rmc_bolt_{b_i}", 0.006, 0.020), bp, (-1, 0, 0))
        _comp(asm, n, f"master_mount_bolt_{b_i}", f"Rear master cylinder Allen bolt M6x20 #{b_i}",
              mb, "zinc_steel", (-1, 0, 0), 0.13, torque_nm=10)
        n += 1

    # 7. Pushrod, U-clevis, clevis pin & split cotter pin!
    clev_p = Vector((-0.152, pivot.y + 0.028, pivot.z + 0.028))
    push = geom.join([
        hw_lib.place(hw_lib.threaded_shank("rmc_pushrod", 0.006, 0.026), clev_p + Vector((0, 0, 0.028)), (0, 0, 1)),
        hw_lib.place(hw_lib.nut("rmc_jam_nut", 0.006), clev_p + Vector((0, 0, 0.012)), (0, 0, 1)),
        geom.box("rmc_clevis", (0.014, 0.014, 0.020), center=tuple(clev_p + Vector((0, 0, 0.004)))),
        hw_lib.place(hw_lib.dowel_pin("rmc_clev_pin", 0.006, 0.020, hollow=False),
                     clev_p + Vector((-0.010, 0, 0)), (1, 0, 0)),
    ], "rmc_pushrod_clevis")
    _comp(asm, n, "pushrod_clevis_assembly", "Threaded master pushrod, jam nut, U-clevis & pin",
          push, "zinc_steel", (-1, 0, -0.3), 0.08)
    n += 1

    cotter = hw_lib.place(hw_lib.cotter_pin("rmc_cotter", 0.002, 0.016),
                          clev_p + Vector((0.009, 0, 0.006)), (0, 0, 1))
    _comp(asm, n, "clevis_cotter_pin", "Rear master clevis split cotter pin (550)",
          cotter, "zinc_steel", (1, 0, 0), 0.08)
    n += 1

    # 9..11. Hollow cross-drilled M10 banjo bolt + 2 copper crush washers on top of rear master cylinder
    bj_p = rmc_c + Vector((0, 0, 0.034))
    cw1 = hw_lib.place(hw_lib.washer("rmc_cw1", 0.0102, 0.0155, 0.0015), bj_p, (0, 0, 1))
    cw2 = hw_lib.place(hw_lib.washer("rmc_cw2", 0.0102, 0.0155, 0.0015),
                       bj_p + Vector((0, 0, 0.011)), (0, 0, 1))
    _comp(asm, n, "banjo_copper_washers", "2 x Rear master copper crush washers 10x15.5 (43067)",
          geom.join([cw1, cw2], "rmc_cwashers"), "copper_washer", (0, 0, 1), 0.09)
    n += 1

    bj = hw_lib.place(hw_lib.banjo_bolt("rmc_banjo", 0.010, 0.022),
                      bj_p + Vector((0, 0, 0.0126)), (0, 0, 1))
    _comp(asm, n, "hydraulic_banjo_bolt", "Hollow cross-drilled rear brake banjo bolt M10x1.25",
          bj, "zinc_steel", (0, 0, 1), 0.13, torque_nm=25)
    n += 1

    # 11 & 12. Translucent remote rear brake fluid reservoir cup + cap + M6 mount bolt
    res_p = Vector((-0.132, 0.305, 0.545))
    cup = geom.cylinder("rmc_res_cup", 0.019, 0.036, segments=24, axis="Z", center=tuple(res_p))
    rcap = geom.cylinder("rmc_res_cap", 0.021, 0.009, segments=24, axis="Z",
                         center=tuple(res_p + Vector((0, 0, 0.022))))
    rcap_dot4 = hw_lib.place_planar(
        hw_lib.embossed_label("rmc_dot4_stamp", "DOT 4", char_h=0.0036, stroke_w=0.00058, relief=0.00050),
        res_p + Vector((0, 0, 0.0265)), (0, 0, 1), (0, -1, 0),
    )
    _comp(asm, n, "remote_fluid_reservoir", "Translucent rear brake fluid reservoir cup (43078)",
          cup, "coolant_tank", (-1, 0, 0.3), 0.09)
    n += 1

    rb = hw_lib.place(hw_lib.hex_bolt("rmc_res_bolt", 0.006, 0.014, flange=True),
                      res_p + Vector((-0.020, -0.014, 0.006)), (-1, 0, 0))
    _comp(asm, n, "reservoir_cap_and_bolt", "Rear fluid reservoir DOT 4 cap & M6 stay bolt",
          geom.join([rcap, rcap_dot4, rb], "rmc_cap_bolt"), "plastic_black_textured", (-1, 0, 0.4), 0.13)


def _gear_lever():
    """Forged left gear shift pedal, rubber toe pad, twin-Heim hexagonal shift rod, LH/RH jam nuts,
    and splined gearbox shift-spindle clamp arm + pinch bolt."""
    pivot = Vector((0.165, PEG_Y + 0.012, PEG_Z - 0.010))
    tip_y, tip_z = 0.038, 0.340
    asm = parts.register_assembly(
        SYSTEM, 13, "gear_lever",
        "Gear change pedal, twin-Heim tie-rod & shift spindle arm assembly",
        pivot=tuple(pivot), explode_dir=(1, -0.4, 0), explode_dist=0.15,
        spec=refs.DATA["drivetrain"]["transmission"],
    )

    arm = geom.join([
        geom.tube("gl_arm", [tuple(pivot), (0.172, (PEG_Y + tip_y) / 2, (PEG_Z + tip_z) / 2 - 0.012),
                             (0.180, tip_y, tip_z)], 0.0068, segments=12),
        geom.cylinder("gl_piv_boss", 0.0125, 0.018, segments=20, axis="X", center=tuple(pivot)),
        geom.box("gl_link_ear", (0.006, 0.015, 0.028), center=(0.162, pivot.y - 0.004, pivot.z - 0.022)),
    ], "forged_shift_pedal")
    _comp(asm, 1, "forged_shift_pedal", "Forged alloy gear shift pedal (13242)",
          arm, "cast_aluminium", (1, 0, 0), 0.05)

    toe = geom.cylinder("gl_rubber_toe", 0.011, 0.042, segments=18, axis="X",
                        center=(0.198, tip_y, tip_z))
    _comp(asm, 2, "rubber_toe_sleeve", "Ribbed rubber gear-lever toe sleeve (92075)",
          toe, "rubber", (1, 0, 0), 0.10)

    pb = hw_lib.place(hw_lib.socket_bolt("gl_piv_bolt", 0.008, 0.028),
                      pivot + Vector((0.010, 0, 0)), (1, 0, 0))
    _comp(asm, 3, "pedal_pivot_bolt", "Shift pedal shouldered Allen pivot bolt M8 (92154)",
          pb, "zinc_steel", (1, 0, 0), 0.13, torque_nm=22)

    # Shift spindle position matches parts/engine.py _sprocket_cover(): (oy + 0.056, oz - 0.058)
    oy, oz = refs.OUTPUT_SHAFT
    spindle = Vector((0.125, oy + 0.056, oz - 0.058))
    p_rear = Vector((0.156, pivot.y - 0.004, pivot.z - 0.026))
    p_front = spindle + Vector((0.018, 0.002, -0.028))
    rod_dir = (p_front - p_rear).normalized()

    # Hexagonal shift tie-rod + LH/RH M6 jam nuts + front & rear spherical Heim ball joints
    rod_len = (p_front - p_rear).length - 0.036
    tie_rod = geom.cylinder_between("gl_hex_rod", p_rear + rod_dir * 0.018,
                                    p_front - rod_dir * 0.018, 0.0046, segments=6)
    _comp(asm, 4, "hex_shift_tie_rod", "Turned hexagonal M6 LH/RH shift linkage tie-rod (39111)",
          tie_rod, "zinc_steel", (1, 0, -0.3), 0.08)

    n = 5
    for end_name, pt, sign in (("rear", p_rear, 1), ("front", p_front, -1)):
        heim = geom.join([
            hw_lib._uv_sphere(f"gl_heim_head_{end_name}", 0.0085, tuple(pt)),
            geom.cylinder_between(f"gl_heim_neck_{end_name}", pt, pt + rod_dir * (sign * 0.018),
                                  0.0045, segments=12),
            hw_lib.place(hw_lib.hex_bolt(f"gl_heim_stud_{end_name}", 0.006, 0.018, flange=True),
                         pt + Vector((0.008, 0, 0)), (1, 0, 0)),
        ], f"gl_heim_{end_name}")
        _comp(asm, n, f"heim_ball_joint_{end_name}",
              f"Spherical M6 rod-end ball joint & dust seal, {end_name}",
              heim, "zinc_steel", (1, 0, -0.2), 0.11)
        n += 1

        jnut = hw_lib.place(hw_lib.nut(f"gl_jam_{end_name}", 0.006),
                            pt + rod_dir * (sign * 0.018), rod_dir * sign)
        _comp(asm, n, f"tie_rod_jam_nut_{end_name}",
              f"Shift rod M6 jam locknut ({'LH' if end_name == 'front' else 'RH'} thread)",
              jnut, "zinc_steel", (1, 0, -0.2), 0.09)
        n += 1

    # Splined shift-spindle clamp arm + M6x20 pinch bolt
    s_arm = geom.box("gl_spindle_arm", (0.014, 0.018, 0.044),
                     center=tuple(spindle + Vector((0.014, 0.001, -0.012))))
    geom.bevel(s_arm, 0.003, segments=2)
    geom.apply_modifiers(s_arm)
    geom.boolean_difference(s_arm, [
        geom.cylinder("gl_sp_bore", 0.0065, 0.030, segments=18, axis="X",
                      center=tuple(spindle + Vector((0.014, 0, 0)))),
    ])
    _comp(asm, n, "splined_shift_arm", "Splined gearbox shift-spindle pinch arm (13161)",
          s_arm, "zinc_steel", (1, 0, 0), 0.09)
    n += 1

    pinch = hw_lib.place(hw_lib.hex_bolt("gl_pinch_bolt", 0.006, 0.020, flange=True),
                         spindle + Vector((0.014, 0.012, 0.006)), (0, 1, 0))
    _comp(asm, n, "spindle_pinch_bolt", "Shift-spindle clamp pinch bolt M6x20 (92154)",
          pinch, "zinc_steel", (0, 1, 0), 0.13, torque_nm=12)


def _side_stand():
    """Forged side stand (34011), clevis pivot bolt & rear M10 locknut, inner & outer concentric
    return springs, and rotary ignition safety cut-out switch + M6 bolt."""
    pivot = Vector((0.125, 0.115, 0.295))
    foot = Vector((0.138, 0.395, 0.268))
    asm = parts.register_assembly(
        SYSTEM, 14, "side_stand",
        "Forged side stand, concentric springs & safety cut-out switch (34011)",
        pivot=tuple(pivot), explode_dir=(1, 0, -0.5), explode_dist=0.15,
    )

    leg = geom.join([
        geom.cylinder_between("ss_leg", pivot, foot, 0.011, segments=16),
        geom.box("ss_foot_pad", (0.034, 0.052, 0.008), center=tuple(foot + Vector((0.004, 0.012, -0.007)))),
        geom.box("ss_clevis", (0.024, 0.028, 0.026), center=tuple(pivot)),
        geom.tube("ss_toe_tang", [tuple(pivot + (foot - pivot) * 0.55),
                                  tuple(pivot + (foot - pivot) * 0.55 + Vector((0.038, 0.008, 0.024)))],
                  0.0042, segments=10),
    ], "forged_side_stand")
    _comp(asm, 1, "forged_side_stand", "Forged steel side-stand leg & foot plate (34011)",
          leg, "satin_black_frame", (0, 0.2, -1), 0.05)

    brkt = geom.box("ss_frame_ear", (0.012, 0.038, 0.038),
                    center=tuple(pivot + Vector((-0.002, -0.006, 0.014))))
    geom.bevel(brkt, 0.003, segments=2)
    geom.apply_modifiers(brkt)
    _comp(asm, 2, "frame_mount_bracket", "Welded frame side-stand clevis lug",
          brkt, "satin_black_frame", (-1, 0, 0), 0.03)

    p_bolt = hw_lib.place(hw_lib.hex_bolt("ss_piv_bolt", 0.010, 0.038, flange=True),
                          pivot + Vector((0.014, 0, 0)), (1, 0, 0))
    _comp(asm, 3, "stand_pivot_bolt", "Side-stand shouldered pivot bolt M10x38 (92154)",
          p_bolt, "zinc_steel", (1, 0, 0), 0.10, torque_nm=44)

    p_nut = hw_lib.place(hw_lib.nut("ss_piv_nut", 0.010, flange=True, lock=True),
                         pivot + Vector((-0.015, 0, 0)), (-1, 0, 0))
    _comp(asm, 4, "pivot_lock_nut", "Side-stand rear self-locking nut M10 (92210)",
          p_nut, "zinc_steel", (-1, 0, 0), 0.10, torque_nm=44)

    spr_a = pivot + Vector((0.015, 0.012, 0.018))
    spr_dir = (foot - pivot).normalized()
    outer_spr = hw_lib.place(hw_lib.coil_spring("ss_outer_spr", 0.016, 0.0024, 0.088, 16), spr_a, spr_dir)
    _comp(asm, 5, "outer_return_spring", "Side-stand primary outer return spring (92145)",
          outer_spr, "spring_steel", (1, 0, -0.4), 0.08)

    inner_spr = hw_lib.place(hw_lib.coil_spring("ss_inner_spr", 0.010, 0.0016, 0.084, 18),
                             spr_a + spr_dir * 0.002, spr_dir)
    _comp(asm, 6, "inner_return_spring", "Side-stand secondary inner safety spring (92145A)",
          inner_spr, "spring_steel", (1, 0, -0.4), 0.11)

    sw_c = pivot + Vector((0.022, 0.0, 0.002))
    sw = geom.cylinder("ss_cutout_sw", 0.019, 0.014, segments=22, axis="X", center=tuple(sw_c))
    _comp(asm, 7, "safety_cutout_switch", "Rotary side-stand ignition cut-out switch (27010)",
          sw, "plastic_black_textured", (1, 0, 0), 0.14)

    sw_b = hw_lib.place(hw_lib.hex_bolt("ss_sw_bolt", 0.006, 0.020, flange=True),
                        sw_c + Vector((0.008, -0.013, 0.008)), (1, 0, 0))
    _comp(asm, 8, "switch_mount_bolt", "Side-stand switch flange bolt M6x20 (92154)",
          sw_b, "zinc_steel", (1, 0, 0), 0.18, torque_nm=9)
