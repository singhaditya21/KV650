"""SYS-A frame, engine mounts, grab rails, swingarm and pivot bearing stack.

Rebuilt to 100x screw-level engineering fidelity from Kawasaki fiche diagrams:
  - F2120 (Frame): welded double-pipe diamond steel frame with drilled steering head,
    pressed pivot plates, shock clevis and rear subframe rails.
  - F2131 (Frame Fittings): rubber engine-mount dampers, M10 front & rear crankcase
    mounting bolts/locknuts, die-cast pillion grab rails (46075/46075A) & M8 flange bolts
    (130A), upper frame side guards (14093/14093A) with collars/washers/Allen bolts, and
    tank rear bracket (11055).
  - F2141 (Swingarm): twin-arm steel swingarm (33001) with inner bearing sleeve (42036),
    3 x drawn-cup needle bearings (92046), radial ball bearing (92045), bore circlip (92033),
    pivot grease seals (92049/92049A), thrust collar (92143), 20 mm pivot shaft (33032) &
    self-locking nut (92015), chain adjusters (33040, M8 adjuster bolts & jam nuts), and
    UHMW-PE chain slider (55020, collar bolt 92001 & push rivet 92039).
"""

import math

from mathutils import Vector

from kv650 import geom, hardware as hw_lib, materials, parts, refs

SYSTEM = "SYS-A"
PIPE_R = 0.0175
SMALL_PIPE_R = 0.0125
PIVOT = Vector(refs.SWINGARM_PIVOT)
REAR_AXLE = Vector(refs.REAR_AXLE)

ARM_X = 0.110
ARM_WIDTH = 0.034
PLATE_X = 0.137

ARM_PROFILE = [
    (0.135, 0.475), (0.148, 0.418), (0.190, 0.404), (0.400, 0.390),
    (0.660, 0.327), (0.700, 0.288), (0.748, 0.290), (0.758, 0.335),
    (0.752, 0.405), (0.690, 0.462), (0.400, 0.524), (0.250, 0.530),
    (0.170, 0.505),
]

FRONT_MOUNT = (0.100, -0.316, 0.522)
UPPER_REAR_MOUNT = (0.128, 0.530)
LOWER_REAR_MOUNT = (0.136, 0.405)


def build():
    _frame()
    _swingarm()
    _pivot_shaft()
    _chain_adjusters()
    _chain_slider()


# ---------------------------------------------------------------- frame & fittings (F2120, F2131)


def _head_pipe():
    bottom, top = Vector(refs.steering_point(0.802)), Vector(refs.steering_point(0.956))
    length = (top - bottom).length
    pipe = geom.revolve("head_pipe", [(0.019, -length / 2), (0.026, -length / 2),
                                       (0.026, length / 2), (0.019, length / 2)],
                        segments=40, axis="Z", closed_profile=True)
    geom.transform(pipe, rotation_deg=(-refs.RAKE_DEG, 0, 0), location=(bottom + top) / 2)
    return pipe


