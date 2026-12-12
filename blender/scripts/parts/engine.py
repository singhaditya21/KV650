"""SYS-D engine exterior and exhaust.

From the official spec sheet (references/dimensions.json): 649 cc liquid-cooled
parallel twin, 83 x 60 mm bore and stroke, DOHC 8 valves, semi-dry sump.
From Kawasaki's engine parts diagrams (E1411 crankcase, E1111 head, E1112 head
cover, E1120 cylinder, E1431 covers, E1434 oil pan, E1140 muffler; local
reference only): the star-pattern clutch cover on the right, a plain cover on
the left, two headers merging under the engine into one pipe that runs back to
an angular muffler box with an oval end cap.
From the studio side photo (see kv650/refs.py): crank and clutch positions, the
oil filler and level window, the header path down the front of the engine
(lowest point Z 0.185 m, matching the 170 mm ground clearance) and the muffler
outlet at Y 0.504, Z 0.347.

The cylinder is inclined 25 degrees forward; the cylinder, head and cover heights
come from the stroke plus typical rod and piston proportions (estimates).
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, hardware as hw_lib, materials, parts, refs

SYSTEM = "SYS-D"
CRANK = Vector((0.0, *refs.CRANK))
TILT = math.radians(refs.CYLINDER_TILT_DEG)
CYL_AXIS = Vector((0.0, -math.sin(TILT), math.cos(TILT)))     # up the cylinder
CYL_FWD = Vector((0.0, -math.cos(TILT), -math.sin(TILT)))     # forwards, square to the axis
PITCH = 0.093                     # cylinder centre spacing (estimate for an 83 mm bore)
BLOCK_BASE, DECK, HEAD_TOP, COVER_TOP = 0.090, 0.165, 0.270, 0.310   # along the axis from the crank
CASE_RIGHT, CASE_LEFT = -0.115, 0.115
# Head depth front to back: deep enough to house the cam sprockets (see parts/internals.py).
HEAD_DEPTH = 0.156


def build():
    _crankcase()
    _cylinder_block()
    _cylinder_head()
    _head_cover()
    _clutch_cover()
    _left_cover()
    _sprocket_cover()
    _headers()
    _muffler()


def _black():
    return materials.get("engine_black")


def _on_cylinder(obj, d, local_tilt=True):
    """Place an object built around the origin (Z up) onto the cylinder axis, d from the crank."""
    m = Matrix.Translation(CRANK + CYL_AXIS * d) @ Matrix.Rotation(TILT, 4, "X")
    obj.data.transform(m)
    obj.data.update()
    return obj


def _yz(d, f):
    """Point on the cylinder plane: d along the axis from the crank, f forwards."""
    return CRANK + CYL_AXIS * d + CYL_FWD * f


# ---------------------------------------------------------------- crankcase & oil pan (Fiches E1411, E1434)

def _crankcase():
    """Horizontally split upper & lower crankcase, internal bearing retainer, breather,
    spin-on oil filter and finned oil pan assembly (Kawasaki fiches E1411 & E1434)."""
    p_front_base = _yz(BLOCK_BASE, 0.062)
    p_rear_base = _yz(BLOCK_BASE, -0.062)
    split_z = refs.CRANK[1]
    rear_left = 0.072

    upper_outline = [
        (0.152, split_z), (0.158, 0.455), (0.142, 0.525), (0.105, 0.548),
        (0.000, 0.538), (p_rear_base.y, p_rear_base.z), (p_front_base.y, p_front_base.z),
        (-0.224, 0.432), (-0.236, split_z),
    ]
    lower_outline = [
        (0.152, split_z), (-0.236, split_z), (-0.230, 0.330), (-0.205, 0.270),
        (-0.165, 0.250), (0.075, 0.250), (0.135, 0.315),
    ]

    up_main = geom.prism("crankcase_upper_main", upper_outline, (CASE_RIGHT + rear_left) / 2, rear_left - CASE_RIGHT)
    up_lf = geom.prism("crankcase_upper_lf", geom.convex_hull(
        [(y, z) for y, z in upper_outline if y < 0.03] + [(0.03, split_z), (0.03, 0.52)]),
        (rear_left + CASE_LEFT) / 2, CASE_LEFT - rear_left)
    for p in (up_main, up_lf):
        geom.bevel(p, 0.008, segments=2, angle_deg=40)
        geom.apply_modifiers(p)
    upper_case = geom.join([up_main, up_lf], "upper_crankcase_14001")
    # Hollow internal crank-throw bay, 6-speed transmission bay (12 mm casting walls) & twin 83 mm cylinder deck bores.
    geom.boolean_difference(upper_case, [
        geom.box("cc_up_crank_bay", (0.202, 0.228, 0.156), center=(0.0, -0.098, split_z + 0.056)),
    ])
    geom.boolean_difference(upper_case, [
        geom.box("cc_up_gear_bay", (0.160, 0.142, 0.160), center=(-0.021, 0.068, split_z + 0.060)),
    ])
    deck_bores = []
    for s in (-1, 1):
        b_cyl = geom.cylinder(f"cc_bore_{s}", refs.BORE / 2, 0.14, segments=32, axis="Z",
                              center=(s * PITCH / 2, 0.0, 0.0))
        _on_cylinder(b_cyl, BLOCK_BASE - 0.02)
        deck_bores.append(b_cyl)
    geom.boolean_difference(upper_case, deck_bores)

    lo_main = geom.prism("crankcase_lower_main", lower_outline, (CASE_RIGHT + rear_left) / 2, rear_left - CASE_RIGHT)
    lo_lf = geom.prism("crankcase_lower_lf", geom.convex_hull(
        [(y, z) for y, z in lower_outline if y < 0.03] + [(0.03, 0.255), (0.03, split_z)]),
        (rear_left + CASE_LEFT) / 2, CASE_LEFT - rear_left)
    for p in (lo_main, lo_lf):
        geom.bevel(p, 0.008, segments=2, angle_deg=40)
        geom.apply_modifiers(p)
    lower_case = geom.join([lo_main, lo_lf], "lower_crankcase_14001")
    geom.boolean_difference(lower_case, [
        geom.box("cc_lo_crank_bay", (0.202, 0.222, 0.144), center=(0.0, -0.096, split_z - 0.052)),
    ])
    geom.boolean_difference(lower_case, [
        geom.box("cc_lo_gear_bay", (0.160, 0.132, 0.138), center=(-0.021, 0.058, split_z - 0.049)),
    ])
    geom.boolean_difference(lower_case, [
        geom.box("cc_lo_sump_throat", (0.128, 0.180, 0.060), center=(0.0, -0.060, 0.255)),
    ])

    asm = parts.register_assembly(
        SYSTEM, 1, "crankcase", "Crankcase halves, oil pan, strainer & oil filter assembly (fiches E1411 / E1434)",
        pivot=(0.0, *refs.CRANK), explode_dir=(0, 0, -1), explode_dist=0.25,
        spec=f"{refs.DATA['engine']['type']}, {refs.DATA['engine']['displacement_cc']} cc, "
             f"{refs.DATA['engine']['lubrication'].lower()}")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    add("upper_crankcase", "Upper crankcase casting (14001-upper)", upper_case, "engine_black", (0, 0, 1), 0.08)
    add("lower_crankcase", "Lower crankcase casting (14001-lower)", lower_case, "engine_black", (0, 0, -1), 0.08)

    # 4 horizontal split-plane tubular alignment dowels (92043) & 8 crankcase clamping bolts (92153 / 92151).
    dowel_pts = [(-0.088, -0.195), (0.088, -0.195), (-0.088, 0.085), (0.058, 0.085)]
    for j, (dx, dy) in enumerate(dowel_pts):
        dw = hw_lib.dowel_pin(f"cc_split_dowel_{j}", 0.010, 0.016, hollow=True)
        hw_lib.place(dw, (dx, dy, split_z - 0.008), (0, 0, 1))
        add(f"split_dowel_{j + 1}", f"Crankcase split alignment dowel {j + 1} (92043, 10 x 16 mm)",
            dw, "bearing_steel", (0, 0, -1), 0.03)

    case_bolts = [
        (-0.068, -0.155, 0.008, 0.078), (0.068, -0.155, 0.008, 0.078),
        (-0.068, -0.035, 0.008, 0.078), (0.068, -0.035, 0.008, 0.078),
        (-0.082, 0.045, 0.008, 0.068), (0.052, 0.045, 0.008, 0.068),
        (-0.095, -0.215, 0.006, 0.045), (0.095, -0.215, 0.006, 0.045),
    ]
    for j, (bx, by, bd, blen) in enumerate(case_bolts):
        cb = hw_lib.hex_bolt(f"cc_main_bolt_{j}", bd, blen, flange=True)
        hw_lib.place(cb, (bx, by, 0.255), (0, 0, -1))
        mm_d, mm_l = round(bd * 1000), round(blen * 1000)
        add(f"case_bolt_{j + 1:02d}", f"Lower crankcase clamping bolt {j + 1} (92153, M{mm_d} x {mm_l})",
            cb, "zinc_steel", (0, 0, -1), 0.16 + 0.01 * (j % 4))

    # Right-side transmission bearing retainer plate (14055) + 4 x M6 flange bolts (92153A) (fiche E1411).
    ret_pts = geom.convex_hull(geom.circle_points(0.072, 0.440, 0.036, 20)
                               + geom.circle_points(0.010, 0.475, 0.032, 20))
    ret_plate = geom.prism("bearing_retainer_14055", ret_pts, CASE_RIGHT - 0.003, 0.005)
    geom.boolean_difference(ret_plate, [
        geom.cylinder("br_c1", 0.022, 0.020, segments=24, axis="X", center=(CASE_RIGHT - 0.003, 0.072, 0.440)),
        geom.cylinder("br_c2", 0.018, 0.020, segments=24, axis="X", center=(CASE_RIGHT - 0.003, 0.010, 0.475)),
    ])
    add("bearing_retainer_plate", "Transmission bearing retainer plate (14055)",
        ret_plate, "zinc_steel", (-1, 0, 0), 0.13)
    for j, (ry, rz) in enumerate(((0.098, 0.468), (0.095, 0.408), (-0.016, 0.502), (0.036, 0.415))):
        rb = hw_lib.hex_bolt(f"br_bolt_{j}", 0.006, 0.018, flange=True, af=0.008)
        hw_lib.place(rb, (CASE_RIGHT - 0.006, ry, rz), (-1, 0, 0))
        add(f"retainer_bolt_{j + 1}", f"Bearing retainer bolt {j + 1} (92153A, M6 x 1.0 x 18)",
            rb, "zinc_steel", (-1, 0, 0), 0.18 + 0.01 * j)

    # Countershaft output radial lip oil seal (92049) on left side behind front sprocket.
    out_seal = hw_lib.oil_seal("countershaft_seal_92049", 0.032, 0.052, 0.008)
    hw_lib.place(out_seal, (rear_left + 0.001, *refs.OUTPUT_SHAFT), (1, 0, 0))
    add("output_shaft_oil_seal", "Countershaft output oil seal (92049, 32 x 52 x 8 mm)",
        out_seal, "rubber", (1, 0, 0), 0.14)

    # Top crankcase labyrinth breather cover (16165) + 4 x M6 flange bolts (92154A) + hose (32155).
    br_box = geom.box("breather_cover_16165", (0.068, 0.072, 0.022), center=(0.0, 0.055, 0.548))
    geom.bevel(br_box, 0.003, segments=2)
    geom.apply_modifiers(br_box)
    add("breather_cover", "Crankcase breather labyrinth cover (16165)", br_box, "engine_black", (0, 0, 1), 0.14)
    for j, (bx, by) in enumerate(((-0.028, 0.025), (0.028, 0.025), (-0.028, 0.085), (0.028, 0.085))):
        bb = hw_lib.hex_bolt(f"breather_bolt_{j}", 0.006, 0.018, flange=True, af=0.008)
        hw_lib.place(bb, (bx, by, 0.560), (0, 0, 1))
        add(f"breather_bolt_{j + 1}", f"Breather cover bolt {j + 1} (92154A, M6 x 1.0 x 18)",
            bb, "zinc_steel", (0, 0, 1), 0.20)

    # Front-mounted spin-on oil filter cartridge (16097, 17.5 N.m) + M20 x 1.5 threaded union adapter.
    filt_pos = Vector((0.048, -0.232, 0.305))
    filt_dir = Vector((0.0, -0.94, -0.34)).normalized()
    u_stud = hw_lib.stud("oil_filter_union", 0.020, 0.028)
    hw_lib.place(u_stud, filt_pos, tuple(filt_dir))
    add("oil_filter_union", "Oil filter threaded union adapter (M20 x 1.5)", u_stud, "zinc_steel", filt_dir, 0.14)

    can = hw_lib._revolve("oil_filter_can", [
        (0.010, 0.0), (0.033, 0.0), (0.034, 0.003), (0.034, 0.068),
        (0.031, 0.073), (0.0, 0.073),
    ], segments=36)
    hw_lib.place(can, filt_pos + filt_dir * 0.004, tuple(filt_dir))
    add("oil_filter", "Spin-on engine oil filter cartridge (16097, 17.5 N·m)",
        can, "satin_black_frame", filt_dir, 0.24)

    p_sw = hw_lib.hex_bolt("oil_pressure_sw_27010", 0.010, 0.016, flange=False, af=0.014)
    hw_lib.place(p_sw, (CASE_RIGHT - 0.002, -0.150, 0.285), (-1, 0, 0))
    add("oil_pressure_switch", "Oil pressure warning switch (27010)", p_sw, "brass", (-1, 0, 0), 0.16)

    # ---------------- Fiche E1434: Finned oil pan (49034), gasket (11061), strainer (14043), drain plug (92066)
    pan_z = 0.248
    pan_bolts = [
        (-0.088, -0.165), (-0.088, -0.095), (-0.088, -0.025), (-0.088, 0.045),
        (0.088, -0.165), (0.088, -0.095), (0.088, -0.025), (0.088, 0.045),
        (0.0, -0.185), (0.0, 0.062),
    ]
    pan_pts = geom.convex_hull([pt for px, py in pan_bolts for pt in geom.circle_points(px, py, 0.010, 10)])
    pan_flange = geom.slab("oil_pan_flange", pan_pts, pan_z - 0.006, 0.012)
    sump_well = geom.box("oil_pan_well", (0.145, 0.205, 0.034), center=(0.0, -0.060, 0.226))
    geom.bevel(sump_well, 0.008, segments=2)
    geom.apply_modifiers(sump_well)
    ribs = [geom.box(f"oil_pan_rib_{k}", (0.005, 0.185, 0.009), center=(-0.054 + 0.036 * k, -0.060, 0.207))
            for k in range(4)]
    drain_boss = geom.cylinder("oil_drain_boss", 0.014, 0.020, segments=24, axis="X",
                               center=(0.068, -0.130, 0.220))
    pan = geom.join([pan_flange, sump_well, drain_boss] + ribs, "oil_pan_49034")
    geom.boolean_difference(pan, [
        geom.box("oil_pan_sump_cavity", (0.126, 0.184, 0.038), center=(0.0, -0.060, 0.236)),
    ])
    pan_holes = [geom.cylinder(f"op_bh_{i}", 0.0034, 0.026, segments=14, axis="Z", center=(px, py, pan_z - 0.006))
                 for i, (px, py) in enumerate(pan_bolts)]
    pan_holes.append(geom.cylinder("op_drain_bore", 0.006, 0.028, segments=18, axis="X", center=(0.072, -0.130, 0.220)))
    geom.boolean_difference(pan, pan_holes)
    add("oil_pan", "Finned semi-dry sump oil pan casting (49034)", pan, "engine_black", (0, 0, -1), 0.23)

    # Matched perimeter oil-pan gasket (11061) with punched M6 bolt holes & sump opening.
    op_gasket = geom.slab("oil_pan_gasket_11061", pan_pts, pan_z + 0.0005, 0.0009)
    opg_cuts = [geom.cylinder(f"opg_h_{i}", 0.0034, 0.008, segments=14, axis="Z", center=(px, py, pan_z))
                for i, (px, py) in enumerate(pan_bolts)]
    geom.boolean_difference(op_gasket, opg_cuts)
    geom.boolean_difference(op_gasket, [geom.box("opg_cav", (0.136, 0.190, 0.012), center=(0.0, -0.060, pan_z))])
    add("oil_pan_gasket", "Oil pan perimeter gasket (11061)", op_gasket, "gasket_paper", (0, 0, -1), 0.14)

    # Conical oil pickup strainer (14043), baffle plate (13280) & 2 x M6 flange bolts (92151).
    strainer = hw_lib._revolve("oil_strainer_14043", [
        (0.0, 0.0), (0.010, 0.0), (0.032, 0.022), (0.036, 0.024),
        (0.036, 0.026), (0.028, 0.026), (0.008, 0.004), (0.0, 0.004),
    ], segments=28)
    hw_lib.place(strainer, (0.0, -0.045, 0.220), (0, 0, 1))
    add("oil_strainer", "Conical mesh oil pickup strainer (14043)", strainer, "stainless_steel", (0, 0, -1), 0.18)

    baffle = geom.box("oil_baffle_13280", (0.090, 0.084, 0.0025), center=(0.0, -0.045, 0.246))
    geom.bevel(baffle, 0.002, segments=2)
    geom.apply_modifiers(baffle)
    add("oil_baffle_plate", "Oil pickup baffle plate (13280)", baffle, "zinc_steel", (0, 0, -1), 0.16)
    for j, sx in enumerate((-0.038, 0.038)):
        sb = hw_lib.hex_bolt(f"strainer_bolt_{j}", 0.006, 0.014, flange=True, af=0.008)
        hw_lib.place(sb, (sx, -0.045, 0.244), (0, 0, -1))
        add(f"baffle_bolt_{j + 1}", f"Oil baffle flange bolt {j + 1} (92151, M6 x 1.0 x 14)",
            sb, "zinc_steel", (0, 0, -1), 0.19)

    # M12 x 1.5 magnetic oil drain bolt (92066, 30 N.m) + crush washer (11061A) on left side of sump.
    d_wash = hw_lib.washer("oil_drain_washer_11061A", 0.0124, 0.020, 0.0016)
    hw_lib.place(d_wash, (0.078, -0.130, 0.220), (1, 0, 0))
    add("oil_drain_washer", "Oil drain crush gasket washer (11061A, 12 x 20 x 1.6 mm)",
        d_wash, "copper_washer", (1, 0, -0.2), 0.26)
    d_bolt = hw_lib.hex_bolt("oil_drain_bolt_92066", 0.012, 0.020, flange=True, af=0.017)
    hw_lib.place(d_bolt, (0.080, -0.130, 0.220), (1, 0, 0))
    add("oil_drain_bolt", "Engine oil drain plug bolt (92066, M12 x 1.5, 17 mm hex, 30 N·m)",
        d_bolt, "zinc_steel", (1, 0, -0.2), 0.31)

    for k, (px, py) in enumerate(pan_bolts):
        pb = hw_lib.hex_bolt(f"oil_pan_bolt_{k}", 0.006, 0.028, flange=True, af=0.008)
        hw_lib.place(pb, (px, py, pan_z - 0.012), (0, 0, -1))
        add(f"oil_pan_bolt_{k + 1:02d}", f"Oil pan perimeter flange bolt {k + 1} (92154, M6 x 1.0 x 28)",
            pb, "zinc_steel", (0, 0, -1), 0.33 + 0.012 * (k % 3))


# ---------------------------------------------------------------- cylinder, head & valve cover (E1120, E1111, E1112)

def _rounded_rect(w, h, r, n=6):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _cylinder_block():
    """Twin-bore 83.0 mm open-deck cylinder block, base gasket, alignment dowels & tunnel bolts (fiche E1120)."""
    height = DECK - BLOCK_BASE
    w, h = 2 * PITCH + 0.044, 0.120
    asm = parts.register_assembly(
        SYSTEM, 2, "cylinder_block", "Twin-bore 83 mm cylinder block & base gasket assembly (fiche E1120)",
        pivot=tuple(_yz(BLOCK_BASE + height / 2, 0)), explode_dir=tuple(CYL_AXIS), explode_dist=0.18,
        bore_mm=refs.BORE * 1000, stroke_mm=refs.STROKE * 1000,
        compression_ratio=refs.DATA["engine"]["compression_ratio"])
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    block = geom.slab("cylinder_block_main", _rounded_rect(w, h, 0.018), height / 2, height)
    pieces = [block]
    for k in range(4):
        z = 0.014 + k * (height - 0.02) / 3
        pieces.append(geom.slab(f"cylinder_fin_{k}", _rounded_rect(w + 0.012, h + 0.012, 0.022), z, 0.004))
    block = geom.join(pieces, "cylinder_block_11005")
    bores = [geom.cylinder(f"cyl_liner_bore_{s}", refs.BORE / 2, height * 2.2, segments=40, axis="Z",
                           center=(s * PITCH / 2, 0.0, height / 2)) for s in (-1, 1)]
    # Right-side cam-chain tunnel through the block (-X is right side) + 6 x M10 tapped head-bolt bores & 2 x M6 tunnel bores.
    bores.append(geom.box("cyl_cam_tunnel", (0.022, 0.056, height * 2.4), center=(-w / 2 + 0.014, 0.0, height / 2)))
    for j, (bx, by) in enumerate([(-0.092, -0.048), (0.0, -0.048), (0.092, -0.048),
                                  (-0.092, 0.048), (0.0, 0.048), (0.092, 0.048)]):
        tb = hw_lib.tapped_bore_cutter(f"cyl_hb_tap_{j}", 0.010, 0.042, through=False)
        hw_lib.place(tb, (bx, by, height), (0, 0, 1))
        bores.append(tb)
    for j, dy in enumerate((-0.034, 0.034)):
        tb6 = hw_lib.tapped_bore_cutter(f"cyl_tb_tap_{j}", 0.006, 0.026, through=False)
        hw_lib.place(tb6, (-w / 2 + 0.006, dy, height), (0, 0, 1))
        bores.append(tb6)
    geom.boolean_difference(block, bores)
    # Open-deck siamesed coolant water jackets surrounding the 4.7 mm cylinder liner walls (cut sequentially).
    for s in (-1, 1):
        wj = geom.revolve(f"cyl_water_jacket_{s}", [
            (0.0462, 0.014), (0.0518, 0.014), (0.0518, height + 0.003), (0.0462, height + 0.003),
        ], segments=36, axis="Z", closed_profile=True)
        geom.transform(wj, location=(s * PITCH / 2, 0.0, 0.0))
        geom.boolean_difference(block, [wj])
    # Raised 100x machined displacement boss & 3D die-cast '649cm³' stamp + right water-jacket inlet spigot.
    disp_pad = geom.box("cyl_disp_pad", (0.0032, 0.032, 0.0092),
                        center=(-w / 2 - 0.0012, -0.024, 0.0082))
    geom.bevel(disp_pad, 0.0008, segments=2)
    geom.apply_modifiers(disp_pad)
    disp_txt = hw_lib.place_planar(
        hw_lib.embossed_label("cyl_disp_stamp", "649CM³", char_h=0.0040, stroke_w=0.00066, relief=0.00065),
        (-w / 2 - 0.0028, -0.024, 0.0082), (-1, 0, 0), (0, -1, 0),
    )
    wj_spigot = geom.cylinder_between(
        "cyl_wj_spigot", (-w / 2 + 0.002, -h / 2 + 0.014, 0.026),
        (-w / 2 - 0.014, -h / 2 - 0.006, 0.016), 0.0115, segments=18,
    )
    block = geom.join([block, disp_pad, disp_txt, wj_spigot], "cylinder_block_11005")
    _on_cylinder(block, BLOCK_BASE)
    add("cylinder_casting", "Twin-bore die-cast aluminium cylinder block (11005, 2 x 83.0 mm, 649 cm³)",
        block, "engine_black", CYL_AXIS, 0.08)

    # Multi-layer cylinder base gasket (11061) with twin 83 mm bores & cam-chain tunnel.
    bg = geom.slab("cylinder_base_gasket_11061", _rounded_rect(w + 0.004, h + 0.004, 0.018), 0.0005, 0.001)
    for s in (-1, 1):
        geom.boolean_difference(bg, [geom.cylinder(f"cbg_b_{s}", refs.BORE / 2 + 0.0008, 0.01, segments=36,
                                                   axis="Z", center=(s * PITCH / 2, 0.0, 0.0))])
    geom.boolean_difference(bg, [geom.box("cbg_tun", (0.022, 0.056, 0.012), center=(-w / 2 + 0.014, 0.0, 0.0))])
    _on_cylinder(bg, BLOCK_BASE - 0.001)
    add("base_gasket", "Cylinder base gasket (11061)", bg, "gasket_paper", CYL_AXIS, 0.03)

    for j, (dx, dy) in enumerate(((-0.072, -0.048), (0.072, 0.048))):
        dw = hw_lib.dowel_pin(f"cyl_dowel_{j}", 0.010, 0.014, hollow=True)
        hw_lib.place(dw, (dx, dy, -0.007), (0, 0, 1))
        _on_cylinder(dw, BLOCK_BASE)
        add(f"dowel_pin_{j + 1}", f"Cylinder deck alignment dowel {j + 1} (92043, 10 x 14 mm)",
            dw, "bearing_steel", CYL_AXIS, 0.015)

    for j, dy in enumerate((-0.034, 0.034)):
        sb = hw_lib.socket_bolt(f"cyl_tunnel_bolt_{j}", 0.006, 0.038)
        hw_lib.place(sb, (-w / 2 + 0.006, dy, height), (0, 0, 1))
        _on_cylinder(sb, BLOCK_BASE)
        add(f"tunnel_bolt_{j + 1}", f"Cam-tunnel clamping Allen bolt {j + 1} (92154, M6 x 1.0 x 38)",
            sb, "zinc_steel", CYL_AXIS, 0.16 + 0.015 * j)


def _spark_plug(name):
    """NGK CR9EIA-9 iridium spark plug: M10 x 1.0 threaded reach, crush gasket, 16 mm wrench hex,
    ribbed alumina ceramic insulator and terminal nut."""
    threads = hw_lib.threaded_shank(f"{name}_th", 0.010, 0.019, pitch=0.0010, thread_length=0.017)
    hex_b = hw_lib._chamfered_hex_head(f"{name}_hex", 0.016, 0.004, 0.010, washer_face=True, dished=False)
    collar = hw_lib._revolve(f"{name}_col", [(0.0, 0.0), (0.0075, 0.0), (0.0075, 0.004), (0.0, 0.004)], 24)
    ins = hw_lib._revolve(f"{name}_ins", [
        (0.0, 0.014), (0.0052, 0.014), (0.0052, 0.026), (0.0046, 0.028),
        (0.0052, 0.030), (0.0046, 0.032), (0.0052, 0.034), (0.0048, 0.042),
        (0.0022, 0.043), (0.0022, 0.050), (0.0, 0.050),
    ], 24)
    return geom.join([
        geom.material(threads, materials.get("zinc_steel")),
        geom.material(collar, materials.get("zinc_steel")),
        geom.material(hex_b, materials.get("zinc_steel")),
        geom.material(ins, materials.get("glass_clear")),
    ], name)


def _cylinder_head():
    """DOHC 8-valve cylinder head, MLS head gasket, camshaft bearing caps & 12 x M6 bolts,
    6 x M10 head bolts, NGK CR9EIA-9 spark plugs, exhaust studs & intake holders (fiche E1111)."""
    height = HEAD_TOP - DECK
    w, h = 2 * PITCH + 0.060, HEAD_DEPTH
    asm = parts.register_assembly(
        SYSTEM, 3, "cylinder_head", "DOHC 8-valve cylinder head, cam caps & spark plugs assembly (fiche E1111)",
        pivot=tuple(_yz(DECK + height / 2, 0)), explode_dir=tuple(CYL_AXIS), explode_dist=0.28,
        valves=refs.DATA["engine"]["valves"],
        spec="DOHC 8-valve pent-roof aluminium head (11008), MLS gasket (11004), cam caps & NGK CR9EIA-9 plugs")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    head = geom.slab("cylinder_head_slab", _rounded_rect(w, h, 0.016), height / 2, height)
    pieces = [head]
    for k in range(5):
        z = 0.012 + k * (height - 0.024) / 4
        pieces.append(geom.slab(f"head_fin_{k}", _rounded_rect(w + 0.010, h + 0.010, 0.02), z, 0.0035))
    for s in (-1, 1):
        pieces.append(geom.cylinder(f"exhaust_port_{s}", 0.023, 0.022, segments=28, axis="Y",
                                    center=(s * PITCH / 2, -h / 2 - 0.006, height * 0.40)))
        pieces.append(geom.cylinder(f"intake_port_{s}", 0.024, 0.018, segments=28, axis="Y",
                                    center=(s * PITCH / 2, h / 2 + 0.005, height * 0.58)))
        pieces.append(geom.box(f"front_mount_lug_{s}", (0.022, 0.040, 0.030),
                               center=(s * (w / 2 - 0.010), -h / 2 - 0.012, height * 0.70)))
    head = geom.join(pieces, "cylinder_head_11008")
    # Hollow upper valvetrain gallery, exhaust/intake port throats, 6 x M10 head-bolt bores & 2 x M10 spark-plug bores.
    h_bolts_xy = [(-0.092, -0.048), (0.0, -0.048), (0.092, -0.048),
                  (-0.092, 0.048), (0.0, 0.048), (0.092, 0.048)]
    h_cuts = [geom.box("head_cam_gallery", (w - 0.024, h - 0.024, height * 0.44),
                       center=(0.0, 0.0, height * 0.82))]
    for s in (-1, 1):
        h_cuts.append(geom.cylinder(f"ex_throat_{s}", 0.016, 0.050, segments=22, axis="Y",
                                    center=(s * PITCH / 2, -h / 2, height * 0.40)))
        h_cuts.append(geom.cylinder(f"in_throat_{s}", 0.017, 0.050, segments=22, axis="Y",
                                    center=(s * PITCH / 2, h / 2, height * 0.58)))
        ptap = hw_lib.tapped_bore_cutter(f"plug_tap_{s}", 0.010, height * 0.46, pitch=0.0010, through=True)
        hw_lib.place(ptap, (s * PITCH / 2, 0.0, height * 0.60), (0, 0, 1))
        h_cuts.append(ptap)
    for j, (bx, by) in enumerate(h_bolts_xy):
        h_cuts.append(geom.cylinder(f"head_bolt_bore_{j}", 0.0053, height * 1.4, segments=18, axis="Z",
                                    center=(bx, by, height * 0.40)))
    geom.boolean_difference(head, h_cuts)
    # Twin pent-roof combustion chamber domes under the cylinder head deck (z = 0..0.0145).
    for s in (-1, 1):
        dome_cut = geom.revolve(f"pent_roof_dome_{s}", [
            (0.0, -0.002), (0.0398, -0.002), (0.0398, 0.003), (0.026, 0.0135), (0.0, 0.0145),
        ], segments=36, axis="Z", closed_profile=True)
        geom.transform(dome_cut, location=(s * PITCH / 2, 0.0, 0.0))
        geom.boolean_difference(head, [dome_cut])
    _on_cylinder(head, DECK)
    add("head_casting", "DOHC 8-valve cylinder head casting (11008)", head, "engine_black", CYL_AXIS, 0.10)

    # Multi-layer steel (MLS) head gasket (11004).
    hg = geom.slab("head_gasket_11004", _rounded_rect(w + 0.002, h + 0.002, 0.016), 0.0006, 0.0012)
    for s in (-1, 1):
        geom.boolean_difference(hg, [geom.cylinder(f"hg_b_{s}", refs.BORE / 2 + 0.0008, 0.01, segments=36,
                                                   axis="Z", center=(s * PITCH / 2, 0.0, 0.0))])
    geom.boolean_difference(hg, [geom.box("hg_tun", (0.024, 0.058, 0.012), center=(-w / 2 + 0.018, 0.0, 0.0))])
    _on_cylinder(hg, DECK - 0.0012)
    add("head_gasket", "Multi-layer steel cylinder head gasket (11004)", hg, "stainless_steel", CYL_AXIS, 0.03)

    for j, (dx, dy) in enumerate(((-0.080, 0.052), (0.080, -0.052))):
        dw = hw_lib.dowel_pin(f"head_dowel_{j}", 0.010, 0.014, hollow=True)
        hw_lib.place(dw, (dx, dy, -0.007), (0, 0, 1))
        _on_cylinder(dw, DECK)
        add(f"head_dowel_{j + 1}", f"Head deck alignment dowel {j + 1} (92043A)", dw, "bearing_steel", CYL_AXIS, 0.015)

    # 6 x M10 x 1.25 x 115 cylinder head clamping bolts (92151 / 92153) & hardened washers (92200).
    h_bolts_xy = [(-0.092, -0.048), (0.0, -0.048), (0.092, -0.048),
                  (-0.092, 0.048), (0.0, 0.048), (0.092, 0.048)]
    for j, (bx, by) in enumerate(h_bolts_xy):
        hw_w = hw_lib.washer(f"head_wash_{j}", 0.0104, 0.020, 0.0022)
        hw_lib.place(hw_w, (bx, by, height * 0.60), (0, 0, 1))
        _on_cylinder(hw_w, DECK)
        add(f"head_washer_{j + 1}", f"Cylinder head bolt hardened washer {j + 1} (92200)",
            hw_w, "zinc_steel", CYL_AXIS, 0.16)
        hb = hw_lib.hex_bolt(f"head_bolt_{j}", 0.010, 0.112, flange=False, thread_length=0.034)
        hw_lib.place(hb, (bx, by, height * 0.625), (0, 0, 1))
        _on_cylinder(hb, DECK)
        add(f"head_bolt_{j + 1}", f"Cylinder head clamping bolt {j + 1} (92151, M10 x 1.25 x 112)",
            hb, "black_oxide", CYL_AXIS, 0.22 + 0.01 * (j % 3))

    # Two dual-journal camshaft bearing caps + 12 x M6 x 38 JIS flange bolts (92154A) (fiche E1111).
    for c_idx, (cx, cname) in enumerate(((-PITCH / 2, "right"), (PITCH / 2, "left"))):
        cap = geom.box(f"cam_cap_{cname}", (0.024, 0.112, 0.016), center=(cx, 0.0, height * 0.84))
        geom.bevel(cap, 0.002, segments=2)
        geom.apply_modifiers(cap)
        geom.boolean_difference(cap, [
            geom.cylinder(f"cc_bore_{c_idx}_{m}", 0.0033, 0.026, segments=16, axis="Z",
                          center=(cx, cy_off, height * 0.84))
            for m, cy_off in enumerate((-0.048, -0.020, 0.020, 0.048))
        ])
        _on_cylinder(cap, DECK)
        add(f"camshaft_cap_{cname}", f"Dual-journal camshaft bearing cap, {cname}",
            cap, "cast_aluminium", CYL_AXIS, 0.19)
        for m, cy_off in enumerate((-0.048, -0.020, 0.020, 0.048)):
            cb = hw_lib.hex_bolt(f"cam_cap_bolt_{c_idx}_{m}", 0.006, 0.038, flange=True, af=0.008)
            hw_lib.place(cb, (cx, cy_off, height * 0.92), (0, 0, 1))
            _on_cylinder(cb, DECK)
            add(f"cam_cap_bolt_{cname}_{m + 1}",
                f"Camshaft cap flange bolt {m + 1}, {cname} (92154A, M6 x 1.0 x 38)",
                cb, "zinc_steel", CYL_AXIS, 0.26 + 0.01 * m)

    # Two NGK CR9EIA-9 iridium spark plugs (15 N.m) down the central spark-plug wells.
    for s, side in ((-1, "right"), (1, "left")):
        plug = _spark_plug(f"spark_plug_{side}")
        hw_lib.place(plug, (s * PITCH / 2, 0.0, height * 0.44), (0, 0, 1))
        _on_cylinder(plug, DECK)
        add(f"spark_plug_{side}", f"Spark plug, {side} cylinder (NGK CR9EIA-9, M10 x 1.0, 15 N·m)",
            plug, None, CYL_AXIS, 0.24)

    # 4 x M8 x 1.25 x 38 double-ended exhaust port studs (92004) in the front exhaust spigots.
    for s, side in ((-1, "right"), (1, "left")):
        for j, dx in enumerate((-0.022, 0.022)):
            est = hw_lib.stud(f"ex_stud_{side}_{j}", 0.008, 0.036, bottom_thread=0.015, top_thread=0.018)
            hw_lib.place(est, (s * PITCH / 2 + dx, -h / 2 - 0.015, height * 0.40), (0, -1, 0))
            _on_cylinder(est, DECK)
            add(f"exhaust_stud_{side}_{j + 1}",
                f"Exhaust port stud {j + 1}, {side} (92004, M8 x 1.25 x 36)",
                est, "black_oxide", CYL_FWD, 0.14)

    # Twin intake manifold holders (16065), port O-rings (92055) & 4 x M6 Allen screws (92002) (fiche E1111).
    rear_dir = -CYL_FWD
    for s, side in ((-1, "right"), (1, "left")):
        holder = hw_lib.bush(f"intake_holder_{side}", 0.038, 0.052, 0.024)
        hw_lib.place(holder, (s * PITCH / 2, h / 2 + 0.012, height * 0.58), (0, 1, 0))
        _on_cylinder(holder, DECK)
        add(f"intake_holder_{side}", f"Throttle-body rubber intake holder, {side} (16065, 38 mm)",
            holder, "rubber", rear_dir, 0.15)
        ior = hw_lib.o_ring(f"intake_oring_{side}", 0.042, 0.0024)
        hw_lib.place(ior, (s * PITCH / 2, h / 2 + 0.010, height * 0.58), (0, 1, 0))
        _on_cylinder(ior, DECK)
        add(f"intake_o_ring_{side}", f"Intake holder port O-ring, {side} (92055)", ior, "rubber", rear_dir, 0.09)
        for j, dx in enumerate((-0.025, 0.025)):
            ib = hw_lib.socket_bolt(f"intake_bolt_{side}_{j}", 0.006, 0.018)
            hw_lib.place(ib, (s * PITCH / 2 + dx, h / 2 + 0.018, height * 0.58), (0, 1, 0))
            _on_cylinder(ib, DECK)
            add(f"intake_bolt_{side}_{j + 1}",
                f"Intake holder Allen screw {j + 1}, {side} (92002, M6 x 1.0 x 18)",
                ib, "zinc_steel", rear_dir, 0.21)


def _head_cover():
    """Cylinder head cover (14091), elastomer gasket (11061A), spark-plug well seals (11061),
    4 x shouldered bolts (92153) with seal washers (92055), and KCA reed-valve assembly (fiche E1112)."""
    height = COVER_TOP - HEAD_TOP
    w, h = 2 * PITCH + 0.040, HEAD_DEPTH - 0.015
    asm = parts.register_assembly(
        SYSTEM, 4, "head_cover", "Cylinder head cover, gasket & KCA reed-valve assembly (fiche E1112)",
        pivot=tuple(_yz(HEAD_TOP + height / 2, 0)), explode_dir=tuple(CYL_AXIS), explode_dist=0.38,
        spec="Die-cast twin-cam valve cover (14091), moulded perimeter seal (11061A) & KCA secondary air valve")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    cover = geom.slab("head_cover_14091", _rounded_rect(w, h, 0.028), height / 2, height)
    geom.bevel(cover, 0.010, segments=3, angle_deg=40)
    geom.apply_modifiers(cover)
    bolt_xy = [(-0.070, -0.040), (0.070, -0.040), (-0.070, 0.040), (0.070, 0.040)]
    wells = [geom.cylinder(f"hc_well_{i}", 0.009, 0.012, segments=18, axis="Z", center=(x, y, height))
             for i, (x, y) in enumerate(bolt_xy)]
    geom.boolean_difference(cover, wells)
    through_cuts = [geom.cylinder(f"hc_bolt_bore_{i}", 0.0033, height * 2.4, segments=16, axis="Z",
                                  center=(x, y, height / 2))
                    for i, (x, y) in enumerate(bolt_xy)]
    for s in (-1, 1):
        through_cuts.append(geom.cylinder(f"hc_plug_well_{s}", 0.0125, height * 2.4, segments=24, axis="Z",
                                          center=(s * PITCH / 2, 0.0, height / 2)))
    for j, sx in enumerate((-0.022, 0.022)):
        ktap = hw_lib.tapped_bore_cutter(f"hc_kca_tap_{j}", 0.006, 0.016, through=False)
        hw_lib.place(ktap, (sx, -0.008, height), (0, 0, 1))
        through_cuts.append(ktap)
    through_cuts.append(geom.box("hc_kca_port", (0.026, 0.022, 0.020), center=(0.0, -0.008, height)))
    geom.boolean_difference(cover, through_cuts)
    _on_cylinder(cover, HEAD_TOP)
    add("cover_casting", "Cylinder head valve cover casting (14091)", cover, "engine_black", CYL_AXIS, 0.14)

    # Moulded elastomer perimeter gasket (11061A).
    perim = _rounded_rect(w - 0.004, h - 0.004, 0.026)
    g_pts = [(x, y, 0.002) for x, y in perim]
    gasket = geom.tube("head_cover_gasket_11061A", g_pts, 0.0026, segments=10, cyclic=True, caps=False, smooth=False)
    _on_cylinder(gasket, HEAD_TOP - 0.002)
    add("perimeter_gasket", "Moulded rubber head-cover perimeter gasket (11061A)", gasket, "rubber", CYL_AXIS, 0.06)

    # Spark-plug tube seals (11061 x 2) & steel plug-well sleeves (92043 x 2).
    for s, side in ((-1, "right"), (1, "left")):
        p_seal = hw_lib.o_ring(f"hc_plug_seal_{side}", 0.026, 0.0032)
        hw_lib.place(p_seal, (s * PITCH / 2, 0.0, -0.002), (0, 0, 1))
        _on_cylinder(p_seal, HEAD_TOP)
        add(f"plug_well_seal_{side}", f"Spark-plug well elastomer seal, {side} (11061)",
            p_seal, "rubber", CYL_AXIS, 0.08)
        sleeve = hw_lib.dowel_pin(f"hc_plug_sleeve_{side}", 0.024, 0.028, hollow=True)
        hw_lib.place(sleeve, (s * PITCH / 2, 0.0, -0.026), (0, 0, 1))
        _on_cylinder(sleeve, HEAD_TOP)
        add(f"plug_tube_sleeve_{side}", f"Spark-plug tube guide sleeve, {side} (92043)",
            sleeve, "zinc_steel", CYL_AXIS, 0.04)

    # 4 x shouldered head-cover bolts (92153) & bonded rubber-steel seal washers (92055).
    for k, (x, y) in enumerate(bolt_xy):
        sw = hw_lib.washer(f"hc_seal_wash_{k}", 0.0065, 0.017, 0.003)
        hw_lib.place(sw, (x, y, height - 0.005), (0, 0, 1))
        _on_cylinder(sw, HEAD_TOP)
        add(f"seal_washer_{k + 1}", f"Head-cover bonded seal washer {k + 1} (92055)",
            sw, "rubber", CYL_AXIS, 0.20)
        hb = hw_lib.hex_bolt(f"hc_bolt_{k}", 0.006, 0.036, flange=True, af=0.010)
        hw_lib.place(hb, (x, y, height - 0.002), (0, 0, 1))
        _on_cylinder(hb, HEAD_TOP)
        add(f"cover_bolt_{k + 1}", f"Shouldered head-cover bolt {k + 1} (92153, M6 x 1.0)",
            hb, "zinc_steel", CYL_AXIS, 0.26 + 0.01 * k)

    # KCA secondary air-suction reed valve (12021), cap elbow (11065), hose clip (92171) & 2 x M6 bolts (92154).
    reed = geom.box("kca_reed_12021", (0.052, 0.038, 0.005), center=(0.0, -0.008, height + 0.001))
    geom.boolean_difference(reed, [
        geom.cylinder(f"kca_r_hole_{j}", 0.0032, 0.016, segments=16, axis="Z", center=(sx, -0.008, height + 0.001))
        for j, sx in enumerate((-0.022, 0.022))
    ])
    _on_cylinder(reed, HEAD_TOP)
    add("kca_reed_valve", "KCA clean-air reed valve assembly (12021)", reed, "stainless_steel", CYL_AXIS, 0.21)

    cap_base = geom.box("kca_cap_base", (0.056, 0.042, 0.010), center=(0.0, -0.008, height + 0.008))
    geom.bevel(cap_base, 0.003, segments=2)
    geom.apply_modifiers(cap_base)
    geom.boolean_difference(cap_base, [
        geom.cylinder(f"kca_c_hole_{j}", 0.0032, 0.024, segments=16, axis="Z", center=(sx, -0.008, height + 0.008))
        for j, sx in enumerate((-0.022, 0.022))
    ])
    spigot = geom.cylinder_between("kca_spigot", (0.0, -0.008, height + 0.012), (0.0, 0.028, height + 0.026),
                                   0.0085, segments=18)
    kca_cap = geom.join([cap_base, spigot], "kca_cap_11065")
    _on_cylinder(kca_cap, HEAD_TOP)
    add("kca_suction_cap", "Air-suction valve cap & hose spigot (11065)", kca_cap, "engine_black", CYL_AXIS, 0.27)

    for j, sx in enumerate((-0.022, 0.022)):
        kb = hw_lib.hex_bolt(f"kca_bolt_{j}", 0.006, 0.022, flange=True, af=0.008)
        hw_lib.place(kb, (sx, -0.008, height + 0.013), (0, 0, 1))
        _on_cylinder(kb, HEAD_TOP)
        add(f"kca_cap_bolt_{j + 1}", f"Air-suction cap flange bolt {j + 1} (92154, M6 x 1.0 x 22)",
            kb, "zinc_steel", CYL_AXIS, 0.34)


# ---------------------------------------------------------------- side covers (Fiche E1431)

def _dome_x(name, r_base, r_top, depth, x_base, out, centre):
    """Revolved cover dome on an X axis. out = -1 bulges to the right (-X), +1 to the left."""
    prof = [(0.0, 0.0), (r_base, 0.0), (r_base, depth * 0.35), (r_top + 0.012, depth * 0.85),
            (r_top, depth), (0.0, depth)]
    dome = geom.revolve(name, [(r, out * a) for r, a in prof], segments=64, axis="X")
    geom.transform(dome, location=(x_base, centre[0], centre[1]))
    return dome


def _cover_plate_and_gasket(prefix, hull_circles, bolt_yz, x_face, out_sign, flange_thick=0.011,
                            boss_r=0.0080, cavity_scale=0.82, dowel_indices=(0, 5)):
    """Build a die-cast cover flange with drilled M6 spotfaced bolt bosses and a matched
    0.8 mm composite perimeter gasket with punched bolt and dowel holes."""
    pts = []
    for cy, cz, rad, segs in hull_circles:
        pts += geom.circle_points(cy, cz, rad, segs)
    for by, bz in bolt_yz:
        pts += geom.circle_points(by, bz, boss_r, 12)
    outer = geom.convex_hull(pts)

    plate_x = x_face + out_sign * (flange_thick / 2.0)
    plate = geom.prism(f"{prefix}_flange", outer, plate_x, flange_thick)
    geom.bevel(plate, 0.0028, segments=2, angle_deg=40)
    geom.apply_modifiers(plate)

    bosses = []
    bolt_cutters = []
    gasket_cutters = []
    gasket_x = x_face - out_sign * 0.0005
    for idx, (by, bz) in enumerate(bolt_yz):
        boss_len = flange_thick + 0.003
        bx = x_face + out_sign * (boss_len / 2.0)
        b_obj = geom.cylinder(f"{prefix}_boss_{idx}", boss_r, boss_len, segments=20, axis="X",
                              center=(bx, by, bz))
        bosses.append(geom.material(b_obj, _black()))
        hole_r = 0.0041 if idx in dowel_indices else 0.0033
        bolt_cutters.append(geom.cylinder(f"{prefix}_bh_{idx}", 0.0033, flange_thick * 3.0 + 0.0005 * idx,
                                          segments=16, axis="X", center=(bx, by, bz)))
        gasket_cutters.append(geom.cylinder(f"{prefix}_gh_{idx}", hole_r, 0.008 + 0.0004 * idx,
                                            segments=16, axis="X", center=(gasket_x, by, bz)))

    flange = geom.join([geom.material(plate, _black())] + bosses, f"{prefix}_flange_cast")
    geom.boolean_difference(flange, bolt_cutters)

    oc_y = sum(p[0] for p in outer) / len(outer)
    oc_z = sum(p[1] for p in outer) / len(outer)
    gasket_outer = [(oc_y + (py - oc_y) * 0.972, oc_z + (pz - oc_z) * 0.972) for py, pz in outer]
    gasket = geom.prism(f"{prefix}_gasket", gasket_outer, gasket_x, 0.0009)
    # Cut bolt holes (all mutually disjoint), then cut each central cavity cleanly in turn.
    geom.boolean_difference(gasket, gasket_cutters)
    for idx, (cy, cz, rad, _) in enumerate(hull_circles):
        cav = geom.cylinder(f"{prefix}_gcav_{idx}", rad * cavity_scale, 0.012,
                            segments=28, axis="X", center=(gasket_x, cy, cz))
        geom.boolean_difference(gasket, [cav])
    return flange, gasket


def _clutch_cover():
    """Right-side clutch cover assembly (Kawasaki fiche E1431):
    14032 cover casting with 8-ray starburst ribs & top release-shaft tower, 11061 gasket,
    2 x 92043 dowel sleeves, 2 x 92046 needle bearings + 92049 oil seal, 11065 clutch centre cap
    + 92055A O-ring, 92066 timing plug + 92055B O-ring, 16115 oil filler plug + 92055 O-ring,
    52005 oil sight glass, 11054A guide bracket, and 12 x 92154B M6 x 28 JIS flange bolts."""
    cy, cz = refs.CLUTCH
    cr_y, cr_z = refs.CRANK
    x_face = CASE_RIGHT - 0.001

    # 12 perimeter M6 bolt ears around the clutch + crank cover contour.
    bolt_yz = [
        (cy + 0.098 * math.cos(math.radians(a)), cz + 0.098 * math.sin(math.radians(a)))
        for a in (-70, -32, 6, 44, 80, 116, 150)
    ] + [
        (cr_y + 0.072 * math.cos(math.radians(a)), cr_z + 0.072 * math.sin(math.radians(a)))
        for a in (145, 185, 225, 265, 305)
    ]
    flange, gasket = _cover_plate_and_gasket(
        "clutch_cover",
        [(cy, cz, 0.094, 36), (cr_y, cr_z, 0.068, 28)],
        bolt_yz, x_face, out_sign=-1, flange_thick=0.011, dowel_indices=(1, 8),
    )

    x_dome = x_face - 0.011
    dome = geom.material(_dome_x("clutch_dome", 0.092, 0.078, 0.022, x_dome, -1, (cy, cz)), _black())
    crank_dome = geom.material(_dome_x("crank_right_dome", 0.064, 0.050, 0.014, x_dome, -1, (cr_y, cr_z)), _black())
    # Vertical clutch-release shaft tower on top of the clutch dome (fiche E1431: holds 2x 92046 + 92049).
    rel_x, rel_y, rel_z = x_face - 0.022, cy - 0.012, cz + 0.088
    tower = geom.cylinder("clutch_release_tower", 0.0135, 0.040, segments=24, axis="Z",
                          center=(rel_x, rel_y, rel_z + 0.006))
    tower_bore = geom.cylinder("clutch_release_bore", 0.0092, 0.046, segments=20, axis="Z",
                               center=(rel_x, rel_y, rel_z + 0.008))
    geom.boolean_difference(tower, [tower_bore])
    pieces = [flange, dome, crank_dome, geom.material(tower, _black())]

    face_x = x_dome - 0.022
    for k in range(8):
        a = math.radians(22.5 + 45.0 * k)
        radial = Vector((0, math.cos(a), math.sin(a)))
        tangent = Vector((0, -math.sin(a), math.cos(a)))
        base, tip = 0.023, 0.078
        pts = [Vector((face_x, cy, cz)) + radial * base + tangent * 0.0065,
               Vector((face_x, cy, cz)) + radial * tip,
               Vector((face_x, cy, cz)) + radial * base - tangent * 0.0065]
        verts = [tuple(p) for p in pts] + [tuple(p + Vector((-0.0032, 0, 0))) for p in pts]
        spike = geom.mesh_object(f"clutch_spike_{k}", verts, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1),
                                                              (1, 4, 5, 2), (2, 5, 3, 0)])
        pieces.append(geom.material(spike, _black()))

    cover = geom.join(pieces, "clutch_cover_casting")
    # Recessed threaded ports for centre cap, timing plug, oil filler and sight-glass window.
    ports = [
        geom.cylinder("cc_port_center", 0.018, 0.014, segments=24, axis="X", center=(face_x, cy, cz)),
        geom.cylinder("cc_port_timing", 0.012, 0.014, segments=20, axis="X", center=(x_dome - 0.018, cr_y, cr_z)),
        geom.cylinder("cc_port_filler", 0.010, 0.016, segments=20, axis="X", center=(x_face - 0.012, 0.096, 0.418)),
        geom.cylinder("cc_port_sight", 0.012, 0.016, segments=24, axis="X", center=(x_face - 0.011, 0.0195, 0.3435)),
    ]
    geom.boolean_difference(cover, ports)
    # 100x raised oil-capacity stamp ('1.9L') & upper/lower oil-level gauge ticks beside sight glass (52005).
    oil_marks = [
        geom.material(
            hw_lib.place_planar(
                hw_lib.embossed_label("cc_oil_stamp", "1.9L", char_h=0.0036, stroke_w=0.00060, relief=0.00055),
                (x_face - 0.0110, 0.0465, 0.3435), (-1, 0, 0), (0, -1, 0),
            ), _black()),
        geom.material(geom.box("cc_lvl_hi", (0.0014, 0.0055, 0.0009),
                               center=(x_face - 0.0112, 0.0345, 0.3498)), _black()),
        geom.material(geom.box("cc_lvl_lo", (0.0014, 0.0055, 0.0009),
                               center=(x_face - 0.0112, 0.0345, 0.3372)), _black()),
    ]
    cover = geom.join([cover] + oil_marks, "clutch_cover_casting")

    asm = parts.register_assembly(
        SYSTEM, 5, "clutch_cover", "Clutch cover assembly, right side (fiche E1431)",
        pivot=(x_face - 0.012, cy, cz), explode_dir=(-1, 0, 0), explode_dist=0.22,
        spec=f"{refs.DATA['drivetrain']['clutch']}; die-cast aluminium cover with 12 x M6 flange bolts")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    add("cover_casting", "Clutch cover casting (14032)", cover, "engine_black", (-1, 0, 0), 0.14)
    add("gasket", "Clutch cover perimeter gasket (11061)", gasket, "gasket_paper", (-1, 0, 0), 0.06)

    for j, d_idx in enumerate((1, 8)):
        dy, dz = bolt_yz[d_idx]
        dowel = hw_lib.dowel_pin(f"clutch_dowel_{j}", 0.008, 0.014, hollow=True)
        hw_lib.place(dowel, (x_face - 0.006, dy, dz), (1, 0, 0))
        add(f"dowel_pin_{j + 1}", f"Alignment dowel sleeve {j + 1} (92043, 8 x 14 mm)",
            dowel, "bearing_steel", (-1, 0, 0), 0.03)

    # Vertical clutch-release shaft bearings (2 x 92046) and oil seal (92049) in the top tower.
    for j, z_off in enumerate((-0.006, 0.008)):
        nb = hw_lib.needle_bearing(f"clutch_rel_nb_{j}", 0.012, 0.018, 0.012, rollers=12)
        hw_lib.place(nb, (rel_x, rel_y, rel_z + z_off), (0, 0, 1))
        add(f"release_needle_bearing_{j + 1}",
            f"Clutch release needle bearing {j + 1} (92046, 12 x 18 x 12 mm)",
            nb, "bearing_steel", (0, 0, 1), 0.09 + 0.05 * j)
    r_seal = hw_lib.oil_seal("clutch_rel_seal", 0.012, 0.022, 0.005)
    hw_lib.place(r_seal, (rel_x, rel_y, rel_z + 0.021), (0, 0, 1))
    add("release_oil_seal", "Clutch release shaft oil seal (92049, 12 x 22 x 5 mm)",
        r_seal, "rubber", (0, 0, 1), 0.20)

    # Clutch centre cap (11065) + O-ring (92055A).
    c_cap = hw_lib.socket_bolt("clutch_center_cap", 0.024, 0.008, thread_length=0.007)
    hw_lib.place(c_cap, (face_x - 0.001, cy, cz), (-1, 0, 0))
    add("center_cap", "Clutch centre inspection cap (11065)", c_cap, "black_anodised", (-1, 0, 0), 0.26)
    c_or = hw_lib.o_ring("clutch_center_oring", 0.024, 0.0022)
    hw_lib.place(c_or, (face_x + 0.001, cy, cz), (-1, 0, 0))
    add("center_cap_o_ring", "Centre cap O-ring (92055A)", c_or, "rubber", (-1, 0, 0), 0.21)

    # Crank timing inspection plug (92066) + O-ring (92055B).
    t_plug = hw_lib.socket_bolt("timing_plug", 0.016, 0.009, thread_length=0.008)
    hw_lib.place(t_plug, (x_dome - 0.018, cr_y, cr_z), (-1, 0, 0))
    add("timing_plug", "Timing inspection plug (92066, M16 x 1.5 Allen)", t_plug, "black_anodised", (-1, 0, 0), 0.25)
    t_or = hw_lib.o_ring("timing_plug_oring", 0.016, 0.0019)
    hw_lib.place(t_or, (x_dome - 0.016, cr_y, cr_z), (-1, 0, 0))
    add("timing_plug_o_ring", "Timing plug O-ring (92055B)", t_or, "rubber", (-1, 0, 0), 0.20)

    # Threaded oil filler plug with finger paddle (16115) + O-ring (92055).
    f_threads = hw_lib.threaded_shank("filler_threads", 0.020, 0.011, pitch=0.0015, thread_length=0.010)
    f_collar = hw_lib._revolve("filler_collar", [(0.0, 0.0), (0.0145, 0.0), (0.0145, 0.004), (0.0, 0.004)], 28)
    f_paddle = geom.box("filler_paddle", (0.027, 0.0045, 0.013), center=(0, 0, 0.010))
    geom.bevel(f_paddle, 0.0012, segments=2)
    geom.apply_modifiers(f_paddle)
    filler = geom.join([f_threads, f_collar, f_paddle], "oil_filler_plug")
    hw_lib.place(filler, (x_face - 0.012, 0.096, 0.418), (-1, 0, 0))
    add("oil_filler_cap", "Oil filler threaded plug (16115, M20)", filler, "plastic_black_textured", (-1, 0, 0), 0.27)
    f_or = hw_lib.o_ring("filler_oring", 0.019, 0.0024)
    hw_lib.place(f_or, (x_face - 0.010, 0.096, 0.418), (-1, 0, 0))
    add("oil_filler_o_ring", "Oil filler O-ring (92055)", f_or, "rubber", (-1, 0, 0), 0.22)

    # Oil level sight glass (52005): metal retainer bezel + clear glass lens.
    sg_ring = hw_lib.oil_seal("sight_glass_ring", 0.016, 0.025, 0.005)
    hw_lib.place(sg_ring, (x_face - 0.014, 0.0195, 0.3435), (-1, 0, 0))
    sg_lens = geom.cylinder("sight_glass_lens", 0.0085, 0.0025, segments=24, axis="X",
                            center=(x_face - 0.0165, 0.0195, 0.3435))
    sight = geom.join([geom.material(sg_ring, materials.get("zinc_steel")),
                       geom.material(sg_lens, materials.get("glass_clear"))], "oil_sight_glass")
    add("oil_sight_glass", "Oil level inspection window (52005)", sight, None, (-1, 0, 0), 0.23)

    # Front hose/cable guide bracket (11054A) spanning two lower-front cover bolts.
    by_a, bz_a = bolt_yz[9]
    by_b, bz_b = bolt_yz[10]
    br_pts = geom.convex_hull(geom.circle_points(by_a, bz_a, 0.008, 12)
                              + geom.circle_points(by_b, bz_b, 0.008, 12)
                              + geom.circle_points(by_a - 0.016, 0.5 * (bz_a + bz_b), 0.007, 10))
    bracket = geom.prism("clutch_guide_bracket", br_pts, x_face - 0.013, 0.0022)
    geom.boolean_difference(bracket, [
        geom.cylinder("cgb_h1", 0.0034, 0.010, segments=14, axis="X", center=(x_face - 0.013, by_a, bz_a)),
        geom.cylinder("cgb_h2", 0.0034, 0.010, segments=14, axis="X", center=(x_face - 0.013, by_b, bz_b)),
    ])
    add("guide_bracket", "Water-hose / cable guide bracket (11054A)", bracket, "satin_black_frame", (-1, 0, 0), 0.24)

    # 12 individual M6 x 1.0 x 28 JIS flange bolts (92154B, 8 mm wrench head).
    for k, (by, bz) in enumerate(bolt_yz):
        extra = 0.0022 if k in (9, 10) else 0.0
        bolt = hw_lib.hex_bolt(f"clutch_bolt_{k}", 0.006, 0.028, flange=True, af=0.008)
        hw_lib.place(bolt, (x_face - 0.0125 - extra, by, bz), (-1, 0, 0))
        add(f"bolt_m6x28_{k + 1:02d}", f"Clutch cover flange bolt {k + 1} (92154B, M6 x 1.0 x 28)",
            bolt, "zinc_steel", (-1, 0, 0), 0.31 + 0.012 * (k % 3),
            spec="JIS B 1189 M6 x 1.0 x 28, 8 mm hex flange")

    # Forged clutch-release actuator lever arm & return torsion spring atop the release tower (13102 / 92145).
    arm_piv = Vector((rel_x, rel_y, rel_z + 0.028))
    rel_arm = geom.join([
        geom.cylinder("clutch_rel_shaft_top", 0.006, 0.036, segments=18, axis="Z",
                      center=(rel_x, rel_y, rel_z + 0.016)),
        geom.box("clutch_rel_lever", (0.014, 0.052, 0.005),
                 center=(rel_x + 0.006, rel_y - 0.020, rel_z + 0.030)),
        hw_lib.place(hw_lib.coil_spring("clutch_rel_torsion", 0.018, 0.0020, 0.012, 4),
                     (rel_x, rel_y, rel_z + 0.022), (0, 0, 1)),
    ], "clutch_release_arm_13102")
    add("clutch_release_arm", "Forged clutch release shaft, actuator arm & return spring (13102)",
        rel_arm, "zinc_steel", (0, 0, 1), 0.25, pivot=tuple(arm_piv))


def _left_cover():
    """Left-side generator / alternator cover assembly (Kawasaki fiche E1431):
    14031 figure-8 stator + starter-idler casting, 11061A gasket, 2 x 92043 dowel sleeves,
    11054 front stay bracket, 92173 harness clamp, and 10 x M6 JIS flange bolts (92154B/F/G)."""
    cy, cz = refs.CRANK
    iy, iz = cy + 0.044, cz + 0.092          # upper starter-torque-limiter lobe (diagram E1431)
    x_face = CASE_LEFT + 0.001

    bolt_yz = [
        (cy + 0.082 * math.cos(math.radians(a)), cz + 0.082 * math.sin(math.radians(a)))
        for a in (135, 175, 215, 255, 295, 335, 15)
    ] + [
        (iy + 0.046 * math.cos(math.radians(a)), iz + 0.046 * math.sin(math.radians(a)))
        for a in (35, 85, 130)
    ]
    flange, gasket = _cover_plate_and_gasket(
        "generator_cover",
        [(cy, cz, 0.078, 36), (iy, iz, 0.042, 24)],
        bolt_yz, x_face, out_sign=1, flange_thick=0.011, dowel_indices=(2, 8),
    )
    x_dome = x_face + 0.011
    stator_dome = geom.material(_dome_x("generator_dome", 0.076, 0.056, 0.030, x_dome, 1, (cy, cz)), _black())
    idler_dome = geom.material(_dome_x("idler_dome", 0.040, 0.028, 0.022, x_dome, 1, (iy, iz)), _black())
    pieces = [flange, stator_dome, idler_dome]

    face_x = x_dome + 0.030
    for k in range(8):
        a = math.radians(22.5 + 45.0 * k)
        radial = Vector((0, math.cos(a), math.sin(a)))
        tangent = Vector((0, -math.sin(a), math.cos(a)))
        pts = [Vector((face_x, cy, cz)) + radial * 0.016 + tangent * 0.0055,
               Vector((face_x, cy, cz)) + radial * 0.066,
               Vector((face_x, cy, cz)) + radial * 0.016 - tangent * 0.0055]
        verts = [tuple(p) for p in pts] + [tuple(p + Vector((0.0028, 0, 0))) for p in pts]
        rib = geom.mesh_object(f"gen_rib_{k}", verts, [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3),
                                                       (1, 2, 5, 4), (2, 0, 3, 5)])
        pieces.append(geom.material(rib, _black()))
    cover = geom.join(pieces, "generator_cover_casting")

    asm = parts.register_assembly(
        SYSTEM, 6, "generator_cover", "Generator cover assembly, left side (fiche E1431)",
        pivot=(x_face + 0.012, cy, cz), explode_dir=(1, 0, 0), explode_dist=0.22,
        spec="Die-cast stator & starter-gear cover with 10 x M6 JIS flange bolts")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    add("cover_casting", "Generator cover casting (14031)", cover, "engine_black", (1, 0, 0), 0.14)
    add("gasket", "Generator cover perimeter gasket (11061A)", gasket, "gasket_paper", (1, 0, 0), 0.06)

    for j, d_idx in enumerate((2, 8)):
        dy, dz = bolt_yz[d_idx]
        dowel = hw_lib.dowel_pin(f"gen_dowel_{j}", 0.008, 0.014, hollow=True)
        hw_lib.place(dowel, (x_face - 0.006, dy, dz), (1, 0, 0))
        add(f"dowel_pin_{j + 1}", f"Alignment dowel sleeve {j + 1} (92043, 8 x 14 mm)",
            dowel, "bearing_steel", (1, 0, 0), 0.03)

    # Front stamped stay bracket (11054) across two front stator bolts.
    by_a, bz_a = bolt_yz[1]
    by_b, bz_b = bolt_yz[2]
    st_pts = geom.convex_hull(geom.circle_points(by_a, bz_a, 0.008, 12)
                              + geom.circle_points(by_b, bz_b, 0.008, 12)
                              + geom.circle_points(by_b - 0.026, 0.5 * (bz_a + bz_b), 0.008, 10))
    stay = geom.prism("gen_front_stay", st_pts, x_face + 0.013, 0.0024)
    geom.boolean_difference(stay, [
        geom.cylinder("gfs_h1", 0.0034, 0.010, segments=14, axis="X", center=(x_face + 0.013, by_a, bz_a)),
        geom.cylinder("gfs_h2", 0.0034, 0.010, segments=14, axis="X", center=(x_face + 0.013, by_b, bz_b)),
    ])
    add("front_bracket", "Generator front fairing/harness stay (11054)", stay, "satin_black_frame", (1, 0, 0), 0.22)

    # Lower stator lead clamp (92173) on bolt index 4.
    cy_c, cz_c = bolt_yz[4]
    clamp = geom.box("gen_wire_clamp", (0.008, 0.022, 0.012), center=(x_face + 0.015, cy_c + 0.006, cz_c - 0.004))
    geom.bevel(clamp, 0.002, segments=2)
    geom.apply_modifiers(clamp)
    geom.boolean_difference(clamp, [
        geom.cylinder("gwc_h", 0.0034, 0.020, segments=14, axis="X", center=(x_face + 0.015, cy_c, cz_c))
    ])
    add("wire_clamp", "Stator lead harness clamp (92173)", clamp, "rubber", (1, 0, 0), 0.23)

    # 10 individual M6 x 1.0 JIS flange bolts: 92154B (28 mm), 92154F (35 mm), 92154G (65 mm long bolt).
    lengths = [0.028, 0.028, 0.035, 0.065, 0.028, 0.035, 0.028, 0.028, 0.035, 0.028]
    codes = ["92154B", "92154B", "92154F", "92154G", "92154B", "92154F", "92154B", "92154B", "92154F", "92154B"]
    for k, ((by, bz), blen, fcode) in enumerate(zip(bolt_yz, lengths, codes)):
        extra = 0.0026 if k in (1, 2, 4) else 0.0
        bolt = hw_lib.hex_bolt(f"gen_bolt_{k}", 0.006, blen, flange=True, af=0.008)
        hw_lib.place(bolt, (x_face + 0.0125 + extra, by, bz), (1, 0, 0))
        mm = round(blen * 1000)
        add(f"bolt_m6x{mm}_{k + 1:02d}", f"Generator cover flange bolt {k + 1} ({fcode}, M6 x 1.0 x {mm})",
            bolt, "zinc_steel", (1, 0, 0), 0.29 + 0.014 * (k % 3),
            spec=f"JIS B 1189 M6 x 1.0 x {mm}, 8 mm hex flange")


def _sprocket_cover():
    """Left front-sprocket guard & gear-shift shaft housing assembly (Kawasaki fiche E1431):
    14093 shift shaft cover + 11061B gasket + 2 x 610 dowel pins + 92046A needle bearing +
    92049A oil seal + 92009 JIS cross screw + 4 x M6 flange bolts + 21176 gear sensor (with 670
    O-ring, 411 washer & 92154H bolt), plus 14026 outer sprocket cover & 3 x 92154C M6 x 45 bolts."""
    oy, oz = refs.OUTPUT_SHAFT
    sy, sz = oy + 0.056, oz - 0.058          # gear-shift spindle below/behind countershaft
    x_case = CASE_LEFT - 0.036               # narrowed rear-left crankcase face behind sprocket
    x_outer = refs.CHAIN_X + 0.024

    # 14093 gear-shift housing bolted to the crankcase below/behind the front sprocket.
    sh_bolts = [
        (sy - 0.032, sz + 0.032),
        (sy + 0.028, sz + 0.034),
        (sy + 0.036, sz - 0.018),
        (sy - 0.026, sz - 0.030),
    ]
    sh_flange, sh_gasket = _cover_plate_and_gasket(
        "shift_housing",
        [(sy, sz, 0.034, 28), (sy - 0.014, sz + 0.026, 0.022, 20)],
        sh_bolts, x_case, out_sign=1, flange_thick=0.014, boss_r=0.0072,
        cavity_scale=0.62, dowel_indices=(0, 2),
    )
    boss_shift = geom.cylinder("shift_spindle_boss", 0.016, 0.024, segments=28, axis="X",
                               center=(x_case + 0.016, sy, sz))
    shift_housing = geom.join([sh_flange, geom.material(boss_shift, _black())], "shift_housing_14093")
    geom.boolean_difference(shift_housing, [
        geom.cylinder("shift_spindle_bore", 0.0102, 0.040, segments=24, axis="X",
                      center=(x_case + 0.016, sy, sz)),
        geom.cylinder("gear_sensor_port", 0.0095, 0.030, segments=20, axis="X",
                      center=(x_case + 0.014, sy - 0.014, sz + 0.026)),
    ])

    # 14026 outer front-sprocket cover sitting outboard of the 520 chain & 15T sprocket.
    sp_bolts = [
        (oy - 0.062, oz + 0.036),
        (oy + 0.048, oz + 0.042),
        (oy - 0.032, oz - 0.056),
    ]
    sp_pts = (geom.circle_points(oy, oz, 0.064, 32)
              + [pt for by, bz in sp_bolts for pt in geom.circle_points(by, bz, 0.009, 12)])
    sp_plate = geom.prism("sprocket_cover_plate", geom.convex_hull(sp_pts), x_outer, 0.008)
    geom.bevel(sp_plate, 0.003, segments=2)
    geom.apply_modifiers(sp_plate)
    sp_ring = geom.cylinder("sprocket_cover_ring", 0.044, 0.012, segments=36, axis="X",
                            center=(x_outer + 0.004, oy, oz))
    standoffs = [geom.cylinder(f"sp_standoff_{i}", 0.008, 0.026, segments=18, axis="X",
                               center=(x_outer - 0.013, by, bz))
                 for i, (by, bz) in enumerate(sp_bolts)]
    sp_cover = geom.join([geom.material(sp_plate, _black()), geom.material(sp_ring, _black())]
                         + [geom.material(s, _black()) for s in standoffs], "sprocket_cover_14026")
    sp_cuts = [geom.cylinder("sp_center_recess", 0.034, 0.012, segments=32, axis="X",
                             center=(x_outer + 0.007, oy, oz))]
    for i, (by, bz) in enumerate(sp_bolts):
        sp_cuts.append(geom.cylinder(f"sp_bh_{i}", 0.0034, 0.045, segments=16, axis="X",
                                     center=(x_outer - 0.008, by, bz)))
    geom.boolean_difference(sp_cover, sp_cuts)

    asm = parts.register_assembly(
        SYSTEM, 7, "sprocket_cover", "Front sprocket cover & shift housing assembly (fiche E1431)",
        pivot=(x_outer, oy, oz), explode_dir=(1, 0, 0.15), explode_dist=0.22,
        spec="Outer sprocket guard (14026) + gear-shift shaft housing (14093), sensor and bearings")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    add("shift_housing", "Gear-shift shaft housing (14093)", shift_housing, "engine_black", (1, 0, 0), 0.10)
    add("shift_gasket", "Shift housing perimeter gasket (11061B)", sh_gasket, "gasket_paper", (1, 0, 0), 0.05)

    for j, d_idx in enumerate((0, 2)):
        dy, dz = sh_bolts[d_idx]
        pin = hw_lib.dowel_pin(f"shift_dowel_{j}", 0.006, 0.010, hollow=False)
        hw_lib.place(pin, (x_case - 0.005, dy, dz), (1, 0, 0))
        add(f"dowel_pin_{j + 1}", f"Alignment dowel pin {j + 1} (610, 6 x 10 mm)",
            pin, "bearing_steel", (1, 0, 0), 0.025)

    nb = hw_lib.needle_bearing("shift_nb", 0.014, 0.020, 0.012, rollers=14)
    hw_lib.place(nb, (x_case + 0.008, sy, sz), (1, 0, 0))
    add("shift_needle_bearing", "Shift spindle needle bearing (92046A, 14 x 20 x 12 mm)",
        nb, "bearing_steel", (1, 0, 0), 0.15)
    seal = hw_lib.oil_seal("shift_oil_seal", 0.014, 0.024, 0.006)
    hw_lib.place(seal, (x_case + 0.022, sy, sz), (1, 0, 0))
    add("shift_oil_seal", "Shift spindle radial oil seal (92049A, 14 x 24 x 6 mm)",
        seal, "rubber", (1, 0, 0), 0.20)

    # Gear position sensor (21176) + O-ring (670) + washer (411) + flange bolt (92154H).
    gy, gz = sy - 0.014, sz + 0.026
    sens_body = geom.cylinder("gear_sensor_body", 0.011, 0.014, segments=24, axis="X",
                              center=(x_case + 0.020, gy, gz))
    sens_ear = geom.box("gear_sensor_ear", (0.005, 0.016, 0.012),
                        center=(x_case + 0.018, gy - 0.013, gz))
    geom.bevel(sens_ear, 0.0018, segments=2)
    geom.apply_modifiers(sens_ear)
    sensor = geom.join([sens_body, sens_ear], "gear_position_sensor")
    geom.boolean_difference(sensor, [
        geom.cylinder("gs_bh", 0.0033, 0.016, segments=14, axis="X",
                      center=(x_case + 0.018, gy - 0.016, gz))
    ])
    add("gear_sensor", "Gear position sensor (21176)", sensor, "plastic_black_textured", (1, 0, 0), 0.21)
    s_or = hw_lib.o_ring("gear_sensor_oring", 0.016, 0.0019)
    hw_lib.place(s_or, (x_case + 0.014, gy, gz), (1, 0, 0))
    add("sensor_o_ring", "Gear sensor O-ring (670)", s_or, "rubber", (1, 0, 0), 0.16)
    s_wash = hw_lib.washer("gear_sensor_washer", 0.0064, 0.013, 0.0014)
    hw_lib.place(s_wash, (x_case + 0.0205, gy - 0.016, gz), (1, 0, 0))
    add("sensor_washer", "Gear sensor plain washer (411)", s_wash, "zinc_steel", (1, 0, 0), 0.25)
    s_bolt = hw_lib.hex_bolt("gear_sensor_bolt", 0.006, 0.018, flange=True, af=0.008)
    hw_lib.place(s_bolt, (x_case + 0.022, gy - 0.016, gz), (1, 0, 0))
    add("sensor_bolt", "Gear sensor flange bolt (92154H, M6 x 1.0 x 18)", s_bolt, "zinc_steel", (1, 0, 0), 0.29)

    # JIS cross-head retaining screw (92009) + 4 shift-housing M6 flange bolts (92154 / D / E).
    j_screw = hw_lib.jis_screw("shift_jis_screw", 0.006, 0.016, head="pan")
    hw_lib.place(j_screw, (x_case + 0.014, sy + 0.018, sz - 0.022), (1, 0, 0))
    add("retaining_screw", "Shift guide JIS cross screw (92009, M6 x 1.0 x 16)",
        j_screw, "zinc_steel", (1, 0, 0), 0.23)

    for k, ((by, bz), blen, fcode) in enumerate(zip(
        sh_bolts, (0.030, 0.030, 0.040, 0.035), ("92154", "92154", "92154D", "92154E")
    )):
        b = hw_lib.hex_bolt(f"shift_bolt_{k}", 0.006, blen, flange=True, af=0.008)
        hw_lib.place(b, (x_case + 0.0155, by, bz), (1, 0, 0))
        mm = round(blen * 1000)
        add(f"housing_bolt_{k + 1}", f"Shift housing flange bolt {k + 1} ({fcode}, M6 x 1.0 x {mm})",
            b, "zinc_steel", (1, 0, 0), 0.26 + 0.01 * k)

    # Outer front sprocket guard (14026) and its 3 long M6 x 45 flange bolts (92154C).
    add("outer_cover", "Front sprocket outer cover (14026)", sp_cover, "engine_black", (1, 0, 0), 0.34)
    for k, (by, bz) in enumerate(sp_bolts):
        b = hw_lib.hex_bolt(f"sprocket_cover_bolt_{k}", 0.006, 0.045, flange=True, af=0.008)
        hw_lib.place(b, (x_outer + 0.004, by, bz), (1, 0, 0))
        add(f"cover_bolt_{k + 1}", f"Sprocket cover flange bolt {k + 1} (92154C, M6 x 1.0 x 45)",
            b, "zinc_steel", (1, 0, 0), 0.44 + 0.012 * k,
            spec="JIS B 1189 M6 x 1.0 x 45, 8 mm hex flange")


# ---------------------------------------------------------------- exhaust (Fiche E1140)

def _headers():
    """2-into-1 stainless exhaust headers, 2-bolt oval port flanges, copper port gaskets (11061),
    4 x M8 exhaust flange nuts (92210) and heated O2 lambda sensor (fiche E1140)."""
    port_d = DECK + (HEAD_TOP - DECK) * 0.40
    asm = parts.register_assembly(
        SYSTEM, 8, "exhaust_headers", "2-into-1 exhaust headers, port flanges & O2 sensor assembly (fiche E1140)",
        pivot=(0.0, -0.300, 0.300), explode_dir=(0, -1, -0.4), explode_dist=0.25,
        lowest_point_mm=185,
        spec="Stainless 2-into-1 headers with oval clamping collars, copper port gaskets & O2 sensor")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 42)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    pieces = []
    for k, s in enumerate((-1, 1)):
        port = _yz(port_d, HEAD_DEPTH / 2 + 0.016)
        x0 = s * PITCH / 2
        path = [
            (x0, port.y, port.z),
            (x0 * 1.05, port.y - 0.040, port.z - 0.030),
            (x0 * 1.00, -0.300 - 0.012 * k, 0.430),
            (x0 * 0.95, -0.312 - 0.012 * k, 0.310),
            (x0 * 0.80, -0.290 - 0.010 * k, 0.225),
            (x0 * 0.55, -0.235, 0.198),
            (x0 * 0.25, -0.150, 0.192),
            (0.0, -0.090, 0.195),
        ]
        pieces.append(geom.tube(f"header_{s}", path, 0.0185, segments=20))
        # Oval 2-bolt exhaust clamping flange at the cylinder-head port.
        fl_pts = geom.convex_hull(geom.circle_points(0.0, 0.0, 0.023, 20)
                                  + geom.circle_points(-0.022, 0.0, 0.009, 12)
                                  + geom.circle_points(0.022, 0.0, 0.009, 12))
        fl = geom.slab(f"ex_flange_{s}", fl_pts, 0.0, 0.007)
        geom.boolean_difference(fl, [
            geom.cylinder(f"exf_c_{s}", 0.0188, 0.02, segments=22, axis="Z"),
            geom.cylinder(f"exf_h1_{s}", 0.0044, 0.02, segments=14, axis="Z", center=(-0.022, 0.0, 0.0)),
            geom.cylinder(f"exf_h2_{s}", 0.0044, 0.02, segments=14, axis="Z", center=(0.022, 0.0, 0.0)),
        ])
        hw_lib.place(fl, (x0, port.y, port.z), tuple(CYL_FWD))
        pieces.append(fl)

    pieces.append(geom.tube("collector", [(0.0, -0.100, 0.195), (-0.010, -0.050, 0.197),
                                          (-0.030, 0.000, 0.205)], 0.026, segments=24))
    pre_box = geom.box("catalytic_prechamber", (0.118, 0.155, 0.056), center=(-0.036, 0.022, 0.208))
    geom.bevel(pre_box, 0.016, segments=3)
    geom.apply_modifiers(pre_box)
    pieces.append(pre_box)
    pieces.append(geom.tube("catalyst", [(-0.045, 0.055, 0.214), (-0.082, 0.082, 0.228),
                                         (-0.115, 0.105, 0.240)], 0.032, segments=28))
    headers = geom.join(pieces, "exhaust_headers_welded")
    add("header_pipes", "Welded 2-into-1 stainless downpipes & collector", headers, "heat_blued_steel", CYL_FWD, 0.08)

    # Copper crush exhaust port ring gaskets (11061 x 2) & 4 x M8 collared flange nuts (92210).
    for s, side in ((-1, "right"), (1, "left")):
        port = _yz(port_d, HEAD_DEPTH / 2 + 0.012)
        x0 = s * PITCH / 2
        eg = hw_lib.o_ring(f"ex_gasket_{side}", 0.035, 0.0042)
        hw_lib.place(eg, (x0, port.y, port.z), tuple(CYL_FWD))
        add(f"port_gasket_{side}", f"Copper crush exhaust port gasket, {side} (11061)",
            eg, "copper_washer", CYL_FWD, 0.03)
        for j, dx in enumerate((-0.022, 0.022)):
            en = hw_lib.nut(f"ex_nut_{side}_{j}", 0.008, height=0.010, flange=True)
            hw_lib.place(en, Vector((x0 + dx, port.y, port.z)) + CYL_FWD * 0.008, tuple(CYL_FWD))
            add(f"flange_nut_{side}_{j + 1}",
                f"Exhaust flange nut {j + 1}, {side} (92210, M8 x 1.25)",
                en, "zinc_steel", CYL_FWD, 0.16 + 0.015 * j)

    # Heated oxygen (lambda) sensor in the collector boss (M12 x 1.25, 17 mm wrench hex).
    o2_pos = Vector((-0.058, 0.035, 0.232))
    o2_dir = Vector((-0.65, -0.25, 0.72)).normalized()
    o2_bolt = hw_lib.hex_bolt("o2_sensor_hex", 0.012, 0.016, flange=False, af=0.017)
    o2_body = geom.cylinder("o2_sensor_body", 0.0072, 0.032, segments=20, axis="Z", center=(0, 0, 0.024))
    o2 = geom.join([o2_bolt, o2_body], "o2_lambda_sensor")
    hw_lib.place(o2, o2_pos, tuple(o2_dir))
    add("oxygen_sensor", "Heated exhaust oxygen (lambda) sensor (21176, M12 x 1.25)",
        o2, "stainless_steel", o2_dir, 0.18)
    o2_w = hw_lib.washer("o2_crush_washer", 0.0124, 0.019, 0.0016)
    hw_lib.place(o2_w, o2_pos - o2_dir * 0.0016, tuple(o2_dir))
    add("oxygen_sensor_washer", "O2 sensor stainless crush washer", o2_w, "stainless_steel", o2_dir, 0.12)


def _muffler():
    """Underslung multi-chamber silencer (49070), brushed heat shield, rubber isolation grommets
    (92092 x 4) and M8 mounting bolts & locknuts (fiche E1140)."""
    start, end = Vector((-0.135, 0.090, 0.245)), Vector((-0.135, 0.480, 0.335))
    axis = (end - start).normalized()
    side = Vector((1, 0, 0))
    up = axis.cross(side).normalized()
    if up.z < 0:
        up = -up

    def section(t, w, h, c):
        centre = start + (end - start) * t
        hw, hh = w / 2, h / 2
        loop = [(hw, hh * (1 - c)), (hw * (1 - c), hh), (-hw * (1 - c), hh), (-hw, hh * (1 - c)),
                (-hw, -hh * (1 - c)), (-hw * (1 - c), -hh), (hw * (1 - c), -hh), (hw, -hh * (1 - c))]
        return [tuple(centre + side * x + up * y) for x, y in loop]

    asm = parts.register_assembly(
        SYSTEM, 9, "muffler", "Underslung silencer, heat shield & rubber-damped mounts assembly (fiche E1140)",
        pivot=tuple((start + end) / 2), explode_dir=(-1, 0.3, -0.3), explode_dist=0.30,
        spec="Multi-chamber stainless silencer (49070) on dual rubber-isolated M8 frame hangers")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 38)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    body = geom.loft("muffler_body", [section(0.00, 0.070, 0.080, 0.35), section(0.12, 0.092, 0.110, 0.40),
                                      section(0.80, 0.100, 0.122, 0.40), section(1.00, 0.092, 0.112, 0.45)])
    cap = geom.loft("muffler_cap", [section(1.00, 0.092, 0.112, 0.45), section(1.06, 0.080, 0.096, 0.50)])
    outlet = geom.cylinder_between("muffler_outlet", end + axis * 0.03, end + axis * 0.075, 0.019, segments=24)
    outlet_bore = geom.cylinder_between("muffler_out_bore", end + axis * 0.01, end + axis * 0.082, 0.016, segments=20)
    geom.boolean_difference(outlet, [outlet_bore])
    inlet = geom.cylinder_between("muffler_inlet", Vector((-0.115, 0.105, 0.240)), start + axis * 0.02,
                                  0.030, segments=24)
    hanger = geom.box("muffler_hanger", (0.036, 0.056, 0.046), center=(-0.138, 0.218, 0.334))
    geom.boolean_difference(hanger, [
        geom.cylinder("mh_b", 0.0095, 0.060, segments=18, axis="X", center=(-0.138, 0.218, 0.344))
    ])
    silencer = geom.join([
        geom.material(body, materials.get("caliper_black")),
        geom.material(cap, materials.get("muffler_steel")),
        geom.material(outlet, materials.get("muffler_cap")),
        geom.material(inlet, materials.get("heat_blued_steel")),
        geom.material(hanger, materials.get("satin_black_frame")),
    ], "muffler_49070")
    add("silencer_body", "Underslung multi-chamber silencer assembly (49070)", silencer, None, (-1, 0, -0.2), 0.06)

    # Compound-curved 3D stamped stainless heat-shield guard + 3 x M6 button-head Allen screws & insulating washers.
    def _shield_pt(t_val, phi):
        c_pt = start + (end - start) * t_val
        u = max(0.0, min(1.0, (t_val - 0.12) / 0.68))
        rx = (0.092 + 0.008 * u) * 0.5 + 0.0055
        rz = (0.110 + 0.012 * u) * 0.5 + 0.0055
        cp, sp_s = math.cos(phi), math.sin(phi)
        ox = rx * (abs(cp) ** 0.72)
        oz = rz * (1.0 if sp_s >= 0 else -1.0) * (abs(sp_s) ** 0.78)
        return c_pt - side * ox + up * oz

    s_cols, s_rows = 16, 12
    s_verts, s_faces = [], []
    for i in range(s_cols + 1):
        u = i / s_cols
        phi_lo = -0.78 + 0.22 * max(0.0, 0.22 - u) / 0.22
        phi_hi = 0.86 - 0.24 * max(0.0, u - 0.76) / 0.24
        for j in range(s_rows + 1):
            v = j / s_rows
            phi = phi_lo + (phi_hi - phi_lo) * v
            t_cur = 0.16 + 0.65 * u + 0.032 * (v - 0.5)
            s_verts.append(tuple(_shield_pt(t_cur, phi)))
    for i in range(s_cols):
        for j in range(s_rows):
            a = i * (s_rows + 1) + j
            s_faces.append((a, a + s_rows + 1, a + s_rows + 2, a + 1))
    shield_plate = geom.mesh_object("muffler_heat_shield", s_verts, s_faces)
    s_mod = shield_plate.modifiers.new("Thickness", "SOLIDIFY")
    s_mod.thickness = -0.0026
    geom.apply_modifiers(shield_plate)
    screw_mounts = [(_shield_pt(tf, 0.05), Vector((-1.0, 0.0, 0.05)).normalized()) for tf in (0.25, 0.50, 0.74)]
    geom.boolean_difference(shield_plate, [
        geom.cylinder_between(f"mhs_hole_{j}", pt + nrm * 0.012, pt - nrm * 0.012, 0.0032, segments=16)
        for j, (pt, nrm) in enumerate(screw_mounts)
    ])
    add("heat_shield", "Sculpted brushed stainless exhaust heat shield (55020)", shield_plate, "muffler_steel", (-1, 0, 0), 0.14)
    for j, (pt, nrm) in enumerate(screw_mounts):
        sp = pt + nrm * 0.0026
        iw = hw_lib.washer(f"mhs_wash_{j}", 0.0064, 0.014, 0.0015)
        hw_lib.place(iw, sp, tuple(nrm))
        add(f"shield_washer_{j + 1}", f"Heat-shield thermal washer {j + 1}", iw, "gasket_paper", tuple(nrm), 0.18)
        sb = hw_lib.button_bolt(f"mhs_bolt_{j}", 0.006, 0.014, flange=True)
        hw_lib.place(sb, sp + nrm * 0.0016, tuple(nrm))
        add(f"shield_screw_{j + 1}", f"Heat-shield button Allen screw {j + 1} (M6 x 1.0 x 14)",
            sb, "stainless_steel", tuple(nrm), 0.23, torque_nm=8)

    # Rubber-isolated hanger hardware (fiche E1140: 2 x 92092 grommets, 2 x 92200 washers, M8 bolt 130 & locknut 92210).
    h_pos = Vector((-0.138, 0.218, 0.344))
    for j, sgn in enumerate((-1, 1)):
        gm = hw_lib.bush(f"muff_grommet_{j}", 0.0085, 0.022, 0.010)
        hw_lib.place(gm, h_pos + Vector((sgn * 0.016, 0, 0)), (sgn, 0, 0))
        add(f"mount_grommet_{j + 1}", f"Silencer hanger rubber damper {j + 1} (92092)",
            gm, "rubber", (sgn, 0, 0), 0.10)
        mw = hw_lib.washer(f"muff_wash_{j}", 0.0084, 0.022, 0.002)
        hw_lib.place(mw, h_pos + Vector((sgn * 0.0265, 0, 0)), (sgn, 0, 0))
        add(f"mount_washer_{j + 1}", f"Silencer hanger washer {j + 1} (92200)",
            mw, "zinc_steel", (sgn, 0, 0), 0.15)
    m_bolt = hw_lib.hex_bolt("muffler_hanger_bolt_130", 0.008, 0.056, flange=True)
    hw_lib.place(m_bolt, h_pos + Vector((-0.029, 0, 0)), (-1, 0, 0))
    add("hanger_bolt", "Silencer hanger flange bolt (130, M8 x 1.25 x 56)", m_bolt, "zinc_steel", (-1, 0, 0), 0.22)
    m_nut = hw_lib.nut("muffler_hanger_nut_92210", 0.008, flange=True, lock=True)
    hw_lib.place(m_nut, h_pos + Vector((0.029, 0, 0)), (1, 0, 0))
    add("hanger_locknut", "Silencer hanger flange locknut (92210, M8 x 1.25)", m_nut, "zinc_steel", (1, 0, 0), 0.19)
