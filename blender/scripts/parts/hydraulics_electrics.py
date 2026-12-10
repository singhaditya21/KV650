"""SYS-C & SYS-F hydraulic brake circuits, Bosch 9.1MB ABS modulator, Bowden control
cables, stick-coil ignition, 18-pole charging stator, starter motor, battery & ECU (100x grade).

Completes the fluid, control and electrical subsystems connecting the existing
master cylinders, calipers, clutch, throttle bodies, generator and cylinder head:
  - SYS-C_13_abs_modulator:     Bosch 9.1MB 2-channel ABS hydraulic modulator, DC pump
                                motor, 4x M10x1.0 steel flare fittings, hardlines & mounts
  - SYS-C_14_front_brake_lines: Front hydraulic brake hoses, lower-yoke splitter block,
                                over-fender crossover hose & 4x crimped stainless M10
                                banjo eyes seated between the copper washers on SYS-F_04,
                                SYS-C_05 and SYS-C_06
  - SYS-C_15_rear_brake_lines:  Rear hydraulic brake hoses & 2x crimped stainless M10
                                banjo eyes seated on SYS-F_12 and SYS-C_11
  - SYS-F_16_ignition_coils:    2x Denso 21171 direct pencil stick-coils seated over the
                                NGK CR9EIA-9 spark plugs in the cylinder head wells
  - SYS-F_17_stator_and_starter: 18-pole copper-wound 3-phase generator stator (21003) +
                                crankshaft pulser coil (59026) + 12V starter motor (21163)
                                & starter reduction idle gear (16085)
  - SYS-F_18_battery_and_ecu:   YTX12-BS 12V AGM battery (26012), Denso 32-bit ECU (21175),
                                finned MOSFET regulator/rectifier (21066) & left-frame
                                disc horn (27003)
  - SYS-F_19_control_cables:    Clutch Bowden cable (54011) & dual pull/return throttle
                                Bowden cables (54012) with adjuster barrels & locknuts
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, hardware as hw_lib, materials, parts, refs
from kv650.surface import px_y, px_z

SYS_C = "SYS-C"
SYS_F = "SYS-F"

CRANK = Vector((0.0, *refs.CRANK))
TILT = math.radians(refs.CYLINDER_TILT_DEG)
CYL_AXIS = Vector((0.0, -math.sin(TILT), math.cos(TILT)))
CYL_FWD = Vector((0.0, -math.cos(TILT), -math.sin(TILT)))
PITCH = 0.093

CLAMP = Vector((0.0, -0.360, 1.030))
BAR_END = Vector((0.390, px_y(845), px_z(268)))


def build():
    _abs_modulator()
    _front_brake_lines()
    _rear_brake_lines()
    _ignition_coils()
    _stator_and_starter()
    _battery_ecu_and_horn()
    _control_cables()


def _comp(asm, idx, slug, title, obj, mat_name, direction=(0, 0, 1), dist=0.06, **meta):
    geom.smooth(obj, 34)
    return parts.register_component(
        asm, idx, slug, title, obj,
        material=materials.get(mat_name) if mat_name else None,
        explode_dir=tuple(direction), explode_dist=dist, **meta,
    )


def _bar_point(s, t):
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


def _banjo_eye(name, center, bolt_axis, hose_dir, thickness=0.0092):
    """Machined stainless hydraulic M10 banjo eye + crimped hose ferrule collar."""
    ax = Vector(bolt_axis).normalized()
    hd = Vector(hose_dir).normalized()
    eye = hw_lib.place(hw_lib.washer(f"{name}_ring", 0.0102, 0.0185, thickness),
                       Vector(center) - ax * (0.5 * thickness), ax)
    neck_start = Vector(center) + hd * 0.0085
    neck = geom.cylinder_between(f"{name}_ferrule", neck_start, neck_start + hd * 0.018, 0.0052, segments=14)
    return geom.join([eye, neck], name)


# ---------------------------------------------------------------- SYS-C_13..15: Bosch 9.1MB ABS & hydraulic lines


ABS_POS = Vector((-0.045, 0.215, 0.675))


def _abs_modulator():
    """Bosch 9.1MB 2-channel ABS hydraulic modulator under the front of the rider seat (16082)."""
    asm = parts.register_assembly(
        SYS_C, 13, "abs_modulator",
        "Bosch 9.1MB 2-channel ABS hydraulic modulator & hardlines (16082)",
        pivot=tuple(ABS_POS), explode_dir=(-0.4, 0, 1), explode_dist=0.22,
        spec="Bosch 9.1MB 2-channel independent front/rear ABS",
    )

    # 1. Anodised extruded aluminium 4-valve hydraulic block
    block = geom.box("abs_valve_block", (0.068, 0.052, 0.064), center=tuple(ABS_POS))
    geom.bevel(block, 0.004, segments=2)
    geom.apply_modifiers(block)
    _comp(asm, 1, "hydraulic_valve_block",
          "Anodised 4-solenoid Bosch 9.1MB ABS hydraulic block (16082)",
          block, "cast_aluminium", (0, 0, 1), 0.05)

    # 2. Cylindrical 12V return pump motor + 18-pin ECU housing
    pump = geom.cylinder("abs_pump_motor", 0.022, 0.042, segments=28, axis="Y",
                         center=tuple(ABS_POS + Vector((0.0, 0.046, -0.004))))
    ecu = geom.box("abs_ecu_header", (0.064, 0.024, 0.058),
                   center=tuple(ABS_POS + Vector((0.0, -0.036, 0.0))))
    geom.bevel(ecu, 0.003, segments=2)
    geom.apply_modifiers(ecu)
    _comp(asm, 2, "abs_pump_motor", "12V high-pressure ABS scavenger pump motor",
          pump, "black_anodised", (0, 1, 0), 0.08)
    _comp(asm, 3, "abs_controller_plug", "Integrated ABS controller & 18-pin waterproof header",
          ecu, "plastic_black_textured", (0, -1, 0), 0.08)

    # 4..7. 4x M10x1.0 steel brake-pipe flare nuts (Front MC in, Front Caliper out, Rear MC in, Rear Caliper out)
    port_offsets = [
        (-0.020, -0.012, "front_inlet_flare_nut", "ABS front master-cylinder M10x1.0 flare nut"),
        (-0.020, 0.012, "front_outlet_flare_nut", "ABS front caliper-circuit M10x1.0 flare nut"),
        (0.020, -0.012, "rear_inlet_flare_nut", "ABS rear master-cylinder M10x1.0 flare nut"),
        (0.020, 0.012, "rear_outlet_flare_nut", "ABS rear caliper-circuit M10x1.0 flare nut"),
    ]
    n = 4
    for dx, dy, f_slug, f_title in port_offsets:
        fp = ABS_POS + Vector((dx, dy, 0.032))
        fn = hw_lib.place(hw_lib.hex_bolt(f_slug, 0.010, 0.014, flange=False, af=0.011), fp + Vector((0, 0, 0.006)), (0, 0, 1))
        _comp(asm, n, f_slug, f_title, fn, "zinc_steel", (0, 0, 1), 0.12, torque_nm=16)
        n += 1

    # 8..10. Stamped rubber-isolated frame carrier tray + 2x grommets + 2x M6x20 flange bolts
    tray = geom.box("abs_mount_tray", (0.082, 0.068, 0.005),
                    center=tuple(ABS_POS + Vector((0, 0, -0.035))))
    _comp(asm, n, "isolation_carrier_bracket", "Stamped steel ABS modulator bracket & dampers (11056)",
          tray, "satin_black_frame", (0, 0, -1), 0.05)
    n += 1

    for b_i, dx in enumerate((-0.034, 0.034), start=1):
        bp = ABS_POS + Vector((dx, 0.0, -0.038))
        grom = hw_lib.place(hw_lib.bush(f"abs_grom_{b_i}", 0.0065, 0.016, 0.009), bp, (0, 0, 1))
        mb = hw_lib.place(hw_lib.hex_bolt(f"abs_mbolt_{b_i}", 0.006, 0.020, flange=True),
                          bp - Vector((0, 0, 0.002)), (0, 0, -1))
        _comp(asm, n, f"bracket_mount_bolt_{b_i}",
              f"ABS bracket rubber grommet & M6x20 flange bolt #{b_i} (92154)",
              geom.join([grom, mb], f"abs_mnt_{b_i}"), "zinc_steel", (0, 0, -1), 0.10, torque_nm=9)
        n += 1


def _front_caliper_inlet(side):
    x = side * 0.0665
    angle, span = 16.0, 58.0
    r_out, s_out = 0.163, 0.030
    ti = math.radians(angle + span * 0.12)
    ri = Vector((0.0, math.cos(ti), math.sin(ti)))
    axle = Vector(refs.FRONT_AXLE)
    inlet = axle + Vector((x + side * s_out * 0.55, 0, 0)) + ri * r_out
    return inlet, ri


def _front_brake_lines():
    """Front hydraulic brake hoses & stainless crimped M10 banjo eyes connecting SYS-F_04 front
    master cylinder -> SYS-C_13 Bosch ABS unit -> SYS-C_05 right front caliper -> SYS-C_06 left caliper."""
    c_mc = _bar_point(-1, 0.58)
    mc_banjo = c_mc + Vector((0.027 + 0.0062, -0.016, 0.004))
    inlet_r, ri_r = _front_caliper_inlet(-1)
    inlet_l, ri_l = _front_caliper_inlet(+1)
    cal_r_eye = inlet_r + ri_r * 0.0068
    cal_l_eye = inlet_l + ri_l * 0.0068
    yoke_split = Vector((-0.072, -0.455, 0.775))

    asm = parts.register_assembly(
        SYS_C, 14, "front_brake_lines",
        "Front hydraulic brake hoses, banjo fittings & splitter assembly (43095)",
        pivot=tuple(yoke_split), explode_dir=(-0.5, -1, 0.2), explode_dist=0.18,
    )

    # 1. Master cylinder -> lower-yoke junction -> under-tank hardline to ABS front inlet
    mc_hose = geom.tube("fbl_mc_hose", [
        tuple(mc_banjo + Vector((0, -0.018, -0.010))),
        (-0.165, -0.355, 1.020),
        (-0.088, -0.435, 0.865),
        tuple(yoke_split),
        (-0.075, -0.220, 0.815),
        tuple(ABS_POS + Vector((-0.020, -0.012, 0.044))),
    ], 0.0048, segments=10)
    _comp(asm, 1, "master_to_abs_line",
          "Front brake master-to-ABS reinforced hydraulic line (43095)",
          mc_hose, "braided_hose", (-0.4, -1, 0.4), 0.06)

    # 2. ABS front outlet -> lower-yoke manifold -> right front caliper
    feed_hose = geom.tube("fbl_cal_r_hose", [
        tuple(ABS_POS + Vector((-0.020, 0.012, 0.044))),
        (-0.082, -0.210, 0.800),
        tuple(yoke_split + Vector((-0.012, 0, -0.010))),
        (-0.105, -0.545, 0.620),
        (-0.098, -0.585, 0.505),
        tuple(cal_r_eye + Vector((0, 0.016, 0.018))),
    ], 0.0048, segments=10)
    _comp(asm, 2, "abs_to_right_caliper_hose",
          "ABS-to-right-caliper high-pressure hydraulic brake hose (43095A)",
          feed_hose, "braided_hose", (-1, -0.4, 0), 0.08)

    # 3. Right-to-left over-fender bridge crossover hose
    axle = Vector(refs.FRONT_AXLE)
    bridge_hose = geom.tube("fbl_crossover_hose", [
        tuple(cal_r_eye + Vector((-0.004, 0.012, 0.018))),
        (-0.086, axle.y + 0.036, axle.z + 0.245),
        (0.0, axle.y + 0.018, axle.z + 0.338),
        (0.086, axle.y + 0.036, axle.z + 0.245),
        tuple(cal_l_eye + Vector((0.004, 0.012, 0.018))),
    ], 0.0048, segments=10)
    _comp(asm, 3, "caliper_crossover_hose",
          "Over-fender right-to-left front caliper crossover brake hose (43095B)",
          bridge_hose, "braided_hose", (0, -0.4, 1), 0.10)

    # 4..6. Crimped stainless steel M10 banjo eyes seated directly on the M10 banjo bolts
    eye_mc = _banjo_eye("fbl_eye_mc", mc_banjo, (1, 0, 0), (0.2, -0.6, -0.7))
    _comp(asm, 4, "master_banjo_fitting",
          "Front master crimped stainless M10 banjo fitting",
          eye_mc, "stainless_steel", (1, 0, 0), 0.09)

    eye_r = _banjo_eye("fbl_eye_r", cal_r_eye, ri_r, (-0.1, 0.4, 0.9))
    _comp(asm, 5, "right_caliper_banjo_fitting",
          "Right front caliper crimped stainless M10 banjo fitting",
          eye_r, "stainless_steel", tuple(ri_r), 0.10)

    eye_l = _banjo_eye("fbl_eye_l", cal_l_eye, ri_l, (0.1, 0.4, 0.9))
    _comp(asm, 6, "left_caliper_banjo_fitting",
          "Left front caliper crimped stainless M10 banjo fitting",
          eye_l, "stainless_steel", tuple(ri_l), 0.10)

    # 7 & 8. Lower-yoke 2-way rubber/steel hose manifold clamp + M6x16 flange bolt
    clamp = geom.box("fbl_yoke_clamp", (0.028, 0.024, 0.022), center=tuple(yoke_split))
    geom.bevel(clamp, 0.003, segments=2)
    geom.apply_modifiers(clamp)
    _comp(asm, 7, "lower_yoke_hose_clamp", "Lower-yoke front brake hose guide clamp (92173)",
          clamp, "satin_black_frame", (-1, -0.5, 0), 0.07)

    cb = hw_lib.place(hw_lib.hex_bolt("fbl_clamp_bolt", 0.006, 0.016, flange=True),
                      yoke_split + Vector((0, -0.013, 0)), (0, -1, 0))
    _comp(asm, 8, "hose_clamp_bolt", "Brake hose manifold flange bolt M6x16 (130)",
          cb, "zinc_steel", (0, -1, 0), 0.12, torque_nm=9)


def _rear_brake_lines():
    """Rear hydraulic brake lines & crimped stainless M10 banjo eyes connecting SYS-F_12 rear master
    cylinder -> SYS-C_13 Bosch ABS unit -> along right swingarm spar -> SYS-C_11 rear caliper."""
    rmc_banjo = Vector((-0.146, 0.240, 0.432 + 0.039))
    axle = Vector(refs.REAR_AXLE)
    angle, span = 75.0, 48.0
    ti = math.radians(angle - span * 0.22)
    ri = Vector((0.0, math.cos(ti), math.sin(ti)))
    rcal_inlet = axle + Vector((-0.0725 - 0.026 * 0.52, 0, 0)) + ri * 0.135
    rcal_eye = rcal_inlet + ri * 0.0068

    asm = parts.register_assembly(
        SYS_C, 15, "rear_brake_lines",
        "Rear hydraulic brake hoses & crimped banjo fittings (43095C)",
        pivot=(-0.135, 0.420, 0.480), explode_dir=(-1, 0.2, 0.3), explode_dist=0.16,
    )

    in_hose = geom.tube("rbl_mc_to_abs", [
        tuple(rmc_banjo + Vector((0.014, 0.008, 0.008))),
        (-0.115, 0.255, 0.545),
        (-0.065, 0.235, 0.640),
        tuple(ABS_POS + Vector((0.020, -0.012, 0.044))),
    ], 0.0046, segments=10)
    _comp(asm, 1, "rear_master_to_abs_line",
          "Rear master-to-ABS reinforced hydraulic brake line (43095C)",
          in_hose, "braided_hose", (-1, 0, 0.2), 0.06)

    out_hose = geom.tube("rbl_abs_to_cal", [
        tuple(ABS_POS + Vector((0.020, 0.012, 0.044))),
        (-0.072, 0.280, 0.610),
        (-0.122, 0.335, 0.480),
        (-0.122, 0.515, 0.460),
        tuple(rcal_eye + Vector((-0.004, -0.022, 0.012))),
    ], 0.0046, segments=10)
    _comp(asm, 2, "abs_to_rear_caliper_hose",
          "ABS-to-rear-caliper swingarm hydraulic brake hose (43095D)",
          out_hose, "braided_hose", (-1, 0.2, 0.3), 0.08)

    eye_rmc = _banjo_eye("rbl_eye_rmc", rmc_banjo, (0, 0, 1), (0.5, 0.3, 0.8))
    _comp(asm, 3, "rear_master_banjo_fitting",
          "Rear master cylinder crimped stainless M10 banjo fitting",
          eye_rmc, "stainless_steel", (0, 0, 1), 0.09)

    eye_rcal = _banjo_eye("rbl_eye_rcal", rcal_eye, ri, (-0.1, -0.8, 0.5))
    _comp(asm, 4, "rear_caliper_banjo_fitting",
          "Rear caliper crimped stainless M10 banjo fitting",
          eye_rcal, "stainless_steel", tuple(ri), 0.10)


# ---------------------------------------------------------------- SYS-F_16..19: ignition, charging, ECU & cables


def _ignition_coils():
    """2x Denso 21171 direct pencil stick-coils seated atop the NGK CR9EIA-9 spark plugs."""
    piv = CRANK + CYL_AXIS * 0.295
    asm = parts.register_assembly(
        SYS_F, 16, "ignition_coils",
        "Direct Denso stick-coil ignition assembly & sub-harness (21171)",
        pivot=tuple(piv), explode_dir=tuple(CYL_AXIS), explode_dist=0.26,
    )

    n = 1
    tops = []
    for s, side in ((-1, "right"), (1, "left")):
        cx = s * PITCH / 2
        plug_tip = CRANK + CYL_AXIS * 0.242 + Vector((cx, 0, 0))
        coil_top = CRANK + CYL_AXIS * 0.322 + Vector((cx, 0, 0))
        tops.append(coil_top)
        shaft = geom.cylinder_between(f"stick_coil_shaft_{side}", plug_tip, coil_top, 0.0095, segments=20)
        head = hw_lib.place(geom.cylinder(f"stick_coil_head_{side}", 0.0175, 0.018, segments=22, axis="Z"),
                            coil_top - CYL_AXIS * 0.006, CYL_AXIS)
        conn = geom.box(f"stick_coil_conn_{side}", (0.016, 0.024, 0.014),
                        center=tuple(coil_top - CYL_FWD * 0.018 + CYL_AXIS * 0.004))
        coil = geom.join([shaft, head, conn], f"stick_coil_{side}_21171")
        _comp(asm, n, f"stick_coil_{side}",
              f"Denso direct pencil ignition stick-coil, {side} (21171)",
              coil, "plastic_black_textured", tuple(CYL_AXIS), 0.14)
        n += 1

        seal = hw_lib.place(hw_lib.oil_seal(f"coil_well_seal_{side}", 0.018, 0.029, 0.009),
                            CRANK + CYL_AXIS * 0.304 + Vector((cx, 0, 0)), CYL_AXIS)
        _comp(asm, n, f"spark_well_boot_{side}",
              f"Stick-coil silicone water-seal boot, {side} (92093)",
              seal, "rubber", tuple(CYL_AXIS), 0.09)
        n += 1

    loom = geom.tube("ignition_sub_loom", [
        tuple(tops[0] - CYL_FWD * 0.026),
        tuple((tops[0] + tops[1]) * 0.5 - CYL_FWD * 0.036 + CYL_AXIS * 0.012),
        tuple(tops[1] - CYL_FWD * 0.026),
        (0.045, 0.080, 0.720),
    ], 0.0042, segments=8)
    _comp(asm, n, "primary_ignition_loom", "2-channel primary ignition sub-harness & connectors (26031)",
          loom, "rubber", (0, 0.5, 1), 0.18)


def _stator_and_starter():
    """18-pole copper-wound 3-phase generator stator (21003) + pulser pickup coil (59026) inside
    SYS-D_06 left cover, plus 12V brushed electric starter motor (21163) & reduction gear behind block."""
    gen_c = Vector((0.128, refs.CRANK[0], refs.CRANK[1]))
    asm = parts.register_assembly(
        SYS_F, 17, "stator_and_starter",
        "18-pole charging stator, pickup sensor & 12V starter motor (21003 / 21163)",
        pivot=tuple(gen_c), explode_dir=(1, 0, 0.2), explode_dist=0.24,
    )

    # 1. Laminated silicon-steel 18-pole stator core + copper windings
    core = hw_lib.place(hw_lib.washer("stator_core", 0.044, 0.068, 0.018), gen_c - Vector((0.009, 0, 0)), (1, 0, 0))
    poles = []
    for k in range(18):
        ang = 2 * math.pi * k / 18
        p_in = gen_c + Vector((0, 0.024 * math.cos(ang), 0.024 * math.sin(ang)))
        p_out = gen_c + Vector((0, 0.052 * math.cos(ang), 0.052 * math.sin(ang)))
        poles.append(geom.cylinder_between(f"stator_coil_{k}", p_in, p_out, 0.0048, segments=10))
    _comp(asm, 1, "stator_laminated_core", "Laminated 18-pole silicon-steel stator hub (21003)",
          core, "forged_steel", (1, 0, 0), 0.06)
    _comp(asm, 2, "copper_phase_windings", "3-phase enamelled copper stator windings (15.5 A @ 14V)",
          geom.join(poles, "stator_copper_coils"), "copper_winding", (1, 0, 0), 0.08)

    # 3..5. 3x M6x28 Allen socket stator mounting bolts
    n = 3
    for b_i, ang_d in enumerate((30.0, 150.0, 270.0), start=1):
        ar = math.radians(ang_d)
        bp = gen_c + Vector((-0.010, 0.028 * math.cos(ar), 0.028 * math.sin(ar)))
        sb = hw_lib.place(hw_lib.socket_bolt(f"stator_bolt_{b_i}", 0.006, 0.028), bp, (-1, 0, 0))
        _comp(asm, n, f"stator_socket_bolt_{b_i}",
              f"Generator stator Allen bolt M6x28 #{b_i} (92153)",
              sb, "black_oxide", (-1, 0, 0), 0.12, torque_nm=12)
        n += 1

    # 6. Crankshaft position / ignition timing pickup pulser coil (59026) + 2x M5 screws
    pu_c = gen_c + Vector((0.0, -0.048, 0.048))
    pulser = geom.join([
        geom.box("pulser_coil", (0.018, 0.022, 0.018), center=tuple(pu_c)),
        hw_lib.place(hw_lib.socket_bolt("pulser_scr_1", 0.005, 0.014), pu_c + Vector((-0.008, -0.014, 0.006)), (-1, 0, 0)),
        hw_lib.place(hw_lib.socket_bolt("pulser_scr_2", 0.005, 0.014), pu_c + Vector((-0.008, 0.014, -0.006)), (-1, 0, 0)),
    ], "crank_pulser_59026")
    _comp(asm, n, "crankshaft_pickup_sensor",
          "Inductive crankshaft timing pulser coil & M5 screws (59026)",
          pulser, "plastic_black_textured", (1, -0.3, 0.3), 0.11)
    n += 1

    # 7..11. 12V Brushed starter motor (21163) mounted behind cylinder block on upper crankcase + O-ring + 2x M6 bolts
    sm_c = Vector((0.022, 0.045, 0.515))
    sm_body = geom.join([
        geom.cylinder_between("starter_yoke", sm_c - Vector((0.062, 0, 0)), sm_c + Vector((0.062, 0, 0)),
                              0.033, segments=32),
        geom.cylinder_between("starter_snout", sm_c + Vector((0.062, 0, 0)), sm_c + Vector((0.088, 0, 0)),
                              0.016, segments=22),
        geom.box("starter_lug", (0.012, 0.056, 0.018), center=tuple(sm_c + Vector((0.056, 0, -0.028)))),
    ], "starter_motor_21163")
    _comp(asm, n, "starter_motor_assembly",
          "12V 0.6 kW permanent-magnet starter motor (21163)",
          sm_body, "engine_black", (-1, 0.3, 0.5), 0.12)
    n += 1

    sm_or = hw_lib.place(hw_lib.o_ring("starter_oring", 0.030, 0.0025),
                         sm_c + Vector((0.066, 0, 0)), (1, 0, 0))
    _comp(asm, n, "starter_snout_o_ring", "Starter motor crankcase sealing O-ring (92055)",
          sm_or, "rubber", (-1, 0, 0), 0.08)
    n += 1

    for b_i, dy in enumerate((-0.021, 0.021), start=1):
        bp = sm_c + Vector((0.048, dy, -0.028))
        mb = hw_lib.place(hw_lib.hex_bolt(f"starter_mbolt_{b_i}", 0.006, 0.028, flange=True), bp, (-1, 0, 0))
        _comp(asm, n, f"starter_mount_bolt_{b_i}",
              f"Starter motor mounting flange bolt M6x28 #{b_i} (92154)",
              mb, "zinc_steel", (-1, 0, 0), 0.16, torque_nm=10)
        n += 1

    # Positive M6 brass terminal post, flange nut & red rubber boot
    term_p = sm_c + Vector((-0.045, 0.0, 0.034))
    term = geom.join([
        hw_lib.place(hw_lib.stud("starter_pos_stud", 0.006, 0.016), term_p, (0, 0, 1)),
        hw_lib.place(hw_lib.nut("starter_pos_nut", 0.006, flange=True), term_p + Vector((0, 0, 0.005)), (0, 0, 1)),
    ], "starter_terminal_post")
    _comp(asm, n, "positive_terminal_stud", "Starter M6 brass B+ terminal stud & nut",
          term, "brass", (0, 0, 1), 0.15, torque_nm=6)


def _battery_ecu_and_horn():
    """Under-seat YTX12-BS 12V AGM battery (26012), Denso 32-bit ECU (21175), finned MOSFET
    regulator/rectifier (21066), and left-downtube disc horn (27003, visible in left studio views)."""
    bat_c = Vector((0.0, 0.355, 0.695))
    asm = parts.register_assembly(
        SYS_F, 18, "battery_and_ecu",
        "12V AGM battery, Denso ECU, MOSFET regulator & horn assembly",
        pivot=tuple(bat_c), explode_dir=(0, 0, 1), explode_dist=0.24,
    )

    # 1..3. YTX12-BS 12V 10Ah sealed AGM battery (150 x 87 x 130 mm, angled in under-seat tray) + +/- M6 terminal bolts
    bat = geom.box("ytx12_bs_battery", (0.132, 0.084, 0.108), center=tuple(bat_c))
    geom.bevel(bat, 0.004, segments=2)
    geom.apply_modifiers(bat)
    _comp(asm, 1, "agm_battery_ytx12bs", "Sealed 12V 10Ah VRLA/AGM battery YTX12-BS (26012)",
          bat, "plastic_black_textured", (0, 0, 1), 0.10)

    n = 2
    for t_side, s_x, mat_t in (("positive", -0.046, "switch_red"), ("negative", 0.046, "zinc_steel")):
        tp = bat_c + Vector((s_x, -0.026, 0.058))
        post = geom.join([
            geom.box(f"bat_lug_{t_side}", (0.016, 0.016, 0.012), center=tuple(tp)),
            hw_lib.place(hw_lib.hex_bolt(f"bat_scr_{t_side}", 0.006, 0.012, flange=True),
                         tp + Vector((0, 0, 0.007)), (0, 0, 1)),
        ], f"bat_term_{t_side}")
        _comp(asm, n, f"battery_terminal_{t_side}",
              f"Battery {t_side} lead lug & M6x12 terminal screw",
              post, mat_t, (0, 0, 1), 0.16, torque_nm=5)
        n += 1

    # 4. Denso 32-bit fuel-injection & ignition ECU (21175) on rear fender tray
    ecu_c = Vector((0.0, 0.565, 0.855))
    ecu = geom.join([
        geom.box("denso_ecu_case", (0.108, 0.096, 0.026), center=tuple(ecu_c)),
        geom.box("denso_ecu_plug_a", (0.044, 0.024, 0.018), center=tuple(ecu_c + Vector((-0.026, -0.056, 0)))),
        geom.box("denso_ecu_plug_b", (0.044, 0.024, 0.018), center=tuple(ecu_c + Vector((0.026, -0.056, 0)))),
    ], "denso_ecu_21175")
    _comp(asm, n, "denso_engine_ecu", "Denso 32-bit engine control unit & dual 26-pin headers (21175)",
          ecu, "plastic_black_textured", (0, 0, 1), 0.14)
    n += 1

    # 5..7. Finned die-cast MOSFET regulator/rectifier (21066) + 2x M6x22 flange bolts
    reg_c = Vector((0.105, 0.485, 0.775))
    reg_base = geom.box("reg_base", (0.014, 0.082, 0.076), center=tuple(reg_c))
    fins = [reg_base]
    for f_i in range(-3, 4):
        fins.append(geom.box(f"reg_fin_{f_i}", (0.012, 0.078, 0.0035),
                             center=tuple(reg_c + Vector((0.012, 0, f_i * 0.010)))))
    _comp(asm, n, "mosfet_regulator_rectifier",
          "Finned die-cast 3-phase MOSFET voltage regulator/rectifier (21066)",
          geom.join(fins, "regulator_21066"), "cast_aluminium", (1, 0, 0), 0.10)
    n += 1

    for b_i, dy in enumerate((-0.034, 0.034), start=1):
        bp = reg_c + Vector((0.008, dy, 0.0))
        rb = hw_lib.place(hw_lib.hex_bolt(f"reg_bolt_{b_i}", 0.006, 0.022, flange=True), bp, (1, 0, 0))
        _comp(asm, n, f"regulator_bolt_{b_i}", f"Regulator/rectifier flange bolt M6x22 #{b_i} (92154)",
              rb, "zinc_steel", (1, 0, 0), 0.15, torque_nm=9)
        n += 1

    # 8 & 9. Left-frame electric disc horn (27003, clearly visible ahead of front header on left studio photo!)
    horn_c = Vector((0.085, -0.325, 0.485))
    horn = geom.join([
        hw_lib.place(geom.revolve("disc_horn_body", [
            (0.0, 0.0), (0.036, 0.0), (0.038, 0.008), (0.032, 0.018), (0.0, 0.020),
        ], segments=28, axis="Z", closed_profile=True), horn_c, (0.85, -0.5, 0)),
        geom.box("disc_horn_stay", (0.004, 0.048, 0.018),
                 center=tuple(horn_c + Vector((-0.012, 0.024, 0.020)))),
    ], "disc_horn_27003")
    _comp(asm, n, "electric_disc_horn", "12V 105 dB diaphragm disc horn & stay (27003)",
          horn, "satin_black_frame", (1, -0.5, 0), 0.12)
    n += 1

    hb = hw_lib.place(hw_lib.hex_bolt("horn_mount_bolt", 0.008, 0.016, flange=True),
                      horn_c + Vector((-0.009, 0.044, 0.022)), (1, 0, 0))
    _comp(asm, n, "horn_mount_bolt", "Horn bracket frame flange bolt M8x16 (130)",
          hb, "zinc_steel", (1, 0, 0), 0.16, torque_nm=20)


def _control_cables():
    """Bowden clutch cable (54011) & dual pull/return throttle cables (54012) with adjuster
    barrels, jam locknuts and engine-end brackets."""
    cl_top = _bar_point(1, 0.58) + Vector((-0.028, -0.020, 0.004))
    cl_bot = Vector((-0.105, refs.CLUTCH[0] - 0.035, refs.CLUTCH[1] + 0.098))
    th_top = _bar_point(-1, 0.76) + Vector((0.008, -0.018, -0.008))
    th_bot = CRANK + CYL_AXIS * 0.235 - CYL_FWD * 0.085

    asm = parts.register_assembly(
        SYS_F, 19, "control_cables",
        "Clutch & dual pull/return throttle Bowden cables (54011 / 54012)",
        pivot=(0.0, -0.260, 0.860), explode_dir=(0, -0.6, 0.8), explode_dist=0.18,
    )

    cl_cable = geom.tube("clutch_bowden_54011", [
        tuple(cl_top),
        (0.115, -0.385, 1.040),
        (0.055, -0.395, 0.850),
        (-0.085, -0.240, 0.640),
        tuple(cl_bot + Vector((0, -0.050, 0.010))),
        tuple(cl_bot),
    ], 0.0036, segments=8)
    _comp(asm, 1, "clutch_bowden_cable",
          "PTFE-lined braided steel clutch Bowden cable (54011)",
          cl_cable, "rubber", (0.4, -0.6, 0.6), 0.08)

    # Lower clutch cable threaded barrel + 2x M8 adjuster jam nuts at clutch cover bracket
    cl_adj = geom.join([
        hw_lib.place(hw_lib.threaded_shank("cl_low_barrel", 0.008, 0.034),
                     cl_bot + Vector((0, -0.012, 0)), (0, 1, 0)),
        hw_lib.place(hw_lib.nut("cl_low_nut1", 0.008, af=0.012),
                     cl_bot + Vector((0, -0.022, 0)), (0, 1, 0)),
        hw_lib.place(hw_lib.nut("cl_low_nut2", 0.008, af=0.012),
                     cl_bot + Vector((0, -0.034, 0)), (0, 1, 0)),
    ], "cl_lower_adjuster")
    _comp(asm, 2, "clutch_lower_adjuster_nuts",
          "Clutch cable lower M8 threaded guide & dual jam nuts (92015)",
          cl_adj, "zinc_steel", (-1, -0.3, 0.3), 0.11)

    for idx_t, (slug_t, label_t, dx) in enumerate((
        ("throttle_opening_cable", "Throttle pull (opening) Bowden cable (54012)", -0.006),
        ("throttle_closing_cable", "Throttle return (closing) Bowden cable (54012A)", 0.006),
    ), start=3):
        tc = geom.tube(slug_t, [
            tuple(th_top + Vector((0, dx, -0.006))),
            (-0.145, -0.365, 1.020 + dx),
            (-0.065, -0.340, 0.875 + dx),
            (dx, -0.175, 0.735),
            tuple(th_bot + Vector((dx, 0, 0.022))),
        ], 0.0031, segments=8)
        _comp(asm, idx_t, slug_t, label_t, tc, "rubber", (-0.4, -0.5, 0.6), 0.09)

    th_nuts = geom.join([
        hw_lib.place(hw_lib.nut("th_adj_nut_1", 0.006), th_bot + Vector((-0.006, 0, 0.026)), (0, 0, 1)),
        hw_lib.place(hw_lib.nut("th_adj_nut_2", 0.006), th_bot + Vector((0.006, 0, 0.026)), (0, 0, 1)),
    ], "throttle_drum_nuts")
    _comp(asm, 5, "throttle_cable_locknuts",
          "Throttle body cable bracket M6 adjuster jam nuts",
          th_nuts, "zinc_steel", (0, 0, 1), 0.12)