def _side_pipes(s):
    head_upper = Vector(refs.steering_point(0.915)) + Vector((0, 0.012, 0))
    head_lower = Vector(refs.steering_point(0.83)) + Vector((0, 0.010, 0))
    fx, fy, fz = FRONT_MOUNT
    front_mount = (s * fx, fy, fz)
    pipes = []
    pipes.append(geom.tube(f"main_pipe_{s}", [
        tuple(head_upper + Vector((s * 0.012, 0, 0))),
        (s * 0.080, -0.26, 0.875),
        (s * 0.118, -0.12, 0.800),
        (s * 0.128, 0.05, 0.730),
        (s * 0.132, 0.12, 0.655),
    ], PIPE_R, segments=20))
    pipes.append(geom.tube(f"down_pipe_{s}", [
        (s * 0.116, -0.150, 0.790), (s * 0.110, -0.164, 0.758), front_mount,
    ], PIPE_R * 0.9, segments=20, smooth=False))
    pipes.append(geom.tube(f"lower_pipe_{s}", [
        tuple(head_lower + Vector((s * 0.010, 0, 0))),
        (s * 0.070, -0.300, 0.800),
        (s * 0.112, -0.170, 0.770),
    ], PIPE_R * 0.8, segments=18))
    rail_dir = Vector((0, 0.032 + 0.248, 0.667 - 0.534)).normalized()
    rail_end = Vector((0, 0.032, 0.667)) + rail_dir * 0.085
    pipes.append(geom.tube(f"side_rail_{s}", [
        front_mount, (s * 0.108, -0.248, 0.534), (s * 0.124, 0.032, 0.667),
        (s * 0.132, rail_end.y, rail_end.z),
    ], PIPE_R * 0.85, segments=20, smooth=False))
    pipes.append(geom.tube(f"seat_rail_{s}", [
        (s * 0.130, 0.10, 0.650),
        (s * 0.115, 0.22, 0.705),
        (s * 0.104, 0.40, 0.720),
        (s * 0.098, 0.46, 0.725),
        (s * 0.085, 0.78, 0.800),
        (s * 0.070, 1.00, 0.845),
    ], SMALL_PIPE_R, segments=16))
    pipes.append(geom.tube(f"lower_stay_{s}", [
        (s * 0.132, 0.230, 0.470),
        (s * 0.118, 0.325, 0.521),
        (s * 0.100, 0.576, 0.753),
        (s * 0.090, 0.660, 0.790),
    ], SMALL_PIPE_R, segments=16, smooth=False))
    pipes.append(geom.tube(f"brace_vertical_{s}", [
        (s * 0.100, 0.455, 0.725), (s * 0.106, 0.487, 0.515)], SMALL_PIPE_R * 0.9,
        segments=14, smooth=False))
    pipes.append(geom.tube(f"brace_diagonal_{s}", [
        (s * 0.100, 0.456, 0.722), (s * 0.106, 0.410, 0.600)], SMALL_PIPE_R * 0.9,
        segments=14, smooth=False))
    return pipes


def _pivot_plate(s):
    x = s * PLATE_X
    outline = [
        (0.120, 0.660), (0.150, 0.665), (0.205, 0.610), (0.245, 0.545),
        (0.250, 0.430), (0.225, 0.345), (0.160, 0.330), (0.130, 0.360),
        (0.120, 0.450),
    ]
    plate = geom.prism(f"pivot_plate_{s}", outline, x, 0.014)
    geom.bevel(plate, 0.004, segments=2, angle_deg=40)
    geom.apply_modifiers(plate)
    bosses = [
        (tuple(PIVOT.yz), 0.025, 0.028, 0.0102),
        (UPPER_REAR_MOUNT, 0.018, 0.024, 0.0053),
        (LOWER_REAR_MOUNT, 0.018, 0.024, 0.0053),
    ]
    b_objs = []
    bores = []
    for k, ((y, z), r, length, br) in enumerate(bosses):
        b_objs.append(geom.cylinder(f"pivot_boss_{s}_{k}", r, length, segments=28, center=(x, y, z)))
        bores.append(geom.cylinder(f"pivot_bore_{s}_{k}", br, length + 0.016, segments=20, center=(x, y, z)))
    joined = geom.join([plate] + b_objs, f"pivot_plate_full_{s}")
    return geom.boolean_difference(joined, bores)


