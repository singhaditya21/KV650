"""SYS-D engine internals (100x teardown grade).

Rebuilt against official Kawasaki KLE650 parts fiches:
  - E1321 Crankshaft & Connecting Rods (13031 crank, 555 key, 13251 split I-beam rods,
    92153 bolts, 92015 nuts, 92139 split plain bearing shells, 13001 pistons, 13008 rings,
    13002 hollow gudgeon pins, 92036 wire circlips)
  - E1230 Camshafts & Tensioner (49118/49118A cams, 12046 34T bolted cam sprockets,
    92003 M6 flange bolts, 92057 silent cam chain, 12053/A/B guides, 12048 tensioner)
  - E1210 Valves (12004/12005 poppet valves, 92049 stem seals, 16007 seats, 49078 coil
    springs, 12009 retainers, 12011 split collets, 92180 shims, 12032 bucket tappets)
  - E1350 Clutch (13095 88T outer basket, 13087 inner hub, 7x13088 friction + 6x13089
    steel plates, 13187 pressure plate, 5x92081 springs + 5x92154 M6 bolts, 13116 pull
    rod & 92045 release ball bearing)
  - E1361 Transmission (13127 mainshaft, 13128 countershaft, 6-speed dog-engagement
    gears, splined thrust washers, lugged circlips, ball & needle end bearings)
  - E1323 Balancer (13234 counter-rotating eccentric shaft & 40T damped gear)

All rig metadata contracts (pivot_gltf, stroke_mm, primary_teeth, rod_length_mm,
small_end, slide_axis_gltf, lobe_lift_mm, peak_lift_crank_deg, lift_axis_gltf, ratios)
are preserved on the top-level assemblies.
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, hardware, materials, parts, refs

SYSTEM = "SYS-D"
C = Vector((0.0, *refs.CRANK))
TILT = math.radians(refs.CYLINDER_TILT_DEG)
AXIS = Vector((0.0, -math.sin(TILT), math.cos(TILT)))     # up the cylinders
FWD = Vector((0.0, -math.cos(TILT), -math.sin(TILT)))     # forwards, square to the axis
R = refs.STROKE / 2                                        # crank throw, 30 mm
ROD = 0.105                                                # rod centres (105 mm)
COMP_H = 0.030                                             # pin to crown
PITCH = 0.093
CYL_X = (-PITCH / 2, PITCH / 2)                            # right cylinder first
PHASE = (0.0, 180.0)                                       # crank angle of each cylinder's TDC offset
DECK, HEAD_TOP = 0.165, 0.270
CAM_D, CAM_F = 0.245, 0.034                                # camshaft position in the head
CLUTCH = Vector((0.0, *refs.CLUTCH))
OUTPUT = Vector((0.0, *refs.OUTPUT_SHAFT))
BALANCER = C + Vector((0.0, -0.085, -0.053))               # 100 mm ahead of crank
PRIMARY_X, BALANCE_X, CAM_CHAIN_X = -0.090, -0.060, 0.082

PEAK_LIFT_CRANK_DEG = {"exhaust": 260.0, "intake": 460.0}
LOBE_LIFT = 0.0085


def build():
    _crankshaft()
    for k in range(2):
        _rod_and_piston(k)
    _camshafts()
    _valves()
    _cam_chain()
    _clutch()
    _gearbox()
    _balancer()
    _shift_drum_and_forks()
    _oil_pump()


def _steel():
    return materials.get("forged_steel")


def _reg_comp(obj, asm, idx, slug, title, mat=None, **kw):
    return parts.register_component(asm, idx, slug, title, obj, material=mat, **kw)


def pin_pos(k):
    """Crank pin centre of cylinder k at crank angle 0."""
    a = math.radians(PHASE[k])
    return C + (AXIS * math.cos(a) + FWD * -math.sin(a)) * R + Vector((CYL_X[k], 0, 0))


def piston_d(k):
    """Gudgeon pin distance from the crank along the cylinder axis."""
    a = math.radians(PHASE[k])
    return R * math.cos(a) + math.sqrt(ROD ** 2 - (R * math.sin(a)) ** 2)


def gear(name, teeth, r_pitch, width, centre, x, bore=0.0, dogs=0, dog_side=1):
    """Spur gear in the YZ plane centred on ``centre`` at X = ``x``..``x + width``."""
    m = 2 * r_pitch / teeth
    outline = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        da = math.pi / teeth
        for frac, rr in ((-0.5, r_pitch - 1.25 * m), (-0.22, r_pitch - 0.2 * m),
                         (-0.10, r_pitch + 1.0 * m), (0.10, r_pitch + 1.0 * m), (0.22, r_pitch - 0.2 * m)):
            t = a + frac * 2 * da
            outline.append((rr * math.cos(t), rr * math.sin(t)))
    plate = geom.slab(name, outline, 0.0, width)
    if bore > 0.0:
        geom.boolean_difference(plate, [geom.cylinder(f"{name}_bore", bore, width * 3.0, segments=24, axis="Z")])
    pieces = [plate]
    if dogs > 0 and r_pitch > 0.020:
        r_in = max(bore + 0.0025, 0.42 * r_pitch)
        r_out = min(r_pitch - 1.6 * m, 0.74 * r_pitch)
        if r_out - r_in > 0.003:
            z_dog = (0.5 * width + 0.0018) if dog_side > 0 else (-0.5 * width - 0.0018)
            for d_idx in range(dogs):
                a_mid = 2.0 * math.pi * d_idx / dogs
                da_d = math.pi / (dogs * 1.45)
                pts = ([(r_in * math.cos(a_mid - da_d + 2 * da_d * i / 4),
                         r_in * math.sin(a_mid - da_d + 2 * da_d * i / 4)) for i in range(5)]
                       + [(r_out * math.cos(a_mid + da_d - 2 * da_d * i / 4),
                           r_out * math.sin(a_mid + da_d - 2 * da_d * i / 4)) for i in range(5)])
                pieces.append(geom.slab(f"{name}_dog_{d_idx}", pts, z_dog, 0.0036))
    g_obj = geom.join(pieces, name) if len(pieces) > 1 else plate
    for v in g_obj.data.vertices:
        lx, ly, lz = v.co
        v.co = (x + lz, centre.y + lx, centre.z + ly)
    g_obj.data.update()
    geom.recalc_normals(g_obj)
    geom.triangulate(g_obj)
    return g_obj


def _disc_x(name, r, x0, x1, centre, segments=36):
    return geom.cylinder_between(name, Vector((x0, centre.y, centre.z)), Vector((x1, centre.y, centre.z)),
                                 r, segments=segments)


def _tube_x(name, r_in, r_out, x0, x1, centre, segments=32):
    prof = [(r_in, x0), (r_out, x0), (r_out, x1), (r_in, x1)]
    obj = geom.revolve(name, prof, segments=segments, axis="X", closed_profile=True)
    geom.transform(obj, location=(0.0, centre.y, centre.z))
    return obj


def _half_shell_bearing(name, r_in, r_out, width, centre, x_mid, upper=True):
    """180-degree split plain bearing insert (Kawasaki 92139 / 92028) with locating tang."""
    n = 18
    a_start = 0.0 if upper else math.pi
    pts = []
    for i in range(n + 1):
        a = a_start + math.pi * i / n
        pts.append((r_out * math.cos(a), r_out * math.sin(a)))
    for i in range(n, -1, -1):
        a = a_start + math.pi * i / n
        pts.append((r_in * math.cos(a), r_in * math.sin(a)))
    shell = geom.slab(name, pts, 0.0, width)
    for v in shell.data.vertices:
        ly, lz, lx = v.co
        v.co = (x_mid + lx, centre.y + ly, centre.z + lz)
    shell.data.update()
    geom.recalc_normals(shell)
    return shell


# ---------------------------------------------------------------- E1321: crankshaft, rods & pistons


def _web(name, pin, x):
    """Forged crank web with pin boss and opposite counterweight sector."""
    to_pin = (pin - C)
    to_pin.x = 0.0
    a0 = math.atan2(to_pin.z, to_pin.y)
    pts = geom.circle_points(R * math.cos(a0), R * math.sin(a0), 0.024, 20)
    pts += geom.circle_points(0.0, 0.0, 0.026, 20)
    for i in range(15):
        a = a0 + math.pi + math.radians(-70 + 140 * i / 14)
        pts.append((0.052 * math.cos(a), 0.052 * math.sin(a)))
    outline = geom.convex_hull(pts)
    web = geom.slab(name, outline, 0.0, 0.013)
    for v in web.data.vertices:
        ly, lz, lx = v.co
        v.co = (x + lx, C.y + ly, C.z + lz)
    web.data.update()
    geom.recalc_normals(web)
    geom.triangulate(web)
    return web


def _crankshaft():
    asm = parts.register_assembly(
        SYSTEM, 19, "crankshaft", "Crankshaft (180 deg) & rotor drive assembly (E1321)",
        pivot=tuple(C), explode_dir=(0, -0.3, -1), explode_dist=0.30,
        rotation_axis="1,0,0", crank_type="180 degree parallel twin",
        stroke_mm=refs.STROKE * 1000, primary_teeth=42,
    )

    pieces = []
    for x0, x1 in ((-0.118, -0.080), (-0.012, 0.012), (0.080, 0.122)):
        pieces.append(_disc_x(f"crank_journal_{x0:.3f}", 0.018, x0, x1, C, 32))
    # Tapered left rotor snout (x = 0.122 -> 0.150)
    snout = geom.revolve("crank_taper_snout", [
        (0.0, 0.122), (0.017, 0.122), (0.013, 0.148), (0.006, 0.148), (0.006, 0.128), (0.0, 0.128),
    ], segments=28, axis="X", closed_profile=True)
    geom.transform(snout, location=(0.0, C.y, C.z))
    pieces.append(snout)
    for k in range(2):
        pin = pin_pos(k)
        x = CYL_X[k]
        cpin = geom.cylinder_between(f"crank_pin_{k}", pin - Vector((0.012, 0, 0)),
                                     pin + Vector((0.012, 0, 0)), 0.019, segments=28)
        geom.boolean_difference(cpin, [
            geom.cylinder_between(f"crank_pin_oil_{k}", pin - Vector((0.026, 0, 0)),
                                  pin + Vector((0.026, 0, 0)), 0.0055, segments=16),
        ])
        pieces.append(cpin)
        for side in (-1, 1):
            pieces.append(_web(f"crank_web_{k}_{side}", pin, x + side * 0.0185))
    pieces.append(gear("primary_drive_gear", 42, 0.134 * 42 / 130, 0.014, C, PRIMARY_X))
    pieces.append(gear("balancer_drive_gear", 40, 0.050, 0.010, C, BALANCE_X))
    pieces.append(gear("cam_chain_sprocket", 18, 0.020, 0.008, C, CAM_CHAIN_X))
    crank = geom.join(pieces, "forged_crankshaft")
    geom.smooth(crank, 35)
    _reg_comp(crank, asm, 1, "forged_crankshaft",
                             "Forged 180-deg crankshaft w/ 42T primary & 18T cam gears (13031)",
                             _steel(), pivot=tuple(C))

    # Woodruff key (555) on tapered rotor snout
    key = geom.box("rotor_woodruff_key", (0.012, 0.004, 0.0055), center=(0.134, C.y, C.z + 0.0145))
    _reg_comp(key, asm, 2, "rotor_woodruff_key",
                             "Generator rotor woodruff key (555)",
                             _steel(), pivot=(0.134, C.y, C.z + 0.0145),
                             explode_dir=(0, 0, 1), explode_dist=0.05)

    # Starter one-way clutch & gear behind generator rotor
    sprag = gear("starter_clutch_gear", 56, 0.054, 0.009, C, 0.112, bore=0.0185)
    geom.smooth(sprag, 35)
    _reg_comp(sprag, asm, 3, "starter_clutch_gear",
                             "Starter one-way clutch & driven gear (13194/16085)",
                             _steel(), pivot=(0.112, C.y, C.z),
                             explode_dir=(1, 0, 0), explode_dist=0.08)

    # Cup-shaped permanent-magnet generator flywheel rotor (21007)
    rotor = geom.revolve("generator_rotor_cup", [
        (0.014, 0.120), (0.026, 0.120), (0.026, 0.143), (0.058, 0.143),
        (0.058, 0.118), (0.062, 0.118), (0.062, 0.147), (0.014, 0.147),
    ], segments=44, axis="X", closed_profile=True)
    geom.transform(rotor, location=(0.0, C.y, C.z))
    geom.smooth(rotor, 35)
    _reg_comp(rotor, asm, 4, "generator_rotor",
                             "Generator flywheel magnet rotor (21007)",
                             materials.get("black_anodised"), pivot=(0.133, C.y, C.z),
                             explode_dir=(1, 0, 0), explode_dist=0.13)

    # Rotor washer (92200) & M12x35 flange bolt (92153)
    rw = hardware.place(hardware.washer("rotor_washer", 0.0125, 0.030, 0.0035), (0.147, C.y, C.z), (1, 0, 0))
    geom.smooth(rw, 35)
    _reg_comp(rw, asm, 5, "rotor_washer",
                             "Generator rotor plain washer 12.5x30x3.5 (92200)",
                             materials.get("zinc_steel"), pivot=(0.147, C.y, C.z),
                             explode_dir=(1, 0, 0), explode_dist=0.17)

    rb = hardware.place(hardware.hex_bolt("rotor_bolt", 0.012, 0.035, flange=True), (0.1505, C.y, C.z), (1, 0, 0))
    geom.smooth(rb, 35)
    _reg_comp(rb, asm, 6, "rotor_bolt",
                             "Generator rotor flange bolt M12x35 (92153)",
                             materials.get("zinc_steel"), pivot=(0.1505, C.y, C.z),
                             explode_dir=(1, 0, 0), explode_dist=0.21, torque_nm=155)


def _rod_and_piston(k):
    side = "right" if k == 0 else "left"
    pin = pin_pos(k)
    d = piston_d(k)
    small = C + AXIS * d + Vector((CYL_X[k], 0, 0))
    shank_dir = (small - pin).normalized()
    perp = shank_dir.cross(Vector((1, 0, 0))).normalized()

    # ---------------- SYS-D_20/21: Split forged connecting rod assembly (E1321)
    rod_asm = parts.register_assembly(
        SYSTEM, 20 + k, f"con_rod_{side}",
        f"Connecting rod assembly, {side} cylinder (13251)",
        pivot=tuple(pin), explode_dir=tuple(AXIS), explode_dist=0.30,
        rod_length_mm=ROD * 1000, small_end=",".join(f"{v:.4f}" for v in small),
    )

    # Upper rod beam: small-end eye + H/I-beam shank + upper half of big-end saddle + bolt ears
    little = _tube_x(f"rod_small_{k}", 0.010, 0.0145, CYL_X[k] - 0.010, CYL_X[k] + 0.010, small, 24)
    shank = geom.loft(f"rod_shank_{k}", [
        [tuple(pin + shank_dir * 0.024 + Vector((dx, 0, 0)) + perp * dw)
         for dx, dw in ((-0.0085, -0.0105), (0.0085, -0.0105), (0.0085, 0.0105), (-0.0085, 0.0105))],
        [tuple(small - shank_dir * 0.012 + Vector((dx, 0, 0)) + perp * dw)
         for dx, dw in ((-0.0075, -0.0070), (0.0075, -0.0070), (0.0075, 0.0070), (-0.0075, 0.0070))],
    ])
    # Upper big-end half-arch + bolt bosses along +/- perp
    ang_base = math.atan2(shank_dir.z, shank_dir.y)
    up_pts = []
    for i in range(17):
        a = ang_base - 0.5 * math.pi + math.pi * i / 16
        up_pts.append((0.029 * math.cos(a), 0.029 * math.sin(a)))
    for i in range(16, -1, -1):
        a = ang_base - 0.5 * math.pi + math.pi * i / 16
        up_pts.append((0.0205 * math.cos(a), 0.0205 * math.sin(a)))
    up_arch = geom.slab(f"rod_up_arch_{k}", up_pts, 0.0, 0.020)
    for v in up_arch.data.vertices:
        ly, lz, lx = v.co
        v.co = (CYL_X[k] + lx, pin.y + ly, pin.z + lz)
    up_arch.data.update()
    geom.recalc_normals(up_arch)

    ear_pieces = [little, shank, up_arch]
    for s_ear in (-1, 1):
        ep = pin + perp * (s_ear * 0.0255) + shank_dir * 0.008
        ear_pieces.append(geom.cylinder_between(
            f"rod_up_ear_{k}_{s_ear}", ep - shank_dir * 0.008, ep + shank_dir * 0.010, 0.0068, segments=16))
    beam = geom.join(ear_pieces, f"rod_beam_{side}")
    geom.smooth(beam, 35)
    _reg_comp(beam, rod_asm, 1, f"rod_beam_{side}",
                             f"Forged I-beam connecting rod body ({side}, 13251)",
                             _steel(), pivot=tuple(pin))

    # Removable lower big-end cap
    cap_pts = []
    for i in range(17):
        a = ang_base + 0.5 * math.pi + math.pi * i / 16
        cap_pts.append((0.029 * math.cos(a), 0.029 * math.sin(a)))
    for i in range(16, -1, -1):
        a = ang_base + 0.5 * math.pi + math.pi * i / 16
        cap_pts.append((0.0205 * math.cos(a), 0.0205 * math.sin(a)))
    cap_arch = geom.slab(f"rod_cap_arch_{k}", cap_pts, 0.0, 0.020)
    for v in cap_arch.data.vertices:
        ly, lz, lx = v.co
        v.co = (CYL_X[k] + lx, pin.y + ly, pin.z + lz)
    cap_arch.data.update()
    geom.recalc_normals(cap_arch)
    cap_pieces = [cap_arch]
    for s_ear in (-1, 1):
        ep = pin + perp * (s_ear * 0.0255) - shank_dir * 0.008
        cap_pieces.append(geom.cylinder_between(
            f"rod_cap_ear_{k}_{s_ear}", ep - shank_dir * 0.009, ep + shank_dir * 0.008, 0.0068, segments=16))
    cap = geom.join(cap_pieces, f"big_end_cap_{side}")
    geom.smooth(cap, 35)
    _reg_comp(cap, rod_asm, 2, f"big_end_cap_{side}",
                             "Split big-end bearing cap (13251)",
                             _steel(), pivot=tuple(pin - shank_dir * 0.022),
                             explode_dir=tuple(-shank_dir), explode_dist=0.07)

    # Split plain big-end bearing half-shells (92139/A/B)
    sh_up = _half_shell_bearing(f"rod_shell_up_{k}", 0.019, 0.0205, 0.018, pin, CYL_X[k], upper=True)
    geom.smooth(sh_up, 35)
    _reg_comp(sh_up, rod_asm, 3, "bearing_shell_upper",
                             "Upper big-end plain bearing shell (92139)",
                             materials.get("stainless_steel"), pivot=tuple(pin + shank_dir * 0.018),
                             explode_dir=(1 if k else -1, 0, 0), explode_dist=0.05)

    sh_dn = _half_shell_bearing(f"rod_shell_dn_{k}", 0.019, 0.0205, 0.018, pin, CYL_X[k], upper=False)
    geom.smooth(sh_dn, 35)
    _reg_comp(sh_dn, rod_asm, 4, "bearing_shell_lower",
                             "Lower big-end plain bearing shell (92139)",
                             materials.get("stainless_steel"), pivot=tuple(pin - shank_dir * 0.018),
                             explode_dir=tuple(-shank_dir), explode_dist=0.04)

    # 2x big-end bolts (92153, M8x38) inserted from upper ear down through cap + 2x nuts (92015)
    for idx_b, s_ear in enumerate((-1, 1), start=1):
        b_top = pin + perp * (s_ear * 0.0255) + shank_dir * 0.018
        b_bot = pin + perp * (s_ear * 0.0255) - shank_dir * 0.017
        bolt = hardware.place(hardware.hex_bolt(f"rod_bolt_{k}_{idx_b}", 0.008, 0.036, flange=True),
                              b_top, shank_dir)
        geom.smooth(bolt, 35)
        _reg_comp(bolt, rod_asm, 4 + idx_b, f"big_end_bolt_{idx_b}",
                                 f"Connecting rod big-end bolt M8x36 #{idx_b} (92153)",
                                 materials.get("black_oxide"), pivot=tuple(b_top),
                                 explode_dir=tuple(shank_dir), explode_dist=0.06, torque_nm=36)

        nut = hardware.place(hardware.nut(f"rod_nut_{k}_{idx_b}", 0.008, flange=True),
                             b_bot, -shank_dir)
        geom.smooth(nut, 35)
        _reg_comp(nut, rod_asm, 6 + idx_b, f"big_end_nut_{idx_b}",
                                 f"Connecting rod big-end flange nut M8 #{idx_b} (92015)",
                                 materials.get("black_oxide"), pivot=tuple(b_bot),
                                 explode_dir=tuple(-shank_dir), explode_dist=0.11, torque_nm=36)

    # ---------------- SYS-D_22/23: Piston, 3 rings, gudgeon pin & wire circlips (E1321)
    pis_asm = parts.register_assembly(
        SYSTEM, 22 + k, f"piston_{side}",
        f"Piston, rings & gudgeon pin assembly, {side} cylinder (13001)",
        pivot=tuple(small), explode_dir=tuple(AXIS), explode_dist=0.40,
        bore_mm=refs.BORE * 1000,
        slide_axis_gltf=",".join(f"{v:.4f}" for v in (AXIS.x, AXIS.z, -AXIS.y)),
        crown_at_tdc_mm=round((R + ROD + COMP_H) * 1000, 1),
    )

    bore_r = refs.BORE / 2 - 0.0002
    profile = [
        (0.0, COMP_H - 0.006), (bore_r - 0.0045, COMP_H - 0.006),
        (bore_r - 0.0032, -0.018), (bore_r - 0.0006, -0.018),
        (bore_r - 0.0003, 0.012),
        # Oil ring groove (z = 0.013..0.0155)
        (bore_r, 0.013), (bore_r - 0.0022, 0.013), (bore_r - 0.0022, 0.0155), (bore_r, 0.0155),
        # Second scraper ring groove (z = 0.018..0.0195)
        (bore_r, 0.018), (bore_r - 0.0020, 0.018), (bore_r - 0.0020, 0.0195), (bore_r, 0.0195),
        # Top compression ring groove (z = 0.0225..0.024)
        (bore_r, 0.0225), (bore_r - 0.0020, 0.0225), (bore_r - 0.0020, 0.024), (bore_r, 0.024),
        (bore_r, COMP_H - 0.0015), (bore_r - 0.0025, COMP_H),
        (0.018, COMP_H + 0.0014), (0.0, COMP_H + 0.0018),
    ]
    piston = geom.revolve(f"piston_crown_{k}", profile, segments=48, axis="Z", closed_profile=True)
    # Bore gudgeon pin tunnel through piston bosses BEFORE assigning material
    pin_tunnel = geom.cylinder(f"piston_pin_bore_{k}", 0.0101, 0.095, segments=24, axis="X")
    geom.boolean_difference(piston, [pin_tunnel])
    piston.data.transform(Matrix.Translation(small) @ Matrix.Rotation(TILT, 4, "X"))
    piston.data.update()
    geom.smooth(piston, 35)
    _reg_comp(piston, pis_asm, 1, "piston_body",
                             "Forged 83 mm aluminium piston w/ ring grooves (13001)",
                             materials.get("polished_aluminium"), pivot=tuple(small + AXIS * 0.010))

    # Three split piston rings (top compression, second scraper, oil control — 13008)
    ring_specs = [
        (2, "top_compression_ring", "Top compression piston ring (13008)", 0.0232, 0.0013, 0.075),
        (3, "second_scraper_ring", "Second scraper piston ring (13008)", 0.0187, 0.0013, 0.052),
        (4, "oil_control_ring", "3-piece oil control piston ring (13008)", 0.0142, 0.0022, 0.032),
    ]
    for c_idx, r_slug, r_title, z_off, r_h, exp_d in ring_specs:
        r_prof = [(bore_r - 0.0019, -0.5 * r_h), (bore_r + 0.0002, -0.5 * r_h),
                  (bore_r + 0.0002, 0.5 * r_h), (bore_r - 0.0019, 0.5 * r_h)]
        ring = geom.revolve(f"{r_slug}_{k}", r_prof, segments=44, axis="Z",
                            angle=math.radians(352.0), start=math.radians(4.0), closed_profile=True)
        ring.data.transform(Matrix.Translation(small + AXIS * z_off) @ Matrix.Rotation(TILT, 4, "X"))
        ring.data.update()
        geom.smooth(ring, 35)
        _reg_comp(ring, pis_asm, c_idx, r_slug, r_title,
                                 _steel(), pivot=tuple(small + AXIS * z_off),
                                 explode_dir=tuple(AXIS), explode_dist=exp_d)

    # Hollow hardened steel gudgeon wrist pin (13002: OD 20 mm, ID 13 mm, L 58 mm)
    gudgeon = _tube_x(f"gudgeon_pin_{k}", 0.0065, 0.010, CYL_X[k] - 0.029, CYL_X[k] + 0.029, small, 28)
    geom.smooth(gudgeon, 35)
    _reg_comp(gudgeon, pis_asm, 5, "gudgeon_pin",
                             "Hollow hardened gudgeon wrist pin 20x58 mm (13002)",
                             materials.get("chrome"), pivot=tuple(small),
                             explode_dir=(-1 if k == 0 else 1, 0, 0), explode_dist=0.07)

    # 2x internal gudgeon pin circlips (92036)
    for c_side, s_sign, c_num in (("right", -1, 6), ("left", 1, 7)):
        clip_x = CYL_X[k] + s_sign * 0.0305
        clip = hardware.place(hardware.circlip(f"pin_clip_{k}_{c_side}", 0.020, wire_d=0.0012, internal=True),
                              (clip_x, small.y, small.z), (s_sign, 0, 0))
        geom.smooth(clip, 30)
        _reg_comp(clip, pis_asm, c_num, f"pin_circlip_{c_side}",
                                 f"Gudgeon pin retaining circlip 20 mm ({c_side}, 92036)",
                                 materials.get("black_oxide"), pivot=(clip_x, small.y, small.z),
                                 explode_dir=(s_sign, 0, 0), explode_dist=0.11)


# ---------------------------------------------------------------- E1230 & E1210: camshafts, valves & cam chain


def _cam_point(f_sign):
    return C + AXIS * CAM_D + FWD * (CAM_F * f_sign)


def _valve_axis(f_sign):
    ang = math.radians(11.0) * f_sign
    return (AXIS * math.cos(ang) + FWD * math.sin(ang)).normalized()


def _lobe(name, centre, x, nose_dir, width=0.013):
    base, lift = 0.0165, LOBE_LIFT
    a_n = math.atan2(nose_dir.z, nose_dir.y)
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        c = math.cos(a - a_n)
        r = base + (lift * c ** 3 if c > 0 else 0.0)
        pts.append((r * math.cos(a), r * math.sin(a)))
    lobe = geom.slab(name, pts, 0.0, width)
    for v in lobe.data.vertices:
        ly, lz, lx = v.co
        v.co = (x + lx, centre.y + ly, centre.z + lz)
    lobe.data.update()
    geom.recalc_normals(lobe)
    geom.triangulate(lobe)
    return lobe


def _camshafts():
    """Fiche E1230: hollow camshaft (49118/49118A) + bolted 34T sprocket (12046) + 2x M6 flange bolts (92003)."""
    for idx, (name, f_sign, pno) in ((24, ("intake", -1, "49118")), (25, ("exhaust", 1, "49118A"))):
        c = _cam_point(f_sign)
        asm = parts.register_assembly(
            SYSTEM, idx, f"{name}_camshaft",
            f"{name.title()} camshaft & 34T sprocket assembly ({pno})",
            pivot=tuple(c), explode_dir=tuple(AXIS * 1.0 + FWD * f_sign * 0.5), explode_dist=0.35,
            rotation_axis="1,0,0", speed_ratio=0.5, sprocket_teeth=34,
            peak_lift_crank_deg=PEAK_LIFT_CRANK_DEG[name], lobe_lift_mm=LOBE_LIFT * 1000,
        )

        # Ground hollow camshaft + 4 lobes + left sprocket mounting flange
        pieces = [_tube_x(f"{name}_cam_tube", 0.006, 0.0115, -0.105, CAM_CHAIN_X - 0.003, c, 28)]
        # Bearing journals & left 2-bolt sprocket carrier flange
        for jx in (-0.088, 0.0, 0.068):
            pieces.append(_disc_x(f"{name}_cam_j_{jx:.2f}", 0.0125, jx - 0.008, jx + 0.008, c, 28))
        pieces.append(_disc_x(f"{name}_cam_flange", 0.023, CAM_CHAIN_X - 0.007, CAM_CHAIN_X - 0.003, c, 28))
        to_valve = -_valve_axis(f_sign)
        for k in range(2):
            peak = PEAK_LIFT_CRANK_DEG[name] + PHASE[k]
            nose = Matrix.Rotation(-math.radians(peak / 2), 3, "X") @ to_valve
            for s in (-1, 1):
                pieces.append(_lobe(f"{name}_lobe_{k}_{s}", c, CYL_X[k] + s * 0.0165, nose))
        shaft = geom.join(pieces, f"{name}_camshaft_body")
        geom.smooth(shaft, 35)
        _reg_comp(shaft, asm, 1, f"{name}_cam_body",
                                 f"Ground hollow {name} camshaft ({pno})",
                                 _steel(), pivot=tuple(c))

        # 34T cam sprocket (12046) with 4 lightening windows & 2 M6 bolt holes at r = 16 mm
        spr = gear(f"{name}_cam_spr_34t", 34, 0.0365, 0.0065, c, CAM_CHAIN_X, bore=0.0115)
        holes = []
        for w_i in range(4):
            wa = math.radians(45.0 + 90.0 * w_i)
            holes.append(geom.cylinder(f"{name}_spr_win_{w_i}", 0.0055, 0.025, segments=16, axis="X",
                                       center=(CAM_CHAIN_X, c.y + 0.023 * math.cos(wa), c.z + 0.023 * math.sin(wa))))
        for b_i in (-1, 1):
            holes.append(geom.cylinder(f"{name}_spr_bh_{b_i}", 0.0033, 0.025, segments=14, axis="X",
                                       center=(CAM_CHAIN_X, c.y, c.z + b_i * 0.0165)))
        geom.boolean_difference(spr, holes)
        geom.smooth(spr, 35)
        _reg_comp(spr, asm, 2, "cam_sprocket_34t",
                                 "34T timing chain camshaft sprocket (12046)",
                                 materials.get("black_oxide"), pivot=(CAM_CHAIN_X, c.y, c.z),
                                 explode_dir=(1, 0, 0), explode_dist=0.06)

        # 2x M6x12 flange bolts (92003) bolting sprocket to cam flange
        for b_idx, b_sign in enumerate((-1, 1), start=1):
            bp = (CAM_CHAIN_X + 0.0033, c.y, c.z + b_sign * 0.0165)
            bolt = hardware.place(hardware.hex_bolt(f"{name}_spr_bolt_{b_idx}", 0.006, 0.012, flange=True),
                                  bp, (1, 0, 0))
            geom.smooth(bolt, 35)
            _reg_comp(bolt, asm, 2 + b_idx, f"sprocket_bolt_{b_idx}",
                                     f"Camshaft sprocket flange bolt M6x12 #{b_idx} (92003)",
                                     materials.get("black_oxide"), pivot=bp,
                                     explode_dir=(1, 0, 0), explode_dist=0.10, torque_nm=15)


def _valves():
    """Fiche E1210: each cylinder side's intake/exhaust valve pair as an individual assembly of
    tulip valves, stem seals & lower seats, coil springs, retainers & collets, shims, and buckets."""
    idx = 26
    for k in range(2):
        side = "right" if k == 0 else "left"
        for name, f_sign, head_r, pno in (("intake", -1, 0.0165, "12004"), ("exhaust", 1, 0.0145, "12005")):
            ax = _valve_axis(f_sign)
            asm_piv = C + AXIS * (DECK + 0.04) + FWD * (0.020 * f_sign) + Vector((CYL_X[k], 0, 0))
            asm = parts.register_assembly(
                SYSTEM, idx, f"valves_{name}_{side}",
                f"{name.title()} valve & spring pair, {side} cylinder (E1210)",
                pivot=tuple(asm_piv), explode_dir=tuple(ax), explode_dist=0.25,
                lift_axis_gltf=",".join(f"{c:.4f}" for c in (ax.x, ax.z, -ax.y)),
                head_diameter_mm=round(head_r * 2000, 1),
            )
            comp = 1
            for v_num, s in enumerate((-1, 1), start=1):
                x = CYL_X[k] + s * 0.0165
                seat = C + AXIS * (DECK + 0.004) + FWD * (0.020 * f_sign) + Vector((x, 0, 0))

                # 1. Tulip poppet valve (12004/12005) with 45-deg seat & keeper groove
                v_prof = [
                    (0.0, 0.0), (head_r - 0.0012, 0.0005), (head_r, 0.0016),
                    (head_r - 0.0018, 0.0034), (0.0052, 0.0095), (0.00275, 0.018),
                    (0.00275, 0.068), (0.00215, 0.0685), (0.00215, 0.0705),
                    (0.00275, 0.071), (0.00275, 0.074), (0.0, 0.074),
                ]
                valve = hardware.place(geom.revolve(f"valve_{name}_{k}_{v_num}", v_prof, segments=28, axis="Z"),
                                       seat, ax)
                geom.smooth(valve, 35)
                _reg_comp(valve, asm, comp, f"poppet_valve_{v_num}",
                                         f"{name.title()} poppet valve #{v_num} ({pno})",
                                         materials.get("stainless_steel"), pivot=tuple(seat),
                                         explode_dir=tuple(-ax), explode_dist=0.05)
                comp += 1

                # 2. Lower spring seat washer (16007) + stem oil seal (92049)
                seat_w = hardware.place(hardware.washer(f"v_seat_{name}_{k}_{v_num}", 0.010, 0.023, 0.0018),
                                        seat + ax * 0.027, ax)
                seal_o = hardware.place(hardware.oil_seal(f"v_seal_{name}_{k}_{v_num}", 0.0055, 0.011, 0.0085),
                                        seat + ax * 0.0285, ax)
                seat_seal = geom.join([seat_w, seal_o], f"seat_and_seal_{name}_{k}_{v_num}")
                geom.smooth(seat_seal, 35)
                _reg_comp(seat_seal, asm, comp, f"spring_seat_seal_{v_num}",
                                         f"Lower spring seat (16007) & stem seal (92049) #{v_num}",
                                         materials.get("zinc_steel"), pivot=tuple(seat + ax * 0.028),
                                         explode_dir=tuple(ax), explode_dist=0.02)
                comp += 1

                # 3. Helical coil valve spring (49078)
                spr = hardware.place(hardware.coil_spring(f"v_spring_{name}_{k}_{v_num}",
                                                          mean_d=0.020, wire_d=0.0028,
                                                          free_length=0.036, coils=6.5),
                                     seat + ax * 0.0288, ax)
                geom.smooth(spr, 35)
                _reg_comp(spr, asm, comp, f"valve_spring_{v_num}",
                                         f"Helical valve spring #{v_num} (49078)",
                                         materials.get("black_oxide"), pivot=tuple(seat + ax * 0.046),
                                         explode_dir=tuple(ax), explode_dist=0.05)
                comp += 1

                # 4. Upper spring retainer (12009) & split collet keepers (12011)
                ret = hardware.place(geom.revolve(f"v_ret_{name}_{k}_{v_num}", [
                    (0.0024, 0.0), (0.0075, 0.0), (0.0075, 0.003),
                    (0.0115, 0.003), (0.0115, 0.0055), (0.0028, 0.0055),
                ], segments=24, axis="Z", closed_profile=True), seat + ax * 0.064, ax)
                geom.smooth(ret, 35)
                _reg_comp(ret, asm, comp, f"retainer_collets_{v_num}",
                                         f"Upper spring retainer (12009) & split collets (12011) #{v_num}",
                                         materials.get("zinc_steel"), pivot=tuple(seat + ax * 0.067),
                                         explode_dir=tuple(ax), explode_dist=0.085)
                comp += 1

                # 5. Valve clearance shim pad (92180)
                shim = hardware.place(hardware.washer(f"v_shim_{name}_{k}_{v_num}", 0.0, 0.0095, 0.0028),
                                      seat + ax * 0.0735, ax)
                geom.smooth(shim, 35)
                _reg_comp(shim, asm, comp, f"clearance_shim_{v_num}",
                                         f"Hardened valve clearance shim 9.5 mm #{v_num} (92180)",
                                         _steel(), pivot=tuple(seat + ax * 0.075),
                                         explode_dir=tuple(ax), explode_dist=0.115)
                comp += 1

                # 6. Inverted bucket tappet (12032)
                b_prof = [
                    (0.0, 0.016), (0.0138, 0.016), (0.0142, 0.0155),
                    (0.0142, 0.0), (0.0124, 0.0), (0.0124, 0.0135), (0.0, 0.0135),
                ]
                bucket = hardware.place(geom.revolve(f"v_bucket_{name}_{k}_{v_num}", b_prof, segments=28,
                                                     axis="Z", closed_profile=True),
                                        seat + ax * 0.062, ax)
                geom.smooth(bucket, 35)
                _reg_comp(bucket, asm, comp, f"bucket_tappet_{v_num}",
                                         f"Inverted valve bucket tappet #{v_num} (12032)",
                                         materials.get("chrome"), pivot=tuple(seat + ax * 0.070),
                                         explode_dir=tuple(ax), explode_dist=0.145)
                comp += 1

            idx += 1


def _cam_chain():
    """Fiche E1230: silent timing chain (92057), front/rear/upper guides (12053/A/B),
    guide pivot bolt & collar, and hydraulic cam-chain tensioner assembly (12048)."""
    c_in = _cam_point(-1)
    c_ex = _cam_point(1)
    piv = (CAM_CHAIN_X, *((C + c_ex) / 2).yz)
    asm = parts.register_assembly(
        SYSTEM, 30, "cam_chain",
        "Silent cam chain, guides & hydraulic tensioner assembly (E1230)",
        pivot=piv, explode_dir=(1, 0, 0), explode_dist=0.20,
    )

    pts = (geom.circle_points(C.y, C.z, 0.022, 24)
           + geom.circle_points(c_in.y, c_in.z, 0.0385, 34)
           + geom.circle_points(c_ex.y, c_ex.z, 0.0385, 34))
    hull = geom.convex_hull(pts)
    loop = [(CAM_CHAIN_X, y, z) for y, z in hull]
    chain = geom.tube("silent_cam_chain", loop, 0.0042, segments=8, smooth=False, cyclic=True)
    geom.smooth(chain, 40)
    _reg_comp(chain, asm, 1, "silent_cam_chain",
                             "Multi-plate silent cam timing chain (92057)",
                             materials.get("chain_steel"), pivot=piv)

    # Front fixed guide blade (12053A) running up exhaust side
    fg_pts = [
        tuple(C + AXIS * 0.045 + FWD * 0.028 + Vector((CAM_CHAIN_X, 0, 0))),
        tuple(C + AXIS * 0.135 + FWD * 0.036 + Vector((CAM_CHAIN_X, 0, 0))),
        tuple(C + AXIS * 0.215 + FWD * 0.042 + Vector((CAM_CHAIN_X, 0, 0))),
    ]
    front_guide = geom.tube("cam_guide_front", fg_pts, 0.0055, segments=8)
    _reg_comp(front_guide, asm, 2, "front_chain_guide",
                             "Front fixed cam-chain slipper guide (12053A)",
                             materials.get("plastic_black_textured"), pivot=fg_pts[1],
                             explode_dir=(0, -1, 0.3), explode_dist=0.07)

    # Upper bridge guide between intake & exhaust sprockets (12053) + 2x M6 flange bolts
    up_mid = (c_in + c_ex) * 0.5 + AXIS * 0.042 + Vector((CAM_CHAIN_X, 0, 0))
    up_guide = geom.box("cam_guide_upper", (0.016, 0.068, 0.012), center=tuple(up_mid))
    geom.smooth(up_guide, 30)
    _reg_comp(up_guide, asm, 3, "upper_chain_guide",
                             "Upper cam-chain bridge damper guide (12053)",
                             materials.get("plastic_black_textured"), pivot=tuple(up_mid),
                             explode_dir=tuple(AXIS), explode_dist=0.07)

    for b_i, f_off in enumerate((-0.026, 0.026), start=1):
        bp = up_mid + FWD * f_off + AXIS * 0.006
        ub = hardware.place(hardware.hex_bolt(f"up_guide_bolt_{b_i}", 0.006, 0.018, flange=True),
                            bp, AXIS)
        geom.smooth(ub, 35)
        _reg_comp(ub, asm, 3 + b_i, f"upper_guide_bolt_{b_i}",
                                 f"Upper cam-chain guide bolt M6x18 #{b_i} (92154)",
                                 materials.get("zinc_steel"), pivot=tuple(bp),
                                 explode_dir=tuple(AXIS), explode_dist=0.11, torque_nm=12)

    # Rear pivoted tensioner slipper blade (12053B) + lower pivot bolt (92154) & collar (92152)
    rg_piv = C + AXIS * 0.045 - FWD * 0.026 + Vector((CAM_CHAIN_X, 0, 0))
    rg_pts = [
        tuple(rg_piv),
        tuple(C + AXIS * 0.135 - FWD * 0.029 + Vector((CAM_CHAIN_X, 0, 0))),
        tuple(C + AXIS * 0.215 - FWD * 0.039 + Vector((CAM_CHAIN_X, 0, 0))),
    ]
    rear_guide = geom.tube("cam_guide_rear", rg_pts, 0.006, segments=8)
    _reg_comp(rear_guide, asm, 6, "rear_tensioner_guide",
                             "Rear pivoted cam-chain tensioner guide (12053B)",
                             materials.get("plastic_black_textured"), pivot=rg_pts[1],
                             explode_dir=(0, 1, 0.2), explode_dist=0.06)

    p_col = hardware.place(hardware.bush("guide_pivot_collar", 0.0082, 0.013, 0.012),
                           rg_piv - Vector((0.006, 0, 0)), (1, 0, 0))
    geom.smooth(p_col, 35)
    _reg_comp(p_col, asm, 7, "guide_pivot_collar",
                             "Tensioner guide pivot collar (92152)",
                             materials.get("zinc_steel"), pivot=tuple(rg_piv),
                             explode_dir=(1, 0, 0), explode_dist=0.06)

    p_bolt = hardware.place(hardware.hex_bolt("guide_pivot_bolt", 0.008, 0.026, flange=True),
                            rg_piv + Vector((0.012, 0, 0)), (1, 0, 0))
    geom.smooth(p_bolt, 35)
    _reg_comp(p_bolt, asm, 8, "guide_pivot_bolt",
                             "Tensioner guide shoulder pivot bolt M8 (92154)",
                             materials.get("zinc_steel"), pivot=tuple(rg_piv + Vector((0.012, 0, 0))),
                             explode_dir=(1, 0, 0), explode_dist=0.10, torque_nm=22)

    # Hydraulic/ratchet cam-chain tensioner assembly (12048) mounted at rear of cylinder block
    t_mount = C + AXIS * 0.140 - FWD * 0.072 + Vector((CAM_CHAIN_X, 0, 0))
    t_dir = -FWD        # points rearwards away from cylinder block
    flange = hardware.place(geom.slab("tens_flange", [
        (-0.011, -0.024), (0.011, -0.024), (0.013, 0.0), (0.011, 0.024), (-0.011, 0.024), (-0.013, 0.0),
    ], 0.004, 0.008), t_mount, t_dir)
    barrel = hardware.place(geom.cylinder("tens_barrel", 0.0115, 0.036, segments=24, axis="Z",
                                          center=(0, 0, 0.020)), t_mount, t_dir)
    plunger = hardware.place(geom.cylinder("tens_plunger", 0.0065, 0.026, segments=18, axis="Z",
                                           center=(0, 0, -0.013)), t_mount, t_dir)
    t_body = geom.join([flange, barrel, plunger], "cam_chain_tensioner_body")
    geom.smooth(t_body, 35)
    _reg_comp(t_body, asm, 9, "tensioner_body",
                             "Automatic cam-chain tensioner body & ratchet plunger (12048)",
                             materials.get("cast_aluminium"), pivot=tuple(t_mount + t_dir * 0.016),
                             explode_dir=tuple(t_dir), explode_dist=0.10)

    t_or = hardware.place(hardware.o_ring("tens_oring", 0.018, 0.002), t_mount - t_dir * 0.002, t_dir)
    geom.smooth(t_or, 30)
    _reg_comp(t_or, asm, 10, "tensioner_o_ring",
                             "Cam-chain tensioner sealing O-ring 18x2 mm (92055)",
                             materials.get("rubber"), pivot=tuple(t_mount),
                             explode_dir=tuple(t_dir), explode_dist=0.06)

    for b_i, z_off in enumerate((-0.017, 0.017), start=1):
        bp = t_mount + AXIS * z_off + t_dir * 0.008
        tb = hardware.place(hardware.socket_bolt(f"tens_bolt_{b_i}", 0.006, 0.022), bp, t_dir)
        geom.smooth(tb, 35)
        _reg_comp(tb, asm, 10 + b_i, f"tensioner_mount_bolt_{b_i}",
                                 f"Cam-chain tensioner Allen bolt M6x22 #{b_i} (92151)",
                                 materials.get("zinc_steel"), pivot=tuple(bp),
                                 explode_dir=tuple(t_dir), explode_dist=0.14, torque_nm=10)

    cap_p = t_mount + t_dir * 0.038
    cap_b = hardware.place(hardware.hex_bolt("tens_cap_bolt", 0.010, 0.014, flange=True), cap_p, t_dir)
    geom.smooth(cap_b, 35)
    _reg_comp(cap_b, asm, 13, "tensioner_cap_bolt",
                             "Cam-chain tensioner spring cap bolt M10 (92153)",
                             materials.get("zinc_steel"), pivot=tuple(cap_p),
                             explode_dir=tuple(t_dir), explode_dist=0.17, torque_nm=20)


# ---------------------------------------------------------------- E1350: wet multi-plate clutch


def _clutch():
    """Fiche E1350: 88T outer basket (13095), sleeve & thrust washers, inner hub (13087),
    7 individual friction plates (13088) + 6 steel plates (13089), hub Belleville washer & M20 nut,
    pressure plate (13187), 5 coil springs (92081) + 5 M6 flange bolts (92154), pull-rod & release bearing."""
    asm = parts.register_assembly(
        SYSTEM, 31, "clutch",
        "Wet multi-plate clutch & 88T primary gear assembly (E1350)",
        pivot=tuple(CLUTCH), explode_dir=(-1, 0, 0), explode_dist=0.35,
        spec=refs.DATA["drivetrain"]["clutch"], primary_teeth=88, friction_plates=7,
        rotation_axis="1,0,0", speed_ratio=round(42 / 88, 4),
    )

    # 1. Clutch outer housing basket (13095) with 12 tang slots & riveted 88T primary driven gear
    basket_base = geom.revolve("clutch_basket_base", [
        (0.018, -0.074), (0.082, -0.074), (0.082, -0.080), (0.018, -0.080),
    ], segments=48, axis="X", closed_profile=True)
    geom.transform(basket_base, location=tuple(CLUTCH))
    fingers = []
    for f_i in range(12):
        a0 = 2.0 * math.pi * f_i / 12.0
        da = math.radians(10.5)
        pts = ([(0.0775 * math.cos(a0 - da + 2 * da * j / 3),
                 0.0775 * math.sin(a0 - da + 2 * da * j / 3)) for j in range(4)]
               + [(0.0835 * math.cos(a0 + da - 2 * da * j / 3),
                   0.0835 * math.sin(a0 + da - 2 * da * j / 3)) for j in range(4)])
        fg = geom.slab(f"clutch_finger_{f_i}", pts, 0.0, 0.038)
        for v in fg.data.vertices:
            ly, lz, lx = v.co
            v.co = (-0.098 + lx, CLUTCH.y + ly, CLUTCH.z + lz)
        fg.data.update()
        geom.recalc_normals(fg)
        fingers.append(fg)
    prim_gear = gear("primary_driven_gear", 88, 0.134 * 88 / 130, 0.014, CLUTCH, PRIMARY_X, bore=0.020)
    outer_housing = geom.join([basket_base, prim_gear] + fingers, "clutch_outer_housing")
    geom.smooth(outer_housing, 35)
    _reg_comp(outer_housing, asm, 1, "clutch_outer_housing",
                             "Die-cast clutch outer basket & 88T primary driven gear (13095)",
                             materials.get("cast_aluminium"), pivot=tuple(CLUTCH))

    # 2. Inner basket sleeve (92139) & thrust washer (92026)
    sleeve = hardware.place(hardware.bush("clutch_sleeve", 0.022, 0.030, 0.026),
                            (-0.072, CLUTCH.y, CLUTCH.z), (-1, 0, 0))
    tw = hardware.place(hardware.washer("clutch_thrust_w", 0.022, 0.046, 0.0025),
                        (-0.098, CLUTCH.y, CLUTCH.z), (-1, 0, 0))
    sl_obj = geom.join([sleeve, tw], "basket_sleeve_washer")
    geom.smooth(sl_obj, 35)
    _reg_comp(sl_obj, asm, 2, "basket_sleeve_washer",
                             "Clutch housing bearing sleeve (92139) & thrust washer (92026)",
                             _steel(), pivot=(-0.085, CLUTCH.y, CLUTCH.z),
                             explode_dir=(1, 0, 0), explode_dist=0.04)

    # 3. Splined inner clutch hub (13087) with 5 M6 spring bosses at r = 0.040
    hub_core = geom.revolve("clutch_inner_hub_core", [
        (0.013, -0.114), (0.054, -0.114), (0.054, -0.080),
        (0.059, -0.080), (0.059, -0.076), (0.013, -0.076),
    ], segments=44, axis="X", closed_profile=True)
    geom.transform(hub_core, location=tuple(CLUTCH))
    towers = [hub_core]
    for t_i in range(5):
        ta = 2.0 * math.pi * t_i / 5.0
        ty, tz = CLUTCH.y + 0.038 * math.cos(ta), CLUTCH.z + 0.038 * math.sin(ta)
        towers.append(geom.cylinder_between(f"clutch_tower_{t_i}",
                                            (-0.116, ty, tz), (-0.080, ty, tz), 0.0058, segments=16))
    hub = geom.join(towers, "clutch_inner_hub")
    geom.smooth(hub, 35)
    _reg_comp(hub, asm, 3, "clutch_inner_hub",
                             "Splined inner clutch hub w/ 5 spring posts (13087)",
                             materials.get("cast_aluminium"), pivot=(-0.096, CLUTCH.y, CLUTCH.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.04)

    # 4..16. 7x Friction plates (13088) interleaved with 6x Steel driven plates (13089)
    comp = 4
    x = -0.081
    f_num, s_num = 1, 1
    for i in range(13):
        is_fric = (i % 2 == 0)
        r_out, r_in = (0.0775, 0.057) if is_fric else (0.0725, 0.0545)
        thick = 0.0026 if is_fric else 0.0018
        ring = geom.revolve(f"clutch_plate_{i}", [
            (r_in, 0.0), (r_out, 0.0), (r_out, thick), (r_in, thick),
        ], segments=44, axis="X", closed_profile=True)
        geom.transform(ring, location=(x, CLUTCH.y, CLUTCH.z))
        geom.smooth(ring, 35)
        exp_d = 0.06 + 0.011 * i
        if is_fric:
            _reg_comp(ring, asm, comp, f"friction_plate_{f_num}",
                                     f"Clutch lined friction plate #{f_num} (13088)",
                                     materials.get("friction_plate"), pivot=(x, CLUTCH.y, CLUTCH.z),
                                     explode_dir=(-1, 0, 0), explode_dist=exp_d)
            f_num += 1
        else:
            _reg_comp(ring, asm, comp, f"steel_plate_{s_num}",
                                     f"Clutch tempered steel plate #{s_num} (13089)",
                                     _steel(), pivot=(x, CLUTCH.y, CLUTCH.z),
                                     explode_dir=(-1, 0, 0), explode_dist=exp_d)
            s_num += 1
        comp += 1
        x -= (thick + 0.0003)

    # 17 & 18. Hub Belleville spring washer (92022) & M20 hub locknut (92015)
    bw = hardware.place(hardware.washer("clutch_belleville", 0.020, 0.038, 0.0025),
                        (-0.114, CLUTCH.y, CLUTCH.z), (-1, 0, 0))
    geom.smooth(bw, 35)
    _reg_comp(bw, asm, comp, "hub_belleville_washer",
                             "Clutch hub Belleville spring washer 20x38 (92022)",
                             materials.get("black_oxide"), pivot=(-0.114, CLUTCH.y, CLUTCH.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.21)
    comp += 1

    hn = hardware.place(hardware.nut("clutch_hub_nut", 0.020, flange=False),
                        (-0.1165, CLUTCH.y, CLUTCH.z), (-1, 0, 0))
    geom.smooth(hn, 35)
    _reg_comp(hn, asm, comp, "hub_lock_nut",
                             "Clutch hub nut M20x1.5 (92015)",
                             materials.get("zinc_steel"), pivot=(-0.118, CLUTCH.y, CLUTCH.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.24, torque_nm=135)
    comp += 1

    # 19. Cast aluminium pressure plate (13187) with 5 spring pockets
    pp = geom.revolve("clutch_pressure_plate", [
        (0.015, -0.123), (0.075, -0.123), (0.075, -0.115),
        (0.056, -0.115), (0.056, -0.118), (0.015, -0.118),
    ], segments=48, axis="X", closed_profile=True)
    geom.transform(pp, location=tuple(CLUTCH))
    pockets = [geom.cylinder(f"pp_pocket_{i}", 0.010, 0.030, segments=18, axis="X",
                             center=(-0.120, CLUTCH.y + 0.038 * math.cos(2 * math.pi * i / 5),
                                     CLUTCH.z + 0.038 * math.sin(2 * math.pi * i / 5)))
               for i in range(5)]
    geom.boolean_difference(pp, pockets)
    geom.smooth(pp, 35)
    _reg_comp(pp, asm, comp, "pressure_plate",
                             "Cast aluminium clutch pressure plate (13187)",
                             materials.get("cast_aluminium"), pivot=(-0.120, CLUTCH.y, CLUTCH.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.27)
    comp += 1

    # 20..29. 5x Clutch coil springs (92081) + 5x M6x25 flange spring bolts (92154)
    for s_i in range(5):
        ta = 2.0 * math.pi * s_i / 5.0
        sy, sz = CLUTCH.y + 0.038 * math.cos(ta), CLUTCH.z + 0.038 * math.sin(ta)
        cs = hardware.place(hardware.coil_spring(f"clutch_spr_{s_i}", mean_d=0.0165, wire_d=0.0024,
                                                 free_length=0.028, coils=5.5),
                            (-0.098, sy, sz), (-1, 0, 0))
        geom.smooth(cs, 35)
        _reg_comp(cs, asm, comp, f"clutch_spring_{s_i + 1}",
                                 f"Clutch compression coil spring #{s_i + 1} (92081)",
                                 materials.get("black_oxide"), pivot=(-0.112, sy, sz),
                                 explode_dir=(-1, 0, 0), explode_dist=0.31)
        comp += 1

    for s_i in range(5):
        ta = 2.0 * math.pi * s_i / 5.0
        sy, sz = CLUTCH.y + 0.038 * math.cos(ta), CLUTCH.z + 0.038 * math.sin(ta)
        sb = hardware.place(hardware.hex_bolt(f"clutch_sbolt_{s_i}", 0.006, 0.025, flange=True),
                            (-0.126, sy, sz), (-1, 0, 0))
        geom.smooth(sb, 35)
        _reg_comp(sb, asm, comp, f"spring_bolt_{s_i + 1}",
                                 f"Clutch spring retaining flange bolt M6x25 #{s_i + 1} (92154)",
                                 materials.get("zinc_steel"), pivot=(-0.126, sy, sz),
                                 explode_dir=(-1, 0, 0), explode_dist=0.35, torque_nm=10)
        comp += 1

    # 30 & 31. Release ball bearing 15x28x7 (92045) & mushroom clutch pull-rod (13116)
    rb = hardware.place(hardware.ball_bearing("clutch_rel_brg", 0.015, 0.028, 0.007, balls=8),
                        (-0.118, CLUTCH.y, CLUTCH.z), (-1, 0, 0))
    geom.smooth(rb, 35)
    _reg_comp(rb, asm, comp, "release_ball_bearing",
                             "Clutch release ball bearing 6902 15x28x7 (92045)",
                             _steel(), pivot=(-0.121, CLUTCH.y, CLUTCH.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.30)
    comp += 1

    pull = geom.revolve("clutch_pull_rod", [
        (0.0, -0.146), (0.0045, -0.146), (0.0045, -0.141), (0.0032, -0.140),
        (0.0032, -0.135), (0.0045, -0.134), (0.0045, -0.115),
        (0.0095, -0.115), (0.0095, -0.112), (0.0, -0.112),
    ], segments=24, axis="X", closed_profile=True)
    geom.transform(pull, location=tuple(CLUTCH))
    geom.smooth(pull, 35)
    _reg_comp(pull, asm, comp, "release_pull_rod",
                             "Clutch release pull-rod (13116)",
                             materials.get("chrome"), pivot=(-0.130, CLUTCH.y, CLUTCH.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.38)


# ---------------------------------------------------------------- E1361 & E1323: 6-speed gearbox & balancer


def _gearbox():
    """Fiche E1361: 6-speed constant-mesh dog-engagement mainshaft (13127) and countershaft (13128)
    with individual gears, axial dog teeth, thrust washers, lugged circlips, and end bearings."""
    centre_dist = (OUTPUT - CLUTCH).length
    ratios = refs.DATA["drivetrain"]["gear_ratios"]
    order = {2: -0.055, 6: -0.035, 3: -0.015, 4: 0.005, 5: 0.025, 1: 0.045}
    ratios_str = ", ".join(f"{g['gear']}:{g['teeth']}" for g in ratios)

    # ---------------- SYS-D_32: Mainshaft (input) assembly
    m_asm = parts.register_assembly(
        SYSTEM, 32, "mainshaft",
        "Transmission mainshaft (input) 6-speed gear assembly (13127)",
        pivot=tuple(CLUTCH), explode_dir=(0, 0.3, 0.8), explode_dist=0.30,
        rotation_axis="1,0,0", gears=6, ratios=ratios_str,
        centre_distance_mm=round(centre_dist * 1000, 1),
    )

    m_spindle = _disc_x("mainshaft_spindle", 0.0115, -0.118, 0.068, CLUTCH, 28)
    # Integral 1st drive gear machined on mainshaft
    g1 = next(g for g in ratios if g["gear"] == 1)
    d1_n, dr1 = (int(t) for t in g1["teeth"].split("/"))
    g1_obj = gear("main_gear_1_int", dr1, centre_dist * dr1 / (d1_n + dr1), 0.011, CLUTCH, order[1])
    m_shaft_obj = geom.join([m_spindle, g1_obj], "mainshaft_13127")
    geom.smooth(m_shaft_obj, 35)
    _reg_comp(m_shaft_obj, m_asm, 1, "mainshaft_spindle",
                             "Splined transmission mainshaft w/ integral 1st gear (13127)",
                             _steel(), pivot=tuple(CLUTCH))

    m_comp = 2
    for g_num in (2, 6, 3, 4, 5):
        g = next(row for row in ratios if row["gear"] == g_num)
        driven, drive = (int(t) for t in g["teeth"].split("/"))
        total = driven + drive
        x = order[g_num]
        g_mesh = gear(f"main_gear_{g_num}", drive, centre_dist * drive / total, 0.011,
                      CLUTCH, x, bore=0.012, dogs=4 if g_num in (3, 4, 6) else 0,
                      dog_side=1 if g_num != 6 else -1)
        geom.smooth(g_mesh, 35)
        exp_x = -0.14 + 0.045 * (m_comp - 2)
        _reg_comp(g_mesh, m_asm, m_comp, f"main_gear_{g_num}",
                                 f"Mainshaft {g_num}th drive gear {drive}T (13262)",
                                 _steel(), pivot=(x, CLUTCH.y, CLUTCH.z),
                                 explode_dir=(-1 if exp_x < 0 else 1, 0, 0),
                                 explode_dist=abs(exp_x) + 0.03)
        m_comp += 1

    # Splined thrust washers & external shaft circlips (92200D, 92033A)
    for idx_c, cx in enumerate((-0.044, 0.014), start=1):
        tw = hardware.place(hardware.washer(f"main_tw_{idx_c}", 0.023, 0.031, 0.0016),
                            (cx, CLUTCH.y, CLUTCH.z), (1, 0, 0))
        geom.smooth(tw, 30)
        _reg_comp(tw, m_asm, m_comp, f"splined_washer_{idx_c}",
                                 f"Mainshaft splined thrust washer #{idx_c} (92200D)",
                                 materials.get("zinc_steel"), pivot=(cx, CLUTCH.y, CLUTCH.z),
                                 explode_dir=(1 if cx > 0 else -1, 0, 0), explode_dist=0.06)
        m_comp += 1

        cc = hardware.place(hardware.circlip(f"main_clip_{idx_c}", 0.023, wire_d=0.0013, internal=False),
                            (cx + 0.002, CLUTCH.y, CLUTCH.z), (1, 0, 0))
        geom.smooth(cc, 30)
        _reg_comp(cc, m_asm, m_comp, f"shaft_circlip_{idx_c}",
                                 f"Mainshaft external retaining circlip 23 mm #{idx_c} (92033A)",
                                 materials.get("black_oxide"), pivot=(cx + 0.002, CLUTCH.y, CLUTCH.z),
                                 explode_dir=(1 if cx > 0 else -1, 0, 0), explode_dist=0.08)
        m_comp += 1

    # Right mainshaft ball bearing (92045: 25x62x17) & left needle bearing (92046: 20x32x14)
    m_brg_r = hardware.place(hardware.ball_bearing("main_brg_r", 0.023, 0.052, 0.015, balls=9),
                             (-0.074, CLUTCH.y, CLUTCH.z), (1, 0, 0))
    geom.smooth(m_brg_r, 35)
    _reg_comp(m_brg_r, m_asm, m_comp, "right_ball_bearing",
                             "Mainshaft right ball bearing (92045)",
                             _steel(), pivot=(-0.066, CLUTCH.y, CLUTCH.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.18)
    m_comp += 1

    m_brg_l = hardware.place(hardware.needle_bearing("main_brg_l", 0.020, 0.032, 0.014, rollers=14),
                             (0.056, CLUTCH.y, CLUTCH.z), (1, 0, 0))
    geom.smooth(m_brg_l, 35)
    _reg_comp(m_brg_l, m_asm, m_comp, "left_needle_bearing",
                             "Mainshaft left drawn-cup needle bearing (92046)",
                             _steel(), pivot=(0.063, CLUTCH.y, CLUTCH.z),
                             explode_dir=(1, 0, 0), explode_dist=0.16)

    # ---------------- SYS-D_33: Countershaft (output) assembly
    c_asm = parts.register_assembly(
        SYSTEM, 33, "countershaft",
        "Transmission countershaft (output) 6-speed gear assembly (13128)",
        pivot=tuple(OUTPUT), explode_dir=(0, 1, 0.8), explode_dist=0.30,
        rotation_axis="1,0,0", gears=6, ratios=ratios_str,
        centre_distance_mm=round(centre_dist * 1000, 1),
    )

    c_spindle = _disc_x("countershaft_spindle", 0.0125, -0.068, refs.CHAIN_X + 0.016, OUTPUT, 28)
    geom.smooth(c_spindle, 35)
    _reg_comp(c_spindle, c_asm, 1, "countershaft_spindle",
                             "Splined transmission output countershaft (13128)",
                             _steel(), pivot=tuple(OUTPUT))

    c_comp = 2
    for g_num in (2, 6, 3, 4, 5, 1):
        g = next(row for row in ratios if row["gear"] == g_num)
        driven, drive = (int(t) for t in g["teeth"].split("/"))
        total = driven + drive
        x = order[g_num]
        g_mesh = gear(f"counter_gear_{g_num}", driven, centre_dist * driven / total, 0.011,
                      OUTPUT, x, bore=0.013, dogs=5 if g_num in (5, 6, 3) else 0,
                      dog_side=1 if g_num != 5 else -1)
        geom.smooth(g_mesh, 35)
        exp_x = -0.15 + 0.042 * (c_comp - 2)
        _reg_comp(g_mesh, c_asm, c_comp, f"counter_gear_{g_num}",
                                 f"Countershaft {g_num}th driven gear {driven}T (13262)",
                                 _steel(), pivot=(x, OUTPUT.y, OUTPUT.z),
                                 explode_dir=(-1 if exp_x < 0 else 1, 0, 0),
                                 explode_dist=abs(exp_x) + 0.03)
        c_comp += 1

    # Splined washers & external shaft circlips (92200A, 480)
    for idx_c, cx in enumerate((-0.025, 0.034), start=1):
        tw = hardware.place(hardware.washer(f"cnt_tw_{idx_c}", 0.025, 0.033, 0.0016),
                            (cx, OUTPUT.y, OUTPUT.z), (1, 0, 0))
        geom.smooth(tw, 30)
        _reg_comp(tw, c_asm, c_comp, f"splined_washer_{idx_c}",
                                 f"Countershaft splined thrust washer #{idx_c} (92200A)",
                                 materials.get("zinc_steel"), pivot=(cx, OUTPUT.y, OUTPUT.z),
                                 explode_dir=(1 if cx > 0 else -1, 0, 0), explode_dist=0.06)
        c_comp += 1

        cc = hardware.place(hardware.circlip(f"cnt_clip_{idx_c}", 0.025, wire_d=0.0013, internal=False),
                            (cx + 0.002, OUTPUT.y, OUTPUT.z), (1, 0, 0))
        geom.smooth(cc, 30)
        _reg_comp(cc, c_asm, c_comp, f"shaft_circlip_{idx_c}",
                                 f"Countershaft external retaining circlip 25 mm #{idx_c} (480)",
                                 materials.get("black_oxide"), pivot=(cx + 0.002, OUTPUT.y, OUTPUT.z),
                                 explode_dir=(1 if cx > 0 else -1, 0, 0), explode_dist=0.08)
        c_comp += 1

    # Left output ball bearing (92045A), output collar (92152) & O-ring (92055), right needle bearing (92046)
    c_brg_l = hardware.place(hardware.ball_bearing("cnt_brg_l", 0.025, 0.056, 0.016, balls=9),
                             (0.060, OUTPUT.y, OUTPUT.z), (1, 0, 0))
    geom.smooth(c_brg_l, 35)
    _reg_comp(c_brg_l, c_asm, c_comp, "left_output_bearing",
                             "Countershaft left output ball bearing (92045A)",
                             _steel(), pivot=(0.068, OUTPUT.y, OUTPUT.z),
                             explode_dir=(1, 0, 0), explode_dist=0.14)
    c_comp += 1

    c_col = hardware.place(hardware.bush("cnt_out_collar", 0.025, 0.035, 0.016),
                           (0.078, OUTPUT.y, OUTPUT.z), (1, 0, 0))
    c_or = hardware.place(hardware.o_ring("cnt_out_oring", 0.024, 0.0022),
                          (0.077, OUTPUT.y, OUTPUT.z), (1, 0, 0))
    col_obj = geom.join([c_col, c_or], "output_collar_oring")
    geom.smooth(col_obj, 35)
    _reg_comp(col_obj, c_asm, c_comp, "output_collar_and_seal",
                             "Output shaft distance collar (92152) & inner O-ring (92055)",
                             _steel(), pivot=(0.086, OUTPUT.y, OUTPUT.z),
                             explode_dir=(1, 0, 0), explode_dist=0.18)
    c_comp += 1

    c_brg_r = hardware.place(hardware.needle_bearing("cnt_brg_r", 0.020, 0.032, 0.014, rollers=14),
                             (-0.072, OUTPUT.y, OUTPUT.z), (1, 0, 0))
    geom.smooth(c_brg_r, 35)
    _reg_comp(c_brg_r, c_asm, c_comp, "right_needle_bearing",
                             "Countershaft right needle roller bearing (92046)",
                             _steel(), pivot=(-0.065, OUTPUT.y, OUTPUT.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.17)


def _balancer():
    """Fiche E1323: counter-rotating eccentric balancer shaft (13234) + 40T damped driven gear."""
    asm = parts.register_assembly(
        SYSTEM, 34, "balancer",
        "Counter-rotating balancer shaft & damped gear assembly (E1323)",
        pivot=tuple(BALANCER), explode_dir=(0, -1, -0.5), explode_dist=0.25,
        rotation_axis="1,0,0", speed_ratio=-1.0,
    )

    pieces = [_disc_x("balancer_shaft_core", 0.0125, -0.095, 0.105, BALANCER, 28)]
    for x in (-0.082, 0.082):
        outline = [(0.0, 0.0)] + [(0.040 * math.cos(a), 0.040 * math.sin(a))
                                  for a in [math.pi * (0.15 + 0.7 * i / 16) for i in range(17)]]
        w = geom.slab(f"balancer_weight_{x:.3f}", outline, 0.0, 0.020)
        for v in w.data.vertices:
            ly, lz, lx = v.co
            v.co = (x + lx, BALANCER.y + ly, BALANCER.z + lz)
        w.data.update()
        geom.recalc_normals(w)
        geom.triangulate(w)
        pieces.append(w)
    shaft = geom.join(pieces, "balancer_shaft_13234")
    geom.smooth(shaft, 35)
    _reg_comp(shaft, asm, 1, "balancer_shaft",
                             "Forged eccentric counter-balancer shaft (13234)",
                             _steel(), pivot=tuple(BALANCER))

    b_gear = gear("balancer_driven_gear", 40, 0.050, 0.010, BALANCER, BALANCE_X, bore=0.013)
    wins = [geom.cylinder(f"bal_win_{i}", 0.005, 0.025, segments=14, axis="X",
                          center=(BALANCE_X, BALANCER.y + 0.028 * math.cos(2 * math.pi * i / 6),
                                  BALANCER.z + 0.028 * math.sin(2 * math.pi * i / 6)))
            for i in range(6)]
    geom.boolean_difference(b_gear, wins)
    geom.smooth(b_gear, 35)
    _reg_comp(b_gear, asm, 2, "balancer_driven_gear",
                             "40T rubber/spring-damped balancer driven gear (13234)",
                             materials.get("black_oxide"), pivot=(BALANCE_X, BALANCER.y, BALANCER.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.07)

    b_clip = hardware.place(hardware.circlip("bal_gear_clip", 0.025, wire_d=0.0013, internal=False),
                            (BALANCE_X - 0.007, BALANCER.y, BALANCER.z), (-1, 0, 0))
    geom.smooth(b_clip, 30)
    _reg_comp(b_clip, asm, 3, "balancer_gear_circlip",
                             "Balancer gear retaining circlip 25 mm (92033)",
                             materials.get("black_oxide"), pivot=(BALANCE_X - 0.007, BALANCER.y, BALANCER.z),
                             explode_dir=(-1, 0, 0), explode_dist=0.11)


# ---------------------------------------------------------------- E1362 & E1330: shift drum, forks & oil pump


def _shift_drum_and_forks():
    """Fiche E1362: grooved 6-speed shift cam drum (13141), 6-lobe gear-index star wheel (13145),
    spring-loaded detent roller arm (13236), and 3 die-cast selector forks (13140) on ground chrome
    guide rods (49047). Rig metadata drives live drum rotation & fork travel across N, 1..6."""
    drum_c = Vector((0.0, 0.5 * (CLUTCH.y + OUTPUT.y) + 0.024, min(CLUTCH.z, OUTPUT.z) - 0.056))

    d_asm = parts.register_assembly(
        SYSTEM, 36, "shift_drum",
        "6-speed grooved shift cam drum, index star & detent assembly (E1362)",
        pivot=tuple(drum_c), explode_dir=(0, 0.4, -1), explode_dist=0.22,
        rotation_axis="1,0,0", positions="N,1,2,3,4,5,6",
    )

    # 1. Hollow machined steel shift drum with 3 recessed helical cam tracks
    drum_prof = [
        (0.009, -0.056), (0.019, -0.056),
        (0.019, -0.038), (0.0155, -0.036), (0.0155, -0.029), (0.019, -0.027),
        (0.019, -0.006), (0.0155, -0.004), (0.0155, 0.003), (0.019, 0.005),
        (0.019, 0.026), (0.0155, 0.028), (0.0155, 0.035), (0.019, 0.037),
        (0.019, 0.054), (0.009, 0.054),
    ]
    drum = geom.revolve("shift_drum_13141", drum_prof, segments=32, axis="X", closed_profile=True)
    geom.transform(drum, location=tuple(drum_c))
    geom.smooth(drum, 35)
    _reg_comp(drum, d_asm, 1, "grooved_shift_drum",
              "Machined 3-track 6-speed shift cam drum (13141)",
              _steel(), pivot=tuple(drum_c))

    # 2..5. Right-side 6-point gear-index star wheel (13145), locating dowel pin, M6 Allen bolt & drum bearing
    star_pts = []
    for k in range(7):
        a0 = 2 * math.pi * k / 7
        a_mid = a0 + math.pi / 7
        r_valley = 0.0145 if k == 0 else 0.0132     # shallower neutral detent + 6 gear valleys
        star_pts.append((r_valley * math.cos(a0), r_valley * math.sin(a0)))
        star_pts.append((0.0215 * math.cos(a_mid), 0.0215 * math.sin(a_mid)))
    star = geom.slab("shift_index_star", star_pts, 0.0, 0.005)
    for v in star.data.vertices:
        ly, lz, lx = v.co
        v.co = (-0.062 + lx, drum_c.y + ly, drum_c.z + lz)
    star.data.update()
    geom.recalc_normals(star)
    geom.triangulate(star)
    geom.smooth(star, 30)
    _reg_comp(star, d_asm, 2, "gear_index_star",
              "7-detent shift drum positioning star wheel (13145)",
              materials.get("black_oxide"), pivot=(-0.062, drum_c.y, drum_c.z),
              explode_dir=(-1, 0, 0), explode_dist=0.07)

    d_pin = hardware.place(hardware.dowel_pin("drum_star_pin", 0.004, 0.012, hollow=False),
                           (-0.060, drum_c.y + 0.009, drum_c.z), (-1, 0, 0))
    geom.smooth(d_pin, 30)
    _reg_comp(d_pin, d_asm, 3, "index_dowel_pin",
              "Shift star alignment dowel pin 4x12 (92043)",
              materials.get("bearing_steel"), pivot=(-0.060, drum_c.y + 0.009, drum_c.z),
              explode_dir=(-1, 0, 0), explode_dist=0.05)

    s_bolt = hardware.place(hardware.socket_bolt("drum_star_bolt", 0.006, 0.018),
                            (-0.065, drum_c.y, drum_c.z), (-1, 0, 0))
    geom.smooth(s_bolt, 35)
    _reg_comp(s_bolt, d_asm, 4, "star_retaining_bolt",
              "Shift drum star Allen bolt M6x18 (92154)",
              materials.get("zinc_steel"), pivot=(-0.065, drum_c.y, drum_c.z),
              explode_dir=(-1, 0, 0), explode_dist=0.11, torque_nm=12)

    d_brg = hardware.place(hardware.ball_bearing("drum_brg_r", 0.025, 0.047, 0.012, balls=9),
                           (-0.056, drum_c.y, drum_c.z), (1, 0, 0))
    geom.smooth(d_brg, 35)
    _reg_comp(d_brg, d_asm, 5, "drum_ball_bearing",
              "Shift drum right ball bearing 6005 (92045)",
              materials.get("bearing_steel"), pivot=(-0.050, drum_c.y, drum_c.z),
              explode_dir=(-1, 0, 0), explode_dist=0.04)

    # ---------------- SYS-D_37: 3 selector forks + 2 chrome guide rods + detent roller arm
    f_asm = parts.register_assembly(
        SYSTEM, 37, "shift_forks",
        "Transmission selector forks, chrome guide rods & detent arm (E1362)",
        pivot=tuple(drum_c + Vector((0, 0, 0.032))), explode_dir=(0, 0.5, -0.8), explode_dist=0.20,
        slide_axis="1,0,0",
    )

    rod_m = drum_c + Vector((0, -0.020, 0.034))
    rod_c = drum_c + Vector((0, 0.022, 0.032))
    for r_idx, (r_name, rc) in enumerate((("main_fork_rod", rod_m), ("counter_fork_rod", rod_c)), start=1):
        rod = _disc_x(r_name, 0.006, -0.064, 0.062, rc, 20)
        geom.smooth(rod, 35)
        _reg_comp(rod, f_asm, r_idx, r_name,
                  f"Ground hard-chrome shift fork guide shaft #{r_idx} (49047)",
                  materials.get("chrome"), pivot=tuple(rc),
                  explode_dir=(1, 0, 0), explode_dist=0.12)

    fork_specs = [
        (3, "mainshaft_fork_3_4", "Mainshaft 3rd/4th gear selector fork (13140)", -0.004, rod_m, CLUTCH),
        (4, "counter_fork_5", "Countershaft 5th gear selector fork (13140A)", 0.028, rod_c, OUTPUT),
        (5, "counter_fork_6", "Countershaft 6th gear selector fork (13140B)", -0.034, rod_c, OUTPUT),
    ]
    for c_i, f_slug, f_title, fx, r_pt, target_shaft in fork_specs:
        hub = _disc_x(f"{f_slug}_hub", 0.011, fx - 0.008, fx + 0.008, r_pt, 20)
        pin_cam = geom.cylinder_between(f"{f_slug}_pin",
                                        Vector((fx, r_pt.y, r_pt.z)),
                                        Vector((fx, drum_c.y, drum_c.z + 0.016)),
                                        0.0042, segments=12)
        to_sh = (target_shaft - r_pt)
        to_sh.x = 0.0
        a_sh = math.atan2(to_sh.z, to_sh.y)
        cres_pts = []
        for j in range(13):
            a = a_sh + math.pi + math.radians(-58 + 116 * j / 12)
            cres_pts.append((0.026 * math.cos(a), 0.026 * math.sin(a)))
        for j in range(12, -1, -1):
            a = a_sh + math.pi + math.radians(-58 + 116 * j / 12)
            cres_pts.append((0.019 * math.cos(a), 0.019 * math.sin(a)))
        cres = geom.slab(f"{f_slug}_cres", cres_pts, 0.0, 0.0048)
        for v in cres.data.vertices:
            ly, lz, lx = v.co
            v.co = (fx + lx, target_shaft.y + ly, target_shaft.z + lz)
        cres.data.update()
        geom.recalc_normals(cres)
        fork_obj = geom.join([hub, pin_cam, cres], f_slug)
        geom.smooth(fork_obj, 35)
        _reg_comp(fork_obj, f_asm, c_i, f_slug, f_title,
                  _steel(), pivot=(fx, r_pt.y, r_pt.z),
                  explode_dir=(0, 0, -1), explode_dist=0.05 + 0.02 * (c_i - 3))

    # Spring-loaded star detent roller arm (13236) + shoulder bolt & torsion spring
    det_piv = Vector((-0.062, drum_c.y - 0.036, drum_c.z - 0.014))
    det_roller = Vector((-0.062, drum_c.y - 0.004, drum_c.z - 0.018))
    det_arm = geom.join([
        geom.cylinder_between("det_arm_bar", det_piv, det_roller, 0.0035, segments=10),
        _disc_x("det_roller_wheel", 0.0065, -0.065, -0.059, det_roller, 18),
        hardware.place(hardware.hex_bolt("det_piv_bolt", 0.006, 0.018, flange=True),
                       det_piv + Vector((-0.004, 0, 0)), (-1, 0, 0)),
        hardware.place(hardware.coil_spring("det_torsion_spr", 0.012, 0.0016, 0.008, 4),
                       det_piv, (-1, 0, 0)),
    ], "shift_detent_arm_13236")
    geom.smooth(det_arm, 35)
    _reg_comp(det_arm, f_asm, 6, "detent_roller_arm",
              "Shift star spring-loaded detent roller arm & pivot bolt (13236)",
              materials.get("zinc_steel"), pivot=tuple(det_piv),
              explode_dir=(-1, 0, -0.3), explode_dist=0.10)


def _oil_pump():
    """Fiche E1330: internal trochoid lubrication pump (16082), 4/5-lobe inner & outer sintered rotors,
    39T driven pump gear meshing behind the clutch basket, relief valve (16130), and 3x M6 flange bolts."""
    pump_c = Vector((-0.072, CLUTCH.y - 0.018, CLUTCH.z - 0.098))
    asm = parts.register_assembly(
        SYSTEM, 38, "oil_pump",
        "Trochoid engine oil pump, 39T drive gear & relief valve (E1330)",
        pivot=tuple(pump_c), explode_dir=(-1, 0, -0.5), explode_dist=0.22,
    )

    # 1. Die-cast trochoid oil pump body & cover (16082)
    housing = geom.join([
        _disc_x("oil_pump_body", 0.028, -0.072, -0.050, pump_c, 32),
        geom.cylinder_between("oil_pump_pickup_neck", pump_c + Vector((-0.060, 0, 0)),
                              pump_c + Vector((-0.050, 0.010, -0.036)), 0.010, segments=16),
    ], "oil_pump_16082")
    geom.smooth(housing, 35)
    _reg_comp(housing, asm, 1, "pump_housing",
              "Die-cast trochoid oil pump housing & cover (16082)",
              materials.get("cast_aluminium"), pivot=tuple(pump_c))

    # 2. Inner 4-lobe & outer 5-lobe sintered gerotor / trochoid rotor pair
    outer_r = _tube_x("trochoid_outer", 0.014, 0.022, -0.068, -0.056, pump_c, 28)
    inner_pts = []
    for i in range(32):
        a = 2 * math.pi * i / 32
        rr = 0.0115 + 0.0022 * math.cos(4 * a)
        inner_pts.append((rr * math.cos(a), rr * math.sin(a)))
    inner_r = geom.slab("trochoid_inner", inner_pts, 0.0, 0.0115)
    for v in inner_r.data.vertices:
        ly, lz, lx = v.co
        v.co = (-0.062 + lx, pump_c.y + ly, pump_c.z + lz)
    inner_r.data.update()
    geom.recalc_normals(inner_r)
    geom.triangulate(inner_r)
    rotors = geom.join([outer_r, inner_r, _disc_x("pump_shaft", 0.0055, -0.094, -0.046, pump_c, 18)],
                       "trochoid_rotors")
    geom.smooth(rotors, 35)
    _reg_comp(rotors, asm, 2, "trochoid_rotor_set",
              "Sintered 4/5-lobe inner & outer trochoid pump rotors & shaft (16154)",
              _steel(), pivot=(-0.062, pump_c.y, pump_c.z),
              explode_dir=(-1, 0, 0), explode_dist=0.06)

    # 3 & 4. 39T driven oil-pump gear (16085) + retaining circlip (480)
    p_gear = gear("oil_pump_gear_39t", 39, 0.044, 0.007, pump_c, -0.088, bore=0.006)
    wins = [geom.cylinder(f"op_gwin_{i}", 0.006, 0.020, segments=14, axis="X",
                          center=(-0.088, pump_c.y + 0.025 * math.cos(2 * math.pi * i / 5),
                                  pump_c.z + 0.025 * math.sin(2 * math.pi * i / 5)))
            for i in range(5)]
    geom.boolean_difference(p_gear, wins)
    geom.smooth(p_gear, 35)
    _reg_comp(p_gear, asm, 3, "pump_driven_gear_39t",
              "39T oil-pump driven spur gear (16085)",
              materials.get("plastic_black_gloss"), pivot=(-0.088, pump_c.y, pump_c.z),
              explode_dir=(-1, 0, 0), explode_dist=0.11)

    p_clip = hardware.place(hardware.circlip("op_gear_clip", 0.011, wire_d=0.001, internal=False),
                            (-0.093, pump_c.y, pump_c.z), (-1, 0, 0))
    geom.smooth(p_clip, 30)
    _reg_comp(p_clip, asm, 4, "gear_circlip",
              "Oil pump drive gear retaining circlip 11 mm (480)",
              materials.get("black_oxide"), pivot=(-0.093, pump_c.y, pump_c.z),
              explode_dir=(-1, 0, 0), explode_dist=0.15)

    # 5. Spring-loaded oil pressure relief valve (16130: 75 psi / 520 kPa)
    rv_p = pump_c + Vector((0.008, -0.026, -0.016))
    relief = hardware.place(geom.join([
        hardware.hex_bolt("op_relief_body", 0.014, 0.022, flange=True),
        hardware.washer("op_relief_crush", 0.0142, 0.020, 0.0016),
    ], "oil_relief_16130"), rv_p, (0, 0, -1))
    geom.smooth(relief, 35)
    _reg_comp(relief, asm, 5, "pressure_relief_valve",
              "520 kPa spring-loaded oil pressure relief valve (16130)",
              materials.get("zinc_steel"), pivot=tuple(rv_p),
              explode_dir=(0, 0, -1), explode_dist=0.09, torque_nm=15)

    # 6..8. 3x M6x22 pump mounting flange bolts (92154)
    for b_i, ang_d in enumerate((30.0, 150.0, 270.0), start=1):
        ar = math.radians(ang_d)
        bp = (-0.073, pump_c.y + 0.024 * math.cos(ar), pump_c.z + 0.024 * math.sin(ar))
        ob = hardware.place(hardware.hex_bolt(f"op_bolt_{b_i}", 0.006, 0.022, flange=True), bp, (-1, 0, 0))
        geom.smooth(ob, 35)
        _reg_comp(ob, asm, 5 + b_i, f"pump_mount_bolt_{b_i}",
                  f"Oil pump mounting flange bolt M6x22 #{b_i} (92154)",
                  materials.get("zinc_steel"), pivot=bp,
                  explode_dir=(-1, 0, 0), explode_dist=0.09, torque_nm=10)
