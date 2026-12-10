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


# ---------------------------------------------------------------- crankcase

def _crankcase():
    p_front_base = _yz(BLOCK_BASE, 0.062)
    p_rear_base = _yz(BLOCK_BASE, -0.062)
    # Side profile (Y, Z): upper and lower case halves with the oil pan.
    outline = [(0.105, 0.545), (0.125, 0.500), (0.130, 0.400), (0.100, 0.300),
               (0.050, 0.245), (-0.050, 0.215), (-0.170, 0.215), (-0.215, 0.255),
               (-0.235, 0.330), (-0.215, 0.430), (p_front_base.y, p_front_base.z),
               (p_rear_base.y, p_rear_base.z), (0.000, 0.535)]
    # The rear of the case is narrower on the left, where the front sprocket sits.
    rear_left = 0.072
    case = geom.prism("crankcase_main", outline, (CASE_RIGHT + rear_left) / 2, rear_left - CASE_RIGHT)
    front_outline = [(y, z) for y, z in outline if y < 0.03] + [(0.03, 0.22), (0.03, 0.52)]
    front_outline = geom.convex_hull([(y, z) for y, z in front_outline])
    left_front = geom.prism("crankcase_left_front", front_outline, (rear_left + CASE_LEFT) / 2,
                            CASE_LEFT - rear_left)
    pieces = []
    for p in (case, left_front):
        geom.bevel(p, 0.010, segments=3, angle_deg=40)
        geom.apply_modifiers(p)
        pieces.append(geom.material(p, _black()))
    # Oil pan ribs underneath (diagram E1434) and the front engine mount lugs.
    for k in range(4):
        rib = geom.box(f"oil_pan_rib_{k}", (0.006, 0.20, 0.010), center=(-0.06 + 0.04 * k, -0.11, 0.212))
        pieces.append(geom.material(rib, _black()))
    case = geom.join(pieces, "crankcase")
    geom.smooth(case, 35)
    parts.register(
        case, SYSTEM, 1, "crankcase", "Crankcase and oil pan", pivot=(0.0, *refs.CRANK),
        explode_dir=(0, 0, -1), explode_dist=0.25,
        spec=f"{refs.DATA['engine']['type']}, {refs.DATA['engine']['displacement_cc']} cc, "
             f"{refs.DATA['engine']['lubrication'].lower()}",
        assumed="Case outline below the lower cowl and the case widths",
    )


# ---------------------------------------------------------------- cylinder and head