def _frame():
    black = materials.get("satin_black_frame")
    centre = Vector(refs.steering_point(0.879))
    asm = parts.register_assembly(
        SYSTEM, 1, "main_frame", "Main frame, engine mounts & grab rails assembly (fiche F2120 / F2131)",
        pivot=tuple(centre), explode_dir=(0, 0, 0), explode_dist=0.0,
        spec="Double-pipe diamond high-tensile steel frame with rubber-mounted engine fasteners & pillion grab rails",
        rake_deg=refs.RAKE_DEG, trail_mm=round(refs.TRAIL * 1000))
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 36)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    pieces = [_head_pipe()]
    fx, fy, fz = FRONT_MOUNT
    for s in (-1, 1):
        pieces += _side_pipes(s)
        pieces.append(_pivot_plate(s))
        fb = geom.cylinder(f"front_mount_boss_{s}", 0.019, 0.032, segments=24, center=(s * fx, fy, fz))
        geom.boolean_difference(fb, [geom.cylinder(f"fmb_h_{s}", 0.011, 0.044, segments=18, center=(s * fx, fy, fz))])
        pieces.append(fb)
    pieces.append(geom.tube("cross_upper", [(-0.130, 0.085, 0.700), (0.130, 0.085, 0.700)],
                            0.020, segments=20, smooth=False))
    pieces.append(geom.tube("cross_head", [(-0.075, -0.30, 0.800), (0.075, -0.30, 0.800)],
                            0.014, segments=16, smooth=False))
    upper = Vector(refs.SHOCK_UPPER)
    for k, dx in enumerate((-0.016, 0.016)):
        tab = geom.box(f"shock_upper_tab_{k}", (0.005, 0.045, 0.040),
                       center=tuple(upper + Vector((dx, -0.010, 0.006))))
        geom.boolean_difference(tab, [geom.cylinder(f"sut_h_{k}", 0.0053, 0.018, segments=16, center=tuple(upper + Vector((dx, 0, 0))))])
        pieces.append(tab)
    for y, z, half in ((0.62, 0.775, 0.090), (0.98, 0.843, 0.072)):
        pieces.append(geom.tube(f"cross_rear_{y}", [(-half, y, z), (half, y, z)],
                                SMALL_PIPE_R, segments=14, smooth=False))
    # 100x stacked-dime TIG/MIG weld bead fillets at primary diamond-frame head-pipe, spar & boss joints.
    head_up_c = Vector(refs.steering_point(0.915)) + Vector((0, 0.012, 0))
    head_lo_c = Vector(refs.steering_point(0.830)) + Vector((0, 0.010, 0))
    for s in (-1, 1):
        weld_specs = [
            (f"weld_head_up_{s}", head_up_c + Vector((s * 0.022, -0.008, -0.002)),
             Vector((s * 0.068, -0.075, -0.040)), PIPE_R, 0.0024),
            (f"weld_head_lo_{s}", head_lo_c + Vector((s * 0.020, -0.006, -0.002)),
             Vector((s * 0.060, -0.055, -0.030)), PIPE_R * 0.80, 0.0021),
            (f"weld_down_spar_{s}", Vector((s * 0.114, -0.154, 0.782)),
             Vector((-s * 0.006, -0.014, -0.032)), PIPE_R * 0.90, 0.0022),
            (f"weld_cross_head_{s}", Vector((s * 0.068, -0.300, 0.800)),
             Vector((s, 0.0, 0.0)), 0.014, 0.0020),
            (f"weld_cross_up_{s}", Vector((s * 0.124, 0.085, 0.700)),
             Vector((s, 0.0, 0.0)), 0.020, 0.0024),
            (f"weld_piv_spar_{s}", Vector((s * 0.131, 0.120, 0.655)),
             Vector((s * 0.02, 0.07, -0.075)), PIPE_R, 0.0025),
            (f"weld_front_boss_{s}", Vector((s * fx, fy + 0.004, fz + 0.016)),
             Vector((-s * 0.010, 0.152, 0.236)), PIPE_R * 0.90, 0.0022),
            (f"weld_subframe_{s}", Vector((s * 0.129, 0.106, 0.653)),
             Vector((-s * 0.015, 0.120, 0.055)), SMALL_PIPE_R, 0.0020),
        ]
        for w_name, w_pos, w_dir, w_tr, w_br in weld_specs:
            pieces.append(hw_lib.place(hw_lib.tig_weld_collar(w_name, w_tr, bead_r=w_br, ripples=20), w_pos, w_dir))
    for p in pieces:
        geom.material(p, black)
    frame_weld = geom.join(pieces, "main_frame_welded")
    add("welded_frame", "Welded diamond steel main & rear frame (32160)", frame_weld, "satin_black_frame", (0, 0, 0), 0.0)

    # Front rubber engine-mount dampers + M10 x 1.25 x 65 flange bolts & locknuts (fiche F2131).
    for s, side in ((-1, "right"), (1, "left")):
        damper = hw_lib.bush(f"front_eng_damper_{side}", 0.0104, 0.022, 0.032)
        hw_lib.place(damper, (s * (fx - 0.016), fy, fz), (s, 0, 0))
        add(f"front_engine_damper_{side}", f"Front engine rubber mount bush, {side} (92160)",
            damper, "rubber", (s, 0, 0), 0.11)
        fbolt = hw_lib.hex_bolt(f"front_eng_bolt_{side}", 0.010, 0.062, flange=True)
        hw_lib.place(fbolt, (s * (fx + 0.017), fy, fz), (s, 0, 0))
        add(f"front_engine_bolt_{side}", f"Front engine mount bolt, {side} (M10 x 1.25 x 62)",
            fbolt, "zinc_steel", (s, 0, 0), 0.21)
        fnut = hw_lib.nut(f"front_eng_nut_{side}", 0.010, flange=True, lock=True)
        hw_lib.place(fnut, (s * (fx - 0.022), fy, fz), (-s, 0, 0))
        add(f"front_engine_nut_{side}", f"Front engine mount locknut, {side} (M10 x 1.25)",
            fnut, "zinc_steel", (-s, 0, 0), 0.10)

    # Upper & lower rear crankcase M10 x 295 long through-bolts + flange locknuts across the pivot plates.
    for tag, (my, mz) in (("upper", UPPER_REAR_MOUNT), ("lower", LOWER_REAR_MOUNT)):
        tbolt = hw_lib.hex_bolt(f"rear_eng_bolt_{tag}", 0.010, 0.296, flange=True, thread_length=0.032)
        hw_lib.place(tbolt, (PLATE_X + 0.013, my, mz), (1, 0, 0))
        add(f"rear_engine_bolt_{tag}", f"Rear crankcase through-bolt, {tag} (M10 x 1.25 x 296)",
            tbolt, "zinc_steel", (1, 0, 0), 0.34)
        tnut = hw_lib.nut(f"rear_eng_nut_{tag}", 0.010, flange=True, lock=True)
        hw_lib.place(tnut, (-(PLATE_X + 0.013), my, mz), (-1, 0, 0))
        add(f"rear_engine_nut_{tag}", f"Rear crankcase flange locknut, {tag} (M10 x 1.25)",
            tnut, "zinc_steel", (-1, 0, 0), 0.22)

    # Upper frame side guards 14093 (right) & 14093A (left) with M6 Allen bolts, washers & collars (F2131).
    guard_outline = [(0.110, 0.675), (0.205, 0.700), (0.255, 0.630), (0.235, 0.560), (0.140, 0.575)]
    for s, side, fcode in ((-1, "right", "14093"), (1, "left", "14093A")):
        gx = s * (PLATE_X + 0.012)
        guard = geom.prism(f"frame_guard_{side}", guard_outline, gx, 0.006)
        geom.bevel(guard, 0.0025, segments=2)
        geom.apply_modifiers(guard)
        gy, gz = 0.185, 0.635
        geom.boolean_difference(guard, [geom.cylinder(f"fg_h_{side}", 0.0046, 0.020, segments=16, center=(gx, gy, gz))])
        add(f"frame_side_cover_{side}", f"Upper frame side guard, {side} ({fcode})",
            guard, "plastic_black_textured", (s, 0, 0.1), 0.15)
        gcol = hw_lib.bush(f"fg_collar_{side}", 0.0062, 0.010, 0.008)
        hw_lib.place(gcol, (gx - s * 0.003, gy, gz), (s, 0, 0))
        add(f"frame_cover_collar_{side}", f"Frame guard stepped collar, {side} (92152A)", gcol, "zinc_steel", (s, 0, 0), 0.20)
        gwash = hw_lib.washer(f"fg_wash_{side}", 0.0064, 0.014, 0.0014)
        hw_lib.place(gwash, (gx + s * 0.0035, gy, gz), (s, 0, 0))
        add(f"frame_cover_washer_{side}", f"Frame guard washer, {side} (92200)", gwash, "zinc_steel", (s, 0, 0), 0.24)
        gbolt = hw_lib.socket_bolt(f"fg_bolt_{side}", 0.006, 0.022)
        hw_lib.place(gbolt, (gx + s * 0.005, gy, gz), (s, 0, 0))
        add(f"frame_cover_bolt_{side}", f"Frame guard Allen bolt, {side} (92151, M6 x 1.0 x 22)",
            gbolt, "black_oxide", (s, 0, 0), 0.29)

    # Die-cast pillion grab rails 46075 (right) & 46075A (left) + 4 x M8 flange bolts (130A) (fiche F2131).
    for s, side, fcode in ((-1, "right", "46075"), (1, "left", "46075A")):
        rail_pts = [
            (s * 0.118, 0.630, 0.790),
            (s * 0.152, 0.700, 0.832),
            (s * 0.148, 0.835, 0.862),
            (s * 0.105, 0.945, 0.875),
        ]
        bar = geom.tube(f"grab_rail_{side}", rail_pts, 0.0125, segments=16)
        lug1 = geom.cylinder_between(f"gr_lug1_{side}", (s * 0.092, 0.665, 0.785), (s * 0.138, 0.665, 0.812), 0.010, segments=14)
        lug2 = geom.cylinder_between(f"gr_lug2_{side}", (s * 0.080, 0.885, 0.832), (s * 0.125, 0.885, 0.860), 0.010, segments=14)
        grab = geom.join([bar, lug1, lug2], f"grab_rail_cast_{side}")
        add(f"grab_rail_{side}", f"Die-cast pillion grab rail, {side} ({fcode})",
            grab, "satin_black_frame", (s * 0.7, 0.2, 1), 0.22)
        for j, (by, bz, bx) in enumerate(((0.665, 0.805, 0.115), (0.885, 0.852, 0.102))):
            gb = hw_lib.hex_bolt(f"grab_bolt_{side}_{j}", 0.008, 0.028, flange=True)
            hw_lib.place(gb, (s * bx, by, bz), (0, 0, 1))
            add(f"grab_rail_bolt_{side}_{j + 1}",
                f"Grab rail mounting bolt {j + 1}, {side} (130A, M8 x 1.25 x 28)",
                gb, "zinc_steel", (0, 0, 1), 0.31 + 0.02 * j)

    # Fuel tank rear cross-bracket 11055 + 2 x M6 flange bolts (130) (fiche F2131).
    t_br = geom.box("tank_rear_bracket_11055", (0.140, 0.044, 0.005), center=(0.0, 0.110, 0.716))
    geom.bevel(t_br, 0.002, segments=2)
    geom.apply_modifiers(t_br)
    add("tank_rear_bracket", "Fuel tank rear cross bracket (11055)", t_br, "satin_black_frame", (0, 0, 1), 0.16)
    for j, s in enumerate((-1, 1)):
        tb = hw_lib.hex_bolt(f"tank_br_bolt_{j}", 0.006, 0.016, flange=True, af=0.008)
        hw_lib.place(tb, (s * 0.056, 0.110, 0.719), (0, 0, 1))
        add(f"tank_bracket_bolt_{j + 1}", f"Tank bracket flange bolt {j + 1} (130, M6 x 1.0 x 16)",
            tb, "zinc_steel", (0, 0, 1), 0.23)


# ---------------------------------------------------------------- swingarm & pivot stack (F2141)


def _along():
    along = (REAR_AXLE - PIVOT).normalized()
    return along, math.degrees(math.atan2(along.z, along.y))


def _arm(s):
    arm = geom.prism(f"arm_{s}", ARM_PROFILE, s * ARM_X, ARM_WIDTH)
    along, angle = _along()
    slot = geom.box(f"arm_slot_{s}", (ARM_WIDTH + 0.01, 0.050, 0.021))
    geom.transform(slot, rotation_deg=(angle, 0, 0),
                   location=tuple(REAR_AXLE + along * 0.012 + Vector((s * ARM_X, 0, 0))))
    geom.boolean_difference(arm, [slot])
    return arm


def _swingarm():
    """Twin-arm swingarm & complete pivot bearing assembly (Kawasaki fiche F2141)."""
    shock_mount = Vector(refs.SHOCK_LOWER)
    length = (REAR_AXLE - PIVOT).length
    asm = parts.register_assembly(
        SYSTEM, 2, "swingarm", "Swingarm & pivot bearings assembly (fiche F2141)",
        pivot=tuple(PIVOT), explode_dir=(0, 1, -0.35), explode_dist=0.25,
        spec="Steel twin box-section swingarm (33001) with 3 x 92046 needle bearings & 92045 ball bearing",
        length_mm=round(length * 1000),
        shock_lower_mount=",".join(f"{v:.4f}" for v in shock_mount))
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 36)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    pieces = [_arm(-1), _arm(1)]
    p_tube = geom.cylinder("swingarm_pivot_tube", 0.024, 2 * ARM_X + ARM_WIDTH, segments=36, center=tuple(PIVOT))
    geom.boolean_difference(p_tube, [geom.cylinder("spt_bore", 0.017, 2 * ARM_X + ARM_WIDTH + 0.02, segments=28, center=tuple(PIVOT))])
    pieces.append(p_tube)
    pieces.append(geom.box("swingarm_cross", (2 * ARM_X, 0.060, 0.070), center=(0, 0.235, 0.455)))
    for k, dx in enumerate((-0.016, 0.016)):
        tab = geom.box(f"shock_tab_{k}", (0.005, 0.040, 0.050),
                       center=tuple(shock_mount + Vector((dx, 0, -0.012))))
        geom.boolean_difference(tab, [geom.cylinder(f"st_h_{k}", 0.0053, 0.016, segments=16,
                                                    center=tuple(shock_mount + Vector((dx, 0, 0))))])
        pieces.append(tab)
    for p in pieces:
        geom.bevel(p, 0.0035, segments=2, angle_deg=35)
        geom.apply_modifiers(p)
        geom.material(p, materials.get("satin_black_frame"))
    welded = geom.join(pieces, "swingarm_33001")
    add("welded_swingarm", "Welded twin-arm steel swingarm (33001)", welded, "satin_black_frame", (0, 0, 0), 0.0)

    # Inner pivot bearing sleeve 42036 (20 x 27 x 216 mm) spanning inside the pivot tube.
    sleeve = hw_lib.bush("swingarm_inner_sleeve", 0.020, 0.027, 0.216)
    hw_lib.place(sleeve, PIVOT + Vector((-0.108, 0, 0)), (1, 0, 0))
    add("inner_pivot_sleeve", "Hardened inner pivot sleeve (42036, 20 x 27 x 216 mm)",
        sleeve, "bearing_steel", (1, 0, 0), 0.31)

    # Left side (chain drive side): two 92046 drawn-cup needle bearings + 92049 grease seal.
    for j, x_off in enumerate((0.088, 0.106)):
        nb = hw_lib.needle_bearing(f"sw_nb_left_{j}", 0.027, 0.034, 0.016, rollers=18)
        hw_lib.place(nb, PIVOT + Vector((x_off, 0, 0)), (1, 0, 0))
        add(f"needle_bearing_left_{j + 1}",
            f"Left pivot needle roller bearing {j + 1} (92046, 27 x 34 x 16 mm)",
            nb, "bearing_steel", (1, 0, 0), 0.12 + 0.05 * j)
    l_seal = hw_lib.oil_seal("sw_seal_left", 0.027, 0.035, 0.006)
    hw_lib.place(l_seal, PIVOT + Vector((0.123, 0, 0)), (1, 0, 0))
    add("grease_seal_left", "Left pivot radial grease seal (92049)", l_seal, "rubber", (1, 0, 0), 0.23)

    # Right side: 92046 needle bearing + 92045 ball bearing + 92033 internal circlip + 92049A seal + 92143 collar.
    r_nb = hw_lib.needle_bearing("sw_nb_right", 0.027, 0.034, 0.016, rollers=18)
    hw_lib.place(r_nb, PIVOT + Vector((-0.092, 0, 0)), (-1, 0, 0))
    add("needle_bearing_right", "Right pivot needle roller bearing (92046)", r_nb, "bearing_steel", (-1, 0, 0), 0.11)

    r_bb = hw_lib.ball_bearing("sw_bb_right", 0.020, 0.037, 0.009, balls=10)
    hw_lib.place(r_bb, PIVOT + Vector((-0.110, 0, 0)), (-1, 0, 0))
    add("ball_bearing_right", "Right pivot radial ball bearing (92045)", r_bb, "bearing_steel", (-1, 0, 0), 0.16)

    r_clip = hw_lib.circlip("sw_circlip_right", 0.037, 0.0015, internal=True)
    hw_lib.place(r_clip, PIVOT + Vector((-0.120, 0, 0)), (-1, 0, 0))
    add("bearing_circlip_right", "Right pivot bore retaining circlip (92033)", r_clip, "zinc_steel", (-1, 0, 0), 0.21)

    r_seal = hw_lib.oil_seal("sw_seal_right", 0.025, 0.037, 0.006)
    hw_lib.place(r_seal, PIVOT + Vector((-0.122, 0, 0)), (-1, 0, 0))
    add("grease_seal_right", "Right pivot radial grease seal (92049A)", r_seal, "rubber", (-1, 0, 0), 0.25)

    r_col = hw_lib.bush("sw_collar_right", 0.020, 0.030, 0.009)
    hw_lib.place(r_col, PIVOT + Vector((-0.128, 0, 0)), (-1, 0, 0))
    add("thrust_collar_right", "Right pivot end thrust collar (92143)", r_col, "zinc_steel", (-1, 0, 0), 0.30)

    # Brake hose guide nuts / clips along upper right swingarm arm (92210 x 2).
    for j, (hy, hz) in enumerate(((0.340, 0.520), (0.490, 0.495))):
        hbolt = hw_lib.hex_bolt(f"sw_hose_bolt_{j}", 0.006, 0.014, flange=True, af=0.008)
        hw_lib.place(hbolt, (-ARM_X, hy, hz + 0.005), (0, 0, 1))
        add(f"brake_hose_clip_bolt_{j + 1}",
            f"Rear brake-hose guide bolt {j + 1} (92210, M6 x 1.0 x 14)",
            hbolt, "zinc_steel", (0, 0, 1), 0.09)