def _rounded_rect(w, h, r, n=6):
    """Rounded rectangle outline, w wide (X) and h deep (Y), centred on the origin."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _cylinder_block():
    """Twin cylinder block, 2 x 83 mm bores, with cosmetic fins on the sides."""
    height = DECK - BLOCK_BASE
    w, h = 2 * PITCH + 0.040, 0.118
    block = geom.slab("cylinder_block", _rounded_rect(w, h, 0.018), height / 2, height)
    pieces = [geom.material(block, _black())]
    for k in range(4):
        z = 0.014 + k * (height - 0.02) / 3
        fin = geom.slab(f"cylinder_fin_{k}", _rounded_rect(w + 0.012, h + 0.012, 0.022), z, 0.004)
        pieces.append(geom.material(fin, _black()))
    block = geom.join(pieces, "cylinder_block")
    _on_cylinder(block, BLOCK_BASE)
    geom.smooth(block, 35)
    parts.register(block, SYSTEM, 2, "cylinder_block", "Cylinder block",
                   pivot=tuple(_yz(BLOCK_BASE + height / 2, 0)), explode_dir=tuple(CYL_AXIS),
                   explode_dist=0.18, bore_mm=refs.BORE * 1000, stroke_mm=refs.STROKE * 1000,
                   compression_ratio=refs.DATA["engine"]["compression_ratio"],
                   assumed="Cylinder pitch, block height and fins")


def _cylinder_head():
    """DOHC head with cosmetic fins, exhaust ports at the front and mounts for the frame."""
    height = HEAD_TOP - DECK
    w, h = 2 * PITCH + 0.060, HEAD_DEPTH
    head = geom.slab("cylinder_head", _rounded_rect(w, h, 0.016), height / 2, height)
    pieces = [geom.material(head, _black())]
    # Fins on the head sides, as seen in the side photo.
    for k in range(5):
        z = 0.012 + k * (height - 0.024) / 4
        fin = geom.slab(f"head_fin_{k}", _rounded_rect(w + 0.010, h + 0.010, 0.02), z, 0.0035)
        pieces.append(geom.material(fin, _black()))
    # Exhaust port spigots on the front face (local -Y is forwards).
    for s in (-1, 1):
        port = geom.cylinder(f"exhaust_port_{s}", 0.024, 0.020, segments=28, axis="Y",
                             center=(s * PITCH / 2, -h / 2 - 0.006, height * 0.40))
        pieces.append(geom.material(port, _black()))
        lug = geom.box(f"front_mount_lug_{s}", (0.022, 0.040, 0.030),
                       center=(s * (w / 2 - 0.010), -h / 2 - 0.012, height * 0.70))
        pieces.append(geom.material(lug, _black()))
    head = geom.join(pieces, "cylinder_head")
    _on_cylinder(head, DECK)
    geom.smooth(head, 35)
    parts.register(head, SYSTEM, 3, "cylinder_head", "Cylinder head",
                   pivot=tuple(_yz(DECK + height / 2, 0)), explode_dir=tuple(CYL_AXIS),
                   explode_dist=0.28, valves=refs.DATA["engine"]["valves"],
                   assumed="Head height, footprint and port positions")


def _head_cover():
    height = COVER_TOP - HEAD_TOP
    w, h = 2 * PITCH + 0.040, HEAD_DEPTH - 0.015
    cover = geom.slab("head_cover", _rounded_rect(w, h, 0.03), height / 2, height)
    geom.bevel(cover, 0.012, segments=4, angle_deg=40)
    geom.apply_modifiers(cover)
    pieces = [geom.material(cover, _black())]
    for k, (x, y) in enumerate(((-0.07, -0.04), (0.07, -0.04), (-0.07, 0.04), (0.07, 0.04))):
        bolt = geom.cylinder(f"head_cover_bolt_{k}", 0.006, 0.006, segments=6, axis="Z",
                             center=(x, y, height + 0.002))
        pieces.append(geom.material(bolt, materials.get("zinc_steel")))
    cover = geom.join(pieces, "head_cover")
    _on_cylinder(cover, HEAD_TOP)
    geom.smooth(cover, 35)
    parts.register(cover, SYSTEM, 4, "head_cover", "Cylinder head cover",
                   pivot=tuple(_yz(HEAD_TOP + height / 2, 0)), explode_dir=tuple(CYL_AXIS),
                   explode_dist=0.38, assumed="Shape and height")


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

    gasket = geom.prism(f"{prefix}_gasket", outer, gasket_x, 0.0009)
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
    dome = geom.material(_dome_x("clutch_dome", 0.090, 0.065, 0.032, x_dome, -1, (cy, cz)), _black())
    crank_dome = geom.material(_dome_x("crank_right_dome", 0.062, 0.044, 0.018, x_dome, -1, (cr_y, cr_z)), _black())
    # Vertical clutch-release shaft tower on top of the clutch dome (fiche E1431: holds 2x 92046 + 92049).
    rel_x, rel_y, rel_z = x_face - 0.022, cy - 0.012, cz + 0.088
    tower = geom.cylinder("clutch_release_tower", 0.0135, 0.040, segments=24, axis="Z",
                          center=(rel_x, rel_y, rel_z + 0.006))
    tower_bore = geom.cylinder("clutch_release_bore", 0.0092, 0.046, segments=20, axis="Z",
                               center=(rel_x, rel_y, rel_z + 0.008))
    geom.boolean_difference(tower, [tower_bore])
    pieces = [flange, dome, crank_dome, geom.material(tower, _black())]

    face_x = x_dome - 0.032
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


# ---------------------------------------------------------------- exhaust

def _headers():
    """Two headers from the ports, down the front and back under the engine into one pipe."""
    port_d = DECK + (HEAD_TOP - DECK) * 0.40
    pieces = []
    for k, s in enumerate((-1, 1)):
        port = _yz(port_d, HEAD_DEPTH / 2 + 0.016)
        x0 = s * PITCH / 2
        path = [(x0, port.y, port.z),
                (x0 * 1.05, port.y - 0.040, port.z - 0.030),
                (x0 * 1.00, -0.300 - 0.012 * k, 0.430),
                (x0 * 0.95, -0.312 - 0.012 * k, 0.310),
                (x0 * 0.80, -0.290 - 0.010 * k, 0.225),
                (x0 * 0.55, -0.235, 0.198),
                (x0 * 0.25, -0.150, 0.192),
                (0.0, -0.090, 0.195)]
        pieces.append(geom.tube(f"header_{s}", path, 0.0185, segments=20))
    # Single pipe (catalyst section) running back under the engine to the muffler.
    pieces.append(geom.tube("collector", [(0.0, -0.100, 0.195), (-0.010, -0.050, 0.197),
                                          (-0.030, 0.000, 0.205)], 0.026, segments=24))
    pieces.append(geom.tube("catalyst", [(-0.030, 0.000, 0.205), (-0.075, 0.060, 0.220),
                                         (-0.115, 0.105, 0.240)], 0.033, segments=28))
    for p in pieces:
        geom.smooth(p, 60)
        geom.material(p, materials.get("heat_blued_steel"))
    headers = geom.join(pieces, "exhaust_headers")
    parts.register(headers, SYSTEM, 8, "exhaust_headers", "Exhaust headers and collector",
                   pivot=(0.0, -0.300, 0.300), explode_dir=(0, -1, -0.4), explode_dist=0.25,
                   lowest_point_mm=185, assumed="Pipe diameter and the hidden run under the engine")


def _muffler():
    """Angular muffler box under the right side, outlet traced at Y 0.504, Z 0.347."""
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

    body = geom.loft("muffler_body", [section(0.00, 0.070, 0.080, 0.35), section(0.12, 0.092, 0.110, 0.40),
                                      section(0.80, 0.100, 0.122, 0.40), section(1.00, 0.092, 0.112, 0.45)])
    cap = geom.loft("muffler_cap", [section(1.00, 0.092, 0.112, 0.45), section(1.06, 0.080, 0.096, 0.50)])
    outlet = geom.cylinder_between("muffler_outlet", end + axis * 0.03, end + axis * 0.075, 0.020, segments=24)
    inlet = geom.cylinder_between("muffler_inlet", Vector((-0.115, 0.105, 0.240)), start + axis * 0.02,
                                  0.030, segments=24)
    # Hanger from the muffler's top up to the right pivot plate's lower edge (diagram E1140).
    bracket = geom.box("muffler_bracket", (0.006, 0.050, 0.050), center=(-0.140, 0.215, 0.335))
    pieces = [geom.material(body, materials.get("muffler_steel")),
              geom.material(cap, materials.get("muffler_cap")),
              geom.material(outlet, materials.get("muffler_cap")),
              geom.material(inlet, materials.get("heat_blued_steel")),
              geom.material(bracket, materials.get("black_anodised"))]
    muffler = geom.join(pieces, "muffler")
    geom.smooth(muffler, 40)
    parts.register(muffler, SYSTEM, 9, "muffler", "Muffler", pivot=tuple((start + end) / 2),
                   explode_dir=(-1, 0.3, -0.3), explode_dist=0.30,
                   assumed="Cross-section sizes and the mounting bracket")