def _pivot_shaft():
    """20 x 305 mm forged swingarm pivot shaft (33032) & M18 x 1.5 self-locking nut (92015)."""
    asm = parts.register_assembly(
        SYSTEM, 3, "swingarm_pivot_shaft", "Swingarm pivot shaft & locknut assembly (fiche F2141)",
        pivot=tuple(PIVOT), explode_dir=(1, 0, 0), explode_dist=0.38,
        spec="20 x 305 mm chromoly pivot bolt (33032) and M18 x 1.5 flange locknut (92015)")
    half = PLATE_X + 0.014
    body = geom.revolve("pivot_shaft_body", [(0.0, -half + 0.018), (0.0099, -half + 0.018),
                                              (0.0099, half), (0.0, half)], segments=40, axis="X")
    geom.transform(body, location=tuple(PIVOT))
    head = hw_lib.hex_bolt("pivot_shaft_head", 0.018, 0.0, flange=True, af=0.024)
    hw_lib.place(head, PIVOT + Vector((half, 0, 0)), (1, 0, 0))
    threads = hw_lib.threaded_shank("pivot_shaft_threads", 0.018, 0.028, pitch=0.0015,
                                    thread_length=0.025, segments=22)
    hw_lib.place(threads, PIVOT + Vector((-half + 0.018, 0, 0)), (1, 0, 0))
    shaft = geom.join([body, head, threads], "pivot_shaft_33032")
    geom.smooth(shaft, 34)
    parts.register_component(asm, 1, "pivot_shaft", "Swingarm pivot shaft bolt (33032, 20 x 305 mm)",
                             shaft, materials.get("zinc_steel"), pivot=tuple(PIVOT),
                             explode_dir=(1, 0, 0), explode_dist=0.22)

    lnut = hw_lib.nut("pivot_shaft_nut_92015", 0.018, flange=True, lock=True, af=0.024)
    hw_lib.place(lnut, PIVOT + Vector((-half, 0, 0)), (-1, 0, 0))
    geom.smooth(lnut, 32)
    parts.register_component(asm, 2, "pivot_locknut", "Swingarm pivot flange locknut (92015, M18 x 1.5)",
                             lnut, materials.get("zinc_steel"), explode_dir=(-1, 0, 0), explode_dist=0.16)


def _chain_adjusters():
    """Chain adjuster blocks (33040), M8 x 1.25 x 50 adjuster bolts (92154) & M8 jam nuts (318) (F2141)."""
    along, angle = _along()
    asm = parts.register_assembly(
        SYSTEM, 4, "chain_adjusters", "Chain adjuster blocks, bolts & locknuts (fiche F2141)",
        pivot=tuple(REAR_AXLE), explode_dir=(0, 1, 0), explode_dist=0.14,
        spec="Drilled aluminium axle alignment blocks (33040), M8 x 1.25 adjuster bolts (92154) & jam nuts (318)")
    n = 0
    for s, side in ((-1, "right"), (1, "left")):
        x = s * (ARM_X + ARM_WIDTH / 2 + 0.0045)
        block = geom.box(f"adjuster_block_{side}", (0.009, 0.038, 0.032))
        geom.bevel(block, 0.002, segments=2)
        geom.apply_modifiers(block)
        hole = geom.cylinder(f"adj_bh_{side}", 0.0102, 0.024, segments=24, axis="X")
        geom.boolean_difference(block, [hole])
        geom.transform(block, rotation_deg=(angle, 0, 0), location=tuple(REAR_AXLE + Vector((x, 0, 0))))
        geom.smooth(block, 34)
        n += 1
        parts.register_component(asm, n, f"adjuster_block_{side}", f"Axle alignment adjuster block, {side} (33040)",
                                 block, materials.get("polished_aluminium"),
                                 explode_dir=(s, 0, 0), explode_dist=0.07)

        bolt = hw_lib.hex_bolt(f"adjuster_bolt_{side}", 0.008, 0.048, flange=False, thread_length=0.044)
        b_pos = REAR_AXLE + along * 0.056 + Vector((s * ARM_X, 0, 0))
        hw_lib.place(bolt, b_pos, tuple(along))
        geom.smooth(bolt, 32)
        n += 1
        parts.register_component(asm, n, f"adjuster_bolt_{side}",
                                 f"Chain adjuster bolt, {side} (92154, M8 x 1.25 x 48)",
                                 bolt, materials.get("zinc_steel"), explode_dir=tuple(along), explode_dist=0.16)

        jnut = hw_lib.nut(f"adjuster_jam_nut_{side}", 0.008, flange=False)
        hw_lib.place(jnut, b_pos - along * 0.010, tuple(along))
        geom.smooth(jnut, 32)
        n += 1
        parts.register_component(asm, n, f"jam_nut_{side}", f"Adjuster jam locknut, {side} (318, M8 x 1.25)",
                                 jnut, materials.get("zinc_steel"), explode_dir=tuple(along), explode_dist=0.10)


def _chain_slider():
    """Wrap-around UHMW-PE swingarm chain slider (55020), shoulder bolt (92001) & rivet pin (92039) (F2141)."""
    centre = (ARM_X, 0.300, 0.534)
    asm = parts.register_assembly(
        SYSTEM, 5, "chain_slider", "Swingarm chain slider guard & fasteners (fiche F2141)",
        pivot=centre, explode_dir=(0.4, 0, 1), explode_dist=0.15,
        spec="Moulded UHMW-PE chain wear buffer (55020) with M6 collar screw (92001) and clip (92039)")

    top_run = geom.box("chain_slider_top", (ARM_WIDTH + 0.006, 0.210, 0.009), center=centre)
    nose_wrap = geom.box("chain_slider_nose", (ARM_WIDTH + 0.006, 0.020, 0.072), center=(ARM_X, 0.198, 0.502))
    bot_run = geom.box("chain_slider_bot", (ARM_WIDTH + 0.006, 0.120, 0.008), center=(ARM_X, 0.252, 0.468))
    rib = geom.box("chain_slider_rib", (0.005, 0.200, 0.006), center=(refs.CHAIN_X - 0.012, 0.300, 0.541))
    slider = geom.join([top_run, nose_wrap, bot_run, rib], "chain_slider_55020")
    geom.bevel(slider, 0.002, segments=2)
    geom.apply_modifiers(slider)
    geom.smooth(slider, 36)
    parts.register_component(asm, 1, "slider_guard", "Swingarm chain buffer slider (55020)",
                             slider, materials.get("plastic_black_textured"), pivot=centre,
                             explode_dir=(0, -0.3, 1), explode_dist=0.06)

    c_bolt = hw_lib.hex_bolt("chain_slider_bolt_92001", 0.006, 0.016, flange=True, af=0.008)
    hw_lib.place(c_bolt, (ARM_X + ARM_WIDTH / 2 + 0.004, 0.220, 0.502), (1, 0, 0))
    geom.smooth(c_bolt, 32)
    parts.register_component(asm, 2, "collar_bolt", "Slider front retaining flange bolt (92001, M6 x 1.0 x 16)",
                             c_bolt, materials.get("zinc_steel"), explode_dir=(1, 0, 0), explode_dist=0.13)

    rivet = hw_lib.button_bolt("chain_slider_rivet_92039", 0.005, 0.012, flange=True)
    hw_lib.place(rivet, (ARM_X, 0.375, 0.539), (0, 0, 1))
    geom.smooth(rivet, 32)
    parts.register_component(asm, 3, "push_rivet", "Slider top retaining push rivet (92039)",
                             rivet, materials.get("black_oxide"), explode_dir=(0, 0, 1), explode_dist=0.12)
