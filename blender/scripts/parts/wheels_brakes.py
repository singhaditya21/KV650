"""SYS-C wheels and brakes.

From the official spec sheet (references/dimensions.json):
  tyres 120/70ZR17 front and 160/60ZR17 rear; dual semi-floating 300 mm petal
  discs with dual-piston calipers at the front; a 250 mm petal disc with a
  single-piston caliper at the rear.
From the studio side photo (references/views.json):
  black six-spoke cast wheels, front calipers behind the fork legs, rear
  caliper near the top of the disc.
Assumed until a reference confirms them (marked in each part's metadata):
  rim widths 17 x MT3.50 front and 17 x MT4.50 rear, hub and axle sizes,
  disc offsets, hole patterns and caliper proportions.
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, hardware as hw_lib, materials, parts, refs

SYSTEM = "SYS-C"

FRONT_RIM_HALF_WIDTH = 3.50 * refs.INCH / 2   # assumed MT3.50
REAR_RIM_HALF_WIDTH = 4.50 * refs.INCH / 2    # assumed MT4.50
FRONT_DISC_OFFSET = 0.0665                    # disc centre plane from wheel centre
REAR_DISC_OFFSET = 0.0725                     # rear disc is on the right side (-X)
DISC_THICKNESS = 0.005
SPOKES = 6
# Spoke angles measured in the studio side photo: both wheels have spokes at
# 30, 90, 150 ... degrees (0 = rearwards, 90 = straight up).
FRONT_SPOKE_PHASE = math.radians(30.0)
REAR_SPOKE_PHASE = math.radians(30.0)


def build():
    _wheel("front")
    _tyre("front")
    _front_disc(-1)
    _front_disc(+1)
    _front_caliper(-1)
    _front_caliper(+1)
    _axle("front")
    _wheel("rear")
    _tyre("rear")
    _rear_disc()
    _rear_caliper()
    _axle("rear")


# ---------------------------------------------------------------- tyres

def _tyre_section(width, height, rim_half_width, bead_r):
    """Closed tyre cross-section as (radius, axial) points.

    The outer surface is a smooth spline from bead to bead: a round crown
    (motorcycle tyres are near-circular across the tread), widest point a
    little above mid-height, tucking into the rim flanges at the beads. The
    inner liner is the outer surface offset inwards, so the tyre is a solid.
    """
    hw = width / 2
    outer_r = bead_r + height
    # Crown arc that drops 20% of the section height by 90% of the half width.
    a_edge, drop = 0.9 * hw, 0.20 * height
    crown_radius = (a_edge ** 2 + drop ** 2) / (2 * drop)

    def crown(a):
        return outer_r - (crown_radius - math.sqrt(crown_radius ** 2 - a * a))

    left = [
        (-(rim_half_width - 0.004), bead_r + 0.002),
        (-(rim_half_width + 0.001), bead_r + 0.013),
        (-(rim_half_width + 0.007), bead_r + 0.024),
        (-hw * 0.97, bead_r + height * 0.40),
        (-hw, bead_r + height * 0.56),
        (-hw * 0.96, bead_r + height * 0.70),
    ]
    tread = [(a, crown(a)) for a in (-a_edge, -0.75 * hw, -0.58 * hw, -0.40 * hw, -0.22 * hw,
                                      -0.08 * hw, 0.0, 0.08 * hw, 0.22 * hw, 0.40 * hw,
                                      0.58 * hw, 0.75 * hw, a_edge)]
    right = [(-a, r) for a, r in reversed(left)]
    outer = geom.catmull_rom(left + tread + right, samples=5)

    # Offset inwards along the 2D normal: thicker under the tread. The liner is
    # never seen, so it uses every third outer point to save triangles.
    inner = []
    for i, (a, r) in list(enumerate(outer))[::3]:
        a0, r0 = outer[max(i - 1, 0)]
        a1, r1 = outer[min(i + 1, len(outer) - 1)]
        ta, tr = a1 - a0, r1 - r0
        length = math.hypot(ta, tr) or 1.0
        na, nr = tr / length, -ta / length   # points into the tyre
        thickness = 0.004 + 0.006 * max(0.0, (r - (bead_r + height * 0.5)) / (height * 0.5))
        inner.append((a + na * thickness, r + nr * thickness))
    # Sanity: at the crown the liner must sit below the tread surface.
    crown_outer = max(r for _, r in outer)
    crown_inner = max(r for _, r in inner)
    if crown_inner > crown_outer:
        raise RuntimeError("Tyre liner offset points the wrong way")

    loop = outer[1:-1] + list(reversed(inner[1:-1]))
    return [(r, a) for a, r in loop]


def _carve_tyre_tread(obj, width, height, bead_r):
    """Analytically sculpt 3D staggered sport-touring chevron water-evacuation grooves
    into the outer crown without altering the centreline contact radius or inner liner."""
    hw = width / 2.0
    r_threshold = bead_r + height * 0.70
    pitches = 16
    for v in obj.data.vertices:
        a = v.co.x
        r = math.hypot(v.co.y, v.co.z)
        if r < r_threshold:
            continue
        ax = abs(a) / max(hw, 1e-6)
        if ax < 0.065 or ax > 0.84:
            continue
        theta = math.atan2(v.co.z, v.co.y)
        phase = 0.0 if a >= 0.0 else 0.5
        # Swept-back sport-touring chevron groove + shorter mid-shoulder secondary sipe.
        u = ((theta - 0.36 * (ax ** 1.25)) * pitches / (2.0 * math.pi) + phase) % 1.0
        d_main = abs(u - 0.50)
        d_sipe = min(u, 1.0 - u)
        indent = 0.0
        if d_main < 0.085:
            profile = 0.5 * (1.0 + math.cos(math.pi * d_main / 0.085))
            span = math.sin(math.pi * min(1.0, max(0.0, (ax - 0.065) / 0.765)))
            indent = max(indent, 0.0040 * profile * (span ** 0.65))
        if 0.30 < ax < 0.80 and d_sipe < 0.058:
            profile2 = 0.5 * (1.0 + math.cos(math.pi * d_sipe / 0.058))
            span2 = math.sin(math.pi * (ax - 0.30) / 0.50)
            indent = max(indent, 0.0028 * profile2 * (span2 ** 0.7))
        if indent > 0.0:
            scale = (r - indent) / r
            v.co.y *= scale
            v.co.z *= scale
    obj.data.update()


def _tyre(end):
    width, height, bead_r, outer_r = refs.FRONT_TYRE if end == "front" else refs.REAR_TYRE
    rim_hw = FRONT_RIM_HALF_WIDTH if end == "front" else REAR_RIM_HALF_WIDTH
    centre = refs.FRONT_AXLE if end == "front" else refs.REAR_AXLE
    size = refs.DATA["chassis"][f"{end}_tyre"]
    tyre = geom.revolve(f"{end}_tyre", _tyre_section(width, height, rim_hw, bead_r),
                        segments=240, axis="X", closed_profile=True)
    _carve_tyre_tread(tyre, width, height, bead_r)
    geom.transform(tyre, location=centre)
    geom.smooth(tyre, 46)
    mat_name = "tyre_rubber" if end == "front" else "tyre_rubber_rear"
    parts.register(
        tyre, SYSTEM, 2 if end == "front" else 9, f"{end}_tyre", f"{end.title()} tyre",
        materials.get(mat_name), pivot=centre, explode_dir=(0, 0, 1), explode_dist=0.42,
        spec=size, outer_diameter_mm=round(outer_r * 2000, 1),
        note="3D sculpted staggered sport-touring chevron tread + vulcanized 100x sidewall spec band",
    )


# ---------------------------------------------------------------- wheels

def _rim_section(hw, bead_r):
    """Closed rim cross-section (radius, axial): flanges, bead seats, drop centre."""
    ft, fh = 0.0055, 0.0175          # flange thickness and height above the bead seat
    half = [
        (-(hw + ft), bead_r + fh - 0.003),      # flange lip, outside
        (-(hw + ft * 0.4), bead_r + fh),        # flange lip, top
        (-hw, bead_r + fh - 0.004),             # flange, tyre side
        (-hw, bead_r + 0.003),
        (-(hw - 0.003), bead_r),                # bead seat
        (-(hw - 0.014), bead_r - 0.0005),       # safety hump
        (-0.019, bead_r - 0.003),
        (-0.014, bead_r - 0.014),               # drop centre wall
    ]
    tyre_side = half + [(-a, r) for a, r in reversed(half)]
    under = [
        (hw + ft, bead_r + 0.002),
        (hw + 0.001, bead_r - 0.011),
        (0.019, bead_r - 0.0185),
        (-0.019, bead_r - 0.0185),
        (-(hw + 0.001), bead_r - 0.011),
        (-(hw + ft), bead_r + 0.002),
    ]
    return [(r, a) for a, r in tyre_side + under]


def _hub_section(end):
    """Closed hub cross-section (radius, axial), bored for a 20 mm axle."""
    bore = 0.0105
    if end == "front":
        # Disc mounting flanges on both sides.
        pts = [(bore, -0.066), (0.026, -0.066), (0.026, -0.064), (0.060, -0.064),
               (0.062, -0.062), (0.062, -0.056), (0.046, -0.052), (0.044, -0.040),
               (0.044, 0.040), (0.046, 0.052), (0.062, 0.056), (0.062, 0.062),
               (0.060, 0.064), (0.026, 0.064), (0.026, 0.066), (bore, 0.066)]
    else:
        # Disc flange on the right (-X); cush-drive drum for the sprocket on the left.
        pts = [(bore, -0.072), (0.026, -0.072), (0.026, -0.070), (0.058, -0.070),
               (0.060, -0.068), (0.060, -0.062), (0.046, -0.056), (0.044, 0.000),
               (0.074, 0.018), (0.078, 0.024), (0.078, 0.060), (0.074, 0.064),
               (0.030, 0.064), (0.030, 0.066), (bore, 0.066)]
    return pts


def _spoke(name, theta, r_hub, r_rim):
    """Tapered die-cast I-beam spoke with recessed flank lightening pockets along radial theta."""
    radial = Vector((0.0, math.cos(theta), math.sin(theta)))
    tangent = Vector((0.0, -math.sin(theta), math.cos(theta)))
    axial = Vector((1.0, 0.0, 0.0))
    stations = [
        (r_hub, 0.030, 0.036, 0.02),
        (r_hub + 0.024, 0.024, 0.030, 0.42),
        (r_hub + 0.060, 0.020, 0.025, 0.46),
        (r_rim - 0.036, 0.0175, 0.021, 0.42),
        (r_rim - 0.014, 0.0185, 0.0215, 0.14),
        (r_rim, 0.0195, 0.022, 0.02),
    ]
    sections = []
    for r, w, d, pocket in stations:
        c = 0.26
        hw, hd = w / 2, d / 2
        web = hd * (1.0 - pocket)
        profile = [
            (hw, -hd * (1 - c)), (hw, hd * (1 - c)), (hw * (1 - c), hd),
            (hw * 0.54, hd), (hw * 0.36, web), (-hw * 0.36, web), (-hw * 0.54, hd),
            (-hw * (1 - c), hd), (-hw, hd * (1 - c)), (-hw, -hd * (1 - c)), (-hw * (1 - c), -hd),
            (-hw * 0.54, -hd), (-hw * 0.36, -web), (hw * 0.36, -web), (hw * 0.54, -hd),
            (hw * (1 - c), -hd),
        ]
        sections.append([tuple(radial * r + tangent * t + axial * a) for t, a in profile])
    return geom.loft(name, sections)


def _wheel(end):
    front = end == "front"
    hw = FRONT_RIM_HALF_WIDTH if front else REAR_RIM_HALF_WIDTH
    bead_r = (refs.FRONT_TYRE if front else refs.REAR_TYRE)[2]
    centre = refs.FRONT_AXLE if front else refs.REAR_AXLE
    phase = FRONT_SPOKE_PHASE if front else REAR_SPOKE_PHASE
    black = materials.get("wheel_black")

    rim = geom.material(geom.revolve(f"{end}_rim", _rim_section(hw, bead_r), segments=144,
                                     axis="X", closed_profile=True), black)
    hub = geom.material(geom.revolve(f"{end}_hub", _hub_section(end), segments=64,
                                     axis="X", closed_profile=True), black)
    spokes = []
    for k in range(SPOKES):
        spoke = _spoke(f"{end}_spoke_{k}", phase + k * 2 * math.pi / SPOKES, 0.040, bead_r - 0.012)
        geom.bevel(spoke, 0.002, segments=2, angle_deg=20)
        geom.apply_modifiers(spoke)
        spokes.append(geom.material(spoke, black))

    wheel = geom.join([rim, hub] + spokes, f"{end}_wheel")
    geom.transform(wheel, location=centre)
    geom.smooth(wheel, 35)
    rim_size = "17 x MT3.50" if front else "17 x MT4.50"
    if front:
        _front_wheel_assembly(wheel, centre, bead_r, rim_size)
        return
    _rear_wheel_assembly(wheel, centre, bead_r, rim_size)


def _rear_wheel_assembly(wheel, centre, bead_r, rim_size):
    """Rear wheel & cush-drive hub assembly (fiche 312015):
    cast 6-spoke wheel, two 6204 wheel bearings + inner distance collar + right grease seal,
    4-lobe rubber cush-drive damper, rear sprocket coupling hub + 6205 bearing + sleeve +
    left grease seal + 5 x M10 sprocket studs & self-locking flange nuts, axle collars and valve."""
    asm = parts.register_assembly(
        SYSTEM, 8, "rear_wheel", "Rear wheel & cush-drive hub assembly", pivot=centre,
        spec=f"Cast aluminium, {SPOKES} spokes, {rim_size}; 6204 wheel bearings, 6205 sprocket carrier bearing")
    c = Vector(centre)
    n = 1
    parts.register_component(asm, n, "cast_wheel", "Cast rear wheel (rim, spokes and cush-drive hub)",
                             wheel, None, pivot=centre)

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 32)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=direction, explode_dist=dist, **meta)

    # Right & left 6204 wheel bearings (20 x 47 x 14 mm) + inner distance collar.
    for s, side in ((-1, "right"), (1, "left")):
        brg = hw_lib.ball_bearing(f"rear_bearing_{side}", 0.020, 0.047, 0.014, balls=9)
        hw_lib.place(brg, c + Vector((s * 0.052, 0, 0)), (s, 0, 0))
        add(f"bearing_6204_{side}", f"Wheel bearing 6204, {side} (20 x 47 x 14 mm)",
            brg, "bearing_steel", (s, 0, 0), 0.11, spec="JIS 6204 deep-groove ball bearing")

    spacer = hw_lib.bush("rear_distance_collar", 0.020, 0.027, 0.104)
    hw_lib.place(spacer, c + Vector((-0.052, 0, 0)), (1, 0, 0))
    add("distance_collar", "Inner hub bearing distance collar", spacer, "zinc_steel", (-1, 0, 0), 0.27)

    r_seal = hw_lib.oil_seal("rear_grease_seal_r", 0.028, 0.047, 0.007)
    hw_lib.place(r_seal, c + Vector((-0.067, 0, 0)), (-1, 0, 0))
    add("grease_seal_right", "Right hub grease seal (28 x 47 x 7 mm)", r_seal, "rubber", (-1, 0, 0), 0.17)

    r_col = hw_lib.bush("rear_axle_collar_r", 0.020, 0.032, 0.030)
    hw_lib.place(r_col, c + Vector((-0.074, 0, 0)), (-1, 0, 0))
    add("axle_collar_right", "Right rear axle spacer collar", r_col, "zinc_steel", (-1, 0, 0), 0.24)

    # 4-pocket polyurethane cush-drive damper spiders inside left hub (92161).
    dampers = []
    for k in range(4):
        ang = math.radians(45.0 + 90.0 * k)
        vane = geom.revolve(f"cush_vane_{k}", [(0.032, 0.0), (0.064, 0.0), (0.064, 0.020), (0.032, 0.020)],
                            segments=10, axis="X", angle=math.radians(52.0),
                            start=ang - math.radians(26.0), closed_profile=True)
        geom.bevel(vane, 0.002, segments=2)
        geom.apply_modifiers(vane)
        dampers.append(vane)
    cush = geom.join(dampers, "rear_cush_damper")
    geom.transform(cush, location=tuple(c + Vector((0.056, 0, 0))))
    add("cush_drive_damper", "Rubber cush-drive hub shock damper (92161)", cush, "rubber", (1, 0, 0), 0.15)

    # Rear sprocket coupling carrier (42033) + 6205 bearing (25 x 52 x 15 mm) + stepped sleeve + seal.
    carrier = hw_lib._revolve("sprocket_coupling", [
        (0.026, 0.0), (0.068, 0.0), (0.068, 0.010), (0.058, 0.018),
        (0.058, 0.026), (0.034, 0.026), (0.026, 0.020),
    ], segments=44)
    stud_r = 0.052
    c_holes = []
    for b in range(5):
        tb = 2 * math.pi * b / 5
        c_holes.append(geom.cylinder(f"sc_sh_{b}", 0.0048, 0.030, segments=16, axis="Z",
                                     center=(stud_r * math.cos(tb), stud_r * math.sin(tb), 0.018)))
    geom.boolean_difference(carrier, c_holes)
    hw_lib.place(carrier, c + Vector((0.062, 0, 0)), (1, 0, 0))
    add("sprocket_coupling", "Rear sprocket coupling carrier (42033)", carrier, "cast_aluminium", (1, 0, 0), 0.22)

    brg_6205 = hw_lib.ball_bearing("coupling_bearing_6205", 0.025, 0.052, 0.015, balls=10)
    hw_lib.place(brg_6205, c + Vector((0.068, 0, 0)), (1, 0, 0))
    add("coupling_bearing_6205", "Sprocket carrier ball bearing 6205 (25 x 52 x 15 mm)",
        brg_6205, "bearing_steel", (1, 0, 0), 0.29)

    c_sleeve = hw_lib.bush("coupling_inner_sleeve", 0.020, 0.025, 0.024)
    hw_lib.place(c_sleeve, c + Vector((0.064, 0, 0)), (1, 0, 0))
    add("coupling_sleeve", "Sprocket carrier inner sleeve collar", c_sleeve, "zinc_steel", (1, 0, 0), 0.26)

    l_seal = hw_lib.oil_seal("coupling_grease_seal", 0.035, 0.052, 0.007)
    hw_lib.place(l_seal, c + Vector((0.084, 0, 0)), (1, 0, 0))
    add("coupling_grease_seal", "Left carrier grease seal (35 x 52 x 7 mm)", l_seal, "rubber", (1, 0, 0), 0.34)

    l_col = hw_lib.bush("rear_axle_collar_l", 0.020, 0.035, 0.020)
    hw_lib.place(l_col, c + Vector((0.091, 0, 0)), (1, 0, 0))
    add("axle_collar_left", "Left rear axle spacer collar", l_col, "zinc_steel", (1, 0, 0), 0.39)

    # 5 x M10 x 1.25 sprocket mounting studs and self-locking flange nuts (fiche 92153 / 92210).
    for b in range(5):
        tb = 2 * math.pi * b / 5
        radial = Vector((0.0, math.cos(tb), math.sin(tb)))
        st = hw_lib.stud(f"sprocket_stud_{b}", 0.010, 0.032, bottom_thread=0.013, top_thread=0.016)
        hw_lib.place(st, c + Vector((0.080, 0, 0)) + radial * stud_r, (1, 0, 0))
        add(f"sprocket_stud_{b + 1}", f"Sprocket carrier stud {b + 1} (M10 x 1.25 x 32)",
            st, "black_oxide", (1, 0, 0), 0.32 + 0.008 * b)
        fn = hw_lib.nut(f"sprocket_nut_{b}", 0.010, flange=True, lock=True)
        hw_lib.place(fn, c + Vector((0.087, 0, 0)) + radial * stud_r, (1, 0, 0))
        add(f"sprocket_locknut_{b + 1}", f"Sprocket flange locknut {b + 1} (M10 x 1.25)",
            fn, "zinc_steel", (1, 0, 0), 0.44 + 0.008 * b)

    t = REAR_SPOKE_PHASE + math.pi / SPOKES
    radial = Vector((0.0, math.cos(t), math.sin(t)))
    valve = geom.join([
        geom.material(geom.cylinder_between("r_valve_body", c + radial * (bead_r - 0.030), c + radial * (bead_r - 0.008),
                                            0.0045, segments=16), materials.get("rubber")),
        geom.material(geom.cylinder_between("r_valve_cap", c + radial * (bead_r - 0.042), c + radial * (bead_r - 0.030),
                                            0.0040, segments=16), materials.get("black_anodised"))], "rear_valve")
    add("valve", "Tubeless tyre valve and cap", valve, None, tuple(-radial), 0.09)


def _front_wheel_assembly(wheel, centre, bead_r, rim_size):
    """Front wheel as its parts (fiche 312014): the casting, two 6004 bearings with a
    distance collar between them, grease seals, the axle collars that space it in the
    fork, and the valve. They come off along the axle."""
    asm = parts.register_assembly(
        SYSTEM, 1, "front_wheel", "Front wheel assembly", pivot=centre,
        spec=f"Cast aluminium, {SPOKES} spokes, {rim_size}; 6004 bearings",
        assumed="Rim width and hub dimensions")
    c = Vector(centre)
    n = 1
    parts.register_component(asm, n, "cast_wheel", "Cast wheel (rim, spokes and hub)", wheel, None, pivot=centre)

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        parts.register_component(asm, n, slug, title, obj, materials.get(mat),
                                 explode_dir=direction, explode_dist=dist, **meta)

    for s, side in ((-1, "right"), (1, "left")):
        bearing = hw_lib.ball_bearing(f"wheel_bearing_{side}", 0.020, 0.042, 0.012, balls=9)
        hw_lib.place(bearing, c + Vector((s * 0.048, 0, 0)), (s, 0, 0))
        geom.smooth(bearing, 32)
        add(f"bearing_{side}", f"Wheel bearing 6004, {side}", bearing, "bearing_steel", (s, 0, 0), 0.10,
            spec="JIS 6004 deep-groove ball bearing, 20 x 42 x 12 mm")
        seal = hw_lib.oil_seal(f"grease_seal_{side}", 0.026, 0.044, 0.005)
        hw_lib.place(seal, c + Vector((s * 0.061, 0, 0)), (s, 0, 0))
        geom.smooth(seal, 32)
        add(f"grease_seal_{side}", f"Radial grease seal, {side}", seal, "rubber", (s, 0, 0), 0.16,
            spec="26 x 44 x 5 mm double-lip seal")
        collar = hw_lib.bush(f"axle_collar_{side}", 0.020, 0.030, 0.024)
        hw_lib.place(collar, c + Vector((s * 0.066, 0, 0)), (s, 0, 0))
        geom.smooth(collar, 32)
        add(f"axle_collar_{side}", f"Axle distance collar, {side}", collar, "zinc_steel", (s, 0, 0), 0.23)
    spacer = hw_lib.bush("distance_collar", 0.020, 0.026, 0.096)
    hw_lib.place(spacer, c + Vector((-0.048, 0, 0)), (1, 0, 0))
    geom.smooth(spacer, 32)
    add("distance_collar", "Inner bearing distance collar", spacer, "zinc_steel", (-1, 0, 0), 0.31)
    # Rubber snap-in valve through the rim, between two spokes.
    t = FRONT_SPOKE_PHASE + math.pi / SPOKES
    radial = Vector((0.0, math.cos(t), math.sin(t)))
    valve = geom.join([
        geom.material(geom.cylinder_between("valve_body", c + radial * (bead_r - 0.030), c + radial * (bead_r - 0.008),
                                            0.0045, segments=16), materials.get("rubber")),
        geom.material(geom.cylinder_between("valve_cap", c + radial * (bead_r - 0.042), c + radial * (bead_r - 0.030),
                                            0.0040, segments=16), materials.get("black_anodised"))], "valve")
    n += 1
    parts.register_component(asm, n, "valve", "Tyre valve and cap", valve, None,
                             explode_dir=tuple(-radial), explode_dist=0.08)


def _axle(end):
    front = end == "front"
    centre = refs.FRONT_AXLE if front else refs.REAR_AXLE
    c = Vector(centre)
    steel = materials.get("zinc_steel")
    if front:
        # Fiche 312014: hollow 20 mm chromoly front axle entering from the right fork leg,
        # secured by a flanged M18 x 1.5 axle bolt on the left.
        asm = parts.register_assembly(
            SYSTEM, 7, "front_axle", "Front axle assembly", pivot=centre,
            explode_dir=(-1, 0, 0), explode_dist=0.36,
            spec="Hollow 20 mm chromoly shaft with M18 x 1.5 axle bolt")
        profile = [(0.0065, -0.124), (0.0155, -0.124), (0.0155, -0.112), (0.0099, -0.112),
                   (0.0099, 0.106), (0.0065, 0.106)]
        shaft = geom.revolve("front_axle_shaft", profile, 48, "X", closed_profile=True)
        geom.transform(shaft, location=centre)
        geom.smooth(shaft, 35)
        parts.register_component(asm, 1, "axle_shaft", "Hollow front axle shaft (20 mm)",
                                 shaft, steel, pivot=centre, explode_dir=(-1, 0, 0), explode_dist=0.18)
        bolt = hw_lib.hex_bolt("front_axle_bolt", 0.016, 0.028, flange=True, af=0.022)
        hw_lib.place(bolt, c + Vector((0.112, 0, 0)), (1, 0, 0))
        geom.smooth(bolt, 32)
        parts.register_component(asm, 2, "axle_bolt", "Front axle bolt (M16 x 1.5, 22 mm hex)",
                                 bolt, steel, explode_dir=(1, 0, 0), explode_dist=0.16)
        return

    # Fiche 312015: 20 mm rear axle entering from the left, with washer, M18 x 1.5 castle nut
    # (108 N.m per owner's manual) and 4 x 36 mm split cotter pin on the right.
    asm = parts.register_assembly(
        SYSTEM, 12, "rear_axle", "Rear axle assembly", pivot=centre,
        explode_dir=(1, 0, 0), explode_dist=0.38,
        spec="20 mm steel rear axle, M18 x 1.5 castle nut (108 N·m) and split cotter pin")
    shaft_body = geom.revolve("rear_axle_body", [
        (0.0, -0.126), (0.0099, -0.126), (0.0099, 0.137), (0.0, 0.137)
    ], 40, "X")
    geom.transform(shaft_body, location=centre)
    left_head = hw_lib.hex_bolt("rear_axle_head", 0.018, 0.0, flange=True, af=0.027)
    hw_lib.place(left_head, c + Vector((0.137, 0, 0)), (1, 0, 0))
    right_threads = hw_lib.threaded_shank("rear_axle_threads", 0.018, 0.032, pitch=0.0015,
                                          thread_length=0.028, segments=22)
    hw_lib.place(right_threads, c + Vector((-0.126, 0, 0)), (1, 0, 0))
    pin_hole = geom.cylinder("rear_axle_pin_hole", 0.0020, 0.030, segments=14, axis="Z",
                             center=tuple(c + Vector((-0.150, 0, 0))))
    geom.boolean_difference(right_threads, [pin_hole])
    shaft = geom.join([shaft_body, left_head, right_threads], "rear_axle_shaft")
    geom.smooth(shaft, 34)
    parts.register_component(asm, 1, "axle_shaft", "Rear axle shaft (20 mm, M18 x 1.5 thread)",
                             shaft, steel, pivot=centre, explode_dir=(1, 0, 0), explode_dist=0.20)

    w_left = hw_lib.washer("rear_axle_washer_l", 0.0204, 0.034, 0.0025)
    hw_lib.place(w_left, c + Vector((0.1345, 0, 0)), (1, 0, 0))
    geom.smooth(w_left, 32)
    parts.register_component(asm, 2, "washer_left", "Left axle washer", w_left, steel,
                             explode_dir=(1, 0, 0), explode_dist=0.11)

    w_right = hw_lib.washer("rear_axle_washer_r", 0.0184, 0.034, 0.0030)
    hw_lib.place(w_right, c + Vector((-0.1375, 0, 0)), (-1, 0, 0))
    geom.smooth(w_right, 32)
    parts.register_component(asm, 3, "washer_right", "Right axle nut washer", w_right, steel,
                             explode_dir=(-1, 0, 0), explode_dist=0.10)

    cnut = hw_lib.nut("rear_axle_castle_nut", 0.018, height=0.016, castle=True, af=0.027)
    hw_lib.place(cnut, c + Vector((-0.1375, 0, 0)), (-1, 0, 0))
    geom.smooth(cnut, 32)
    parts.register_component(asm, 4, "castle_nut", "Rear axle castle nut (M18 x 1.5, 27 mm AF, 108 N·m)",
                             cnut, steel, explode_dir=(-1, 0, 0), explode_dist=0.18)

    pin = hw_lib.cotter_pin("rear_axle_cotter", 0.0034, 0.032)
    hw_lib.place(pin, c + Vector((-0.150, 0, 0.014)), (0, 0, 1))
    geom.smooth(pin, 32)
    parts.register_component(asm, 5, "cotter_pin", "Axle nut split cotter pin (3.4 x 32 mm)",
                             pin, materials.get("stainless_steel"), explode_dir=(0, 0, 1), explode_dist=0.12)


# ---------------------------------------------------------------- discs

def _plate(name, r_in, r_out, x_centre, thickness, segments, rings=4):
    """Flat ring in the YZ plane whose inner and outer radii vary with angle.

    r_in, r_out: functions of the angle (radians) returning a radius.
    """
    verts, faces = [], []
    xs = (x_centre + thickness / 2, x_centre - thickness / 2)
    for x in xs:
        for k in range(rings + 1):
            for i in range(segments):
                t = 2 * math.pi * i / segments
                r = r_in(t) + (r_out(t) - r_in(t)) * k / rings
                verts.append((x, r * math.cos(t), r * math.sin(t)))

    def idx(side, k, i):
        return side * (rings + 1) * segments + k * segments + (i % segments)

    for side in (0, 1):
        for k in range(rings):
            for i in range(segments):
                quad = (idx(side, k, i), idx(side, k, i + 1), idx(side, k + 1, i + 1), idx(side, k + 1, i))
                faces.append(quad if side == 0 else tuple(reversed(quad)))
    for k in (0, rings):
        for i in range(segments):
            faces.append((idx(0, k, i), idx(1, k, i), idx(1, k, i + 1), idx(0, k, i + 1)))
    return geom.mesh_object(name, verts, faces)


def _petal(r_tip, depth, count):
    """Wavy 'petal' outer edge: rounded lobes with sharper valleys."""
    def r(t):
        lobe = math.sqrt(0.5 + 0.5 * math.cos(count * t))
        return r_tip - depth * (1.0 - lobe)
    return r


def _hole_cutters(prefix, x, positions, thickness):
    cutters = []
    for n, (r, t, d) in enumerate(positions):
        cutters.append(geom.cylinder(f"{prefix}_hole_{n}", d / 2, thickness + 0.004, segments=12,
                                     center=(x, r * math.cos(t), r * math.sin(t))))
    return cutters


def _front_disc(side):
    """300 mm semi-floating petal disc: steel rotor, black carrier, 10 floating buttons."""
    name = "front_disc_" + ("right" if side < 0 else "left")
    x = side * FRONT_DISC_OFFSET
    petals, buttons, bolts = 24, 10, 5

    def tabs(t):
        # Rotor inner edge with inward tabs that hold the floating buttons.
        phase = (t * buttons / (2 * math.pi)) % 1.0
        bump = max(0.0, math.cos((phase - 0.5) * 2 * math.pi * 2.2)) if abs(phase - 0.5) < 0.23 else 0.0
        return 0.111 - 0.012 * bump

    rotor = _plate(f"{name}_rotor", tabs, _petal(0.150, 0.0045, petals),
                   x, DISC_THICKNESS, segments=petals * 12, rings=5)
    # Four holes per petal in a diagonal row, shrinking towards the rim (as in the photos).
    holes = []
    for p in range(petals):
        t0 = 2 * math.pi * p / petals + math.radians(1.5)
        holes += [(0.1165, t0, 0.0062), (0.1255, t0 + math.radians(2.6), 0.0062),
                  (0.1345, t0 + math.radians(5.2), 0.0056), (0.1430, t0 + math.radians(7.8), 0.0046)]
    geom.boolean_difference(rotor, _hole_cutters(name, x, holes, DISC_THICKNESS))
    geom.material(rotor, materials.get("disc_steel"))

    def carrier_out(t):
        phase = (t * buttons / (2 * math.pi)) % 1.0
        lug = max(0.0, math.cos((phase - 0.5) * 2 * math.pi * 2.0)) if abs(phase - 0.5) < 0.25 else 0.0
        return 0.090 + 0.017 * lug

    carrier = _plate(f"{name}_carrier", lambda t: 0.034, carrier_out, x, 0.0045,
                     segments=buttons * 12, rings=4)
    windows = []
    for b in range(bolts):
        t = 2 * math.pi * (b + 0.5) / bolts
        w = geom.cylinder(f"{name}_window_{b}", 0.011, 0.012, segments=20,
                          center=(x, 0.071 * math.cos(t), 0.071 * math.sin(t)))
        # Stretch each window along the tangent into a kidney-like slot.
        geom.transform(w, location=(-x, -0.071 * math.cos(t), -0.071 * math.sin(t)))
        w.data.transform(_stretch_tangential(t, 1.9))
        geom.transform(w, location=(x, 0.071 * math.cos(t), 0.071 * math.sin(t)))
        windows.append(w)
        # Also drill the 8.4 mm M8 disc-bolt clearance holes in the carrier at r = 50 mm.
        tb = 2 * math.pi * b / bolts
        windows.append(geom.cylinder(f"{name}_bolt_hole_{b}", 0.0042, 0.014, segments=16,
                                     center=(x, 0.050 * math.cos(tb), 0.050 * math.sin(tb))))
    geom.boolean_difference(carrier, windows)
    geom.material(carrier, materials.get("black_anodised"))

    label = "right" if side < 0 else "left"
    asm = parts.register_assembly(
        SYSTEM, 3 if side < 0 else 4, name, f"Front brake disc assembly, {label}",
        pivot=refs.FRONT_AXLE, explode_dir=(side, 0, 0), explode_dist=0.16,
        spec="300 mm semi-floating petal disc: steel rotor on an aluminium carrier, 10 floating buttons",
        assumed="Hole pattern, carrier shape, 5 mm thickness")
    centre = Vector(refs.FRONT_AXLE)
    for o in (rotor, carrier):
        geom.transform(o, location=refs.FRONT_AXLE)
        geom.smooth(o, 30)
    parts.register_component(asm, 1, "rotor", "Rotor (petal, stainless steel)", rotor, None, pivot=refs.FRONT_AXLE,
                             explode_dir=(side, 0, 0), explode_dist=0.05)
    parts.register_component(asm, 2, "carrier", "Carrier", carrier, None, pivot=refs.FRONT_AXLE,
                             explode_dir=(side, 0, 0), explode_dist=0.13)
    n = 2
    for b in range(buttons):
        t = 2 * math.pi * (b + 0.5) / buttons
        radial = Vector((0, math.cos(t), math.sin(t)))
        # Hollow flanged semi-floating bobbin button with wave-washer groove.
        btn = geom.revolve(f"{name}_button_{b}", [
            (0.0034, -0.0042), (0.0068, -0.0042), (0.0068, -0.0028),
            (0.0052, -0.0028), (0.0052, 0.0028), (0.0070, 0.0028),
            (0.0070, 0.0042), (0.0034, 0.0042),
        ], segments=24, axis="X", closed_profile=True)
        geom.transform(btn, location=tuple(centre + Vector((x, 0, 0)) + radial * 0.1035))
        geom.smooth(btn, 32)
        n += 1
        parts.register_component(asm, n, f"button_{b + 1:02d}", f"Floating rotor bobbin {b + 1}", btn,
                                 materials.get("polished_aluminium"),
                                 explode_dir=tuple(Vector((side * 0.6, 0, 0)) + radial), explode_dist=0.07)
    for b in range(bolts):
        t = 2 * math.pi * b / bolts
        radial = Vector((0, math.cos(t), math.sin(t)))
        bolt = hw_lib.socket_bolt(f"{name}_bolt_{b}", 0.008, 0.022)
        hw_lib.place(bolt, centre + Vector((x + side * 0.00225, 0, 0)) + radial * 0.050, (side, 0, 0))
        geom.smooth(bolt, 32)
        n += 1
        parts.register_component(asm, n, f"disc_bolt_{b + 1}", f"Disc mounting bolt {b + 1} (M8 x 1.25 x 22 Allen)",
                                 bolt, materials.get("zinc_steel"), explode_dir=(side, 0, 0), explode_dist=0.22)

    # Right front wheel carries the slotted Bosch 9.1MB ABS encoder tone ring (fiche 312018).
    if side < 0:
        tone = _abs_tone_ring("front_abs_ring", x + side * 0.0038, 0.043, 0.068, slots=48)
        geom.transform(tone, location=refs.FRONT_AXLE)
        geom.smooth(tone, 30)
        n += 1
        parts.register_component(asm, n, "abs_tone_ring", "Front Bosch ABS slotted encoder ring (48 windows)",
                                 tone, materials.get("stainless_steel"), pivot=refs.FRONT_AXLE,
                                 explode_dir=(side, 0, 0), explode_dist=0.17)
        for b in range(3):
            tb = 2 * math.pi * (b + 0.25) / 3
            radial = Vector((0, math.cos(tb), math.sin(tb)))
            ab = hw_lib.button_bolt(f"front_abs_bolt_{b}", 0.005, 0.012, flange=True)
            hw_lib.place(ab, centre + Vector((x + side * 0.0048, 0, 0)) + radial * 0.047, (side, 0, 0))
            geom.smooth(ab, 32)
            n += 1
            parts.register_component(asm, n, f"abs_ring_bolt_{b + 1}",
                                     f"ABS tone ring screw {b + 1} (M5 x 0.8 x 12 button Allen)",
                                     ab, materials.get("zinc_steel"), explode_dir=(side, 0, 0), explode_dist=0.26)


def _abs_tone_ring(name, x_centre, r_in, r_out, slots=48):
    """Stamped stainless Bosch ABS wheel-speed encoder ring with radial sensor windows."""
    ring = _plate(name, lambda t: r_in, lambda t: r_out, x_centre, 0.0018, segments=slots * 3, rings=3)
    cutters = []
    r_mid = 0.5 * (r_in + 0.006 + r_out - 0.003)
    slot_h = (r_out - r_in) * 0.48
    for k in range(slots):
        tk = 2 * math.pi * k / slots
        win = geom.box(f"{name}_win_{k}", (0.006, 0.0022, slot_h))
        geom.transform(win, location=(0, 0, r_mid))
        win.data.transform(Matrix.Rotation(tk - math.pi / 2, 4, "X"))
        geom.transform(win, location=(x_centre, 0, 0))
        cutters.append(win)
    return geom.boolean_difference(ring, cutters)


def _stretch_tangential(t, factor):
    """Matrix that scales along the tangent direction at angle t in the YZ plane."""
    from mathutils import Matrix
    tangent = Vector((0.0, -math.sin(t), math.cos(t)))
    m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3):
            m[i][j] += (factor - 1.0) * tangent[i] * tangent[j]
    return m


def _rear_disc():
    """250 mm petal rear brake disc & Bosch ABS encoder ring assembly (fiche 312018 / 312019)."""
    name = "rear_disc"
    x = -REAR_DISC_OFFSET
    petals = 20
    outer_ring = _plate(f"{name}_track", lambda t: 0.080, _petal(0.125, 0.004, petals), x, DISC_THICKNESS,
                        segments=petals * 12, rings=4)
    track_holes = []
    for p in range(petals):
        t0 = 2 * math.pi * p / petals
        track_holes += [(0.1020, t0, 0.0062), (0.1140, t0 + math.radians(4.5), 0.0055)]
    geom.boolean_difference(outer_ring, _hole_cutters(f"{name}_tr", x, track_holes, DISC_THICKNESS))
    geom.material(outer_ring, materials.get("disc_steel"))

    inner_hub = _plate(f"{name}_hub_spider", lambda t: 0.034, lambda t: 0.0815, x, DISC_THICKNESS * 0.94,
                       segments=80, rings=3)
    hub_holes = [(0.0645, 2 * math.pi * (k + 0.5) / 8, 0.0145) for k in range(8)]
    hub_holes += [(0.050, 2 * math.pi * b / 5, 0.0085) for b in range(5)]
    geom.boolean_difference(inner_hub, _hole_cutters(f"{name}_hb", x, hub_holes, DISC_THICKNESS))
    geom.material(inner_hub, materials.get("black_anodised"))

    disc = geom.join([outer_ring, inner_hub], f"{name}_rotor")
    geom.transform(disc, location=refs.REAR_AXLE)
    geom.smooth(disc, 30)

    centre = Vector(refs.REAR_AXLE)
    asm = parts.register_assembly(
        SYSTEM, 10, name, "Rear brake disc & ABS encoder assembly", pivot=refs.REAR_AXLE,
        explode_dir=(-1, 0, 0), explode_dist=0.18,
        spec="250 mm two-tone stainless petal rotor, 48-slot Bosch ABS tone ring and 5 x M8 Allen bolts")
    parts.register_component(asm, 1, "rotor", "Rear petal brake rotor (250 x 5 mm stainless w/ black inner hub)",
                             disc, None, pivot=refs.REAR_AXLE,
                             explode_dir=(-1, 0, 0), explode_dist=0.06)

    tone = _abs_tone_ring("rear_abs_ring", x - 0.0038, 0.041, 0.064, slots=48)
    geom.transform(tone, location=refs.REAR_AXLE)
    geom.smooth(tone, 30)
    parts.register_component(asm, 2, "abs_tone_ring", "Rear Bosch ABS slotted encoder ring (48 windows)",
                             tone, materials.get("stainless_steel"), pivot=refs.REAR_AXLE,
                             explode_dir=(-1, 0, 0), explode_dist=0.13)
    n = 2
    for b in range(5):
        tb = 2 * math.pi * b / 5
        radial = Vector((0, math.cos(tb), math.sin(tb)))
        bolt = hw_lib.socket_bolt(f"rear_disc_bolt_{b}", 0.008, 0.022)
        hw_lib.place(bolt, centre + Vector((x - 0.0025, 0, 0)) + radial * 0.050, (-1, 0, 0))
        geom.smooth(bolt, 32)
        n += 1
        parts.register_component(asm, n, f"disc_bolt_{b + 1}", f"Rear disc bolt {b + 1} (M8 x 1.25 x 22 Allen)",
                                 bolt, materials.get("zinc_steel"), explode_dir=(-1, 0, 0), explode_dist=0.20)
    for b in range(3):
        tb = 2 * math.pi * (b + 0.15) / 3
        radial = Vector((0, math.cos(tb), math.sin(tb)))
        ab = hw_lib.button_bolt(f"rear_abs_bolt_{b}", 0.005, 0.012, flange=True)
        hw_lib.place(ab, centre + Vector((x - 0.0048, 0, 0)) + radial * 0.045, (-1, 0, 0))
        geom.smooth(ab, 32)
        n += 1
        parts.register_component(asm, n, f"abs_ring_bolt_{b + 1}",
                                 f"Rear ABS ring screw {b + 1} (M5 x 0.8 x 12 button Allen)",
                                 ab, materials.get("zinc_steel"), explode_dir=(-1, 0, 0), explode_dist=0.25)


# ---------------------------------------------------------------- calipers

def _caliper_body(name, x_disc, side, angle_deg, span_deg, r_in, r_out, s_in, s_out, pistons,
                  piston_r, with_hardware=True):
    """Caliper wrapped around the disc edge at angle_deg (0 = rearwards, 90 = up).

    s is measured outboard from the disc plane: s_in < 0 is the inboard half,
    s_out > 0 the outboard half that carries the pistons.
    """
    a_in, a_out = x_disc + side * s_in, x_disc + side * s_out
    lo, hi = sorted((a_in, a_out))
    body = geom.revolve(f"{name}_body", [(r_in, lo), (r_out, lo), (r_out, hi), (r_in, hi)],
                        segments=18, axis="X", angle=math.radians(span_deg),
                        start=math.radians(angle_deg - span_deg / 2), closed_profile=True)
    geom.bevel(body, 0.006, segments=3, angle_deg=30)
    geom.apply_modifiers(body)
    pieces = [geom.material(body, materials.get("caliper_black"))]

    r_mid = (r_in + r_out) / 2
    offsets = [0.0] if pistons == 1 else [-span_deg * 0.22, span_deg * 0.22]
    bulge_x = x_disc + side * (s_out + 0.006)   # just proud of the outboard face
    for k, off in enumerate(offsets):
        t = math.radians(angle_deg + off)
        bulge = geom.cylinder(f"{name}_piston_housing_{k}", piston_r, 0.016, segments=32,
                              center=(bulge_x, r_mid * math.cos(t), r_mid * math.sin(t)))
        geom.bevel(bulge, 0.004, segments=3, angle_deg=30)
        geom.apply_modifiers(bulge)
        pieces.append(geom.material(bulge, materials.get("caliper_black")))

    if not with_hardware:
        return pieces
    hardware = []
    t_bleed = math.radians(angle_deg + span_deg * 0.38)
    hardware.append(geom.cylinder(f"{name}_bleed", 0.0035, 0.014, segments=12,
                                  center=(x_disc + side * s_out * 0.5,
                                          (r_out + 0.004) * math.cos(t_bleed),
                                          (r_out + 0.004) * math.sin(t_bleed))))
    for k, off in enumerate((-span_deg * 0.4, span_deg * 0.4)):
        t = math.radians(angle_deg + off)
        hardware.append(geom.cylinder(f"{name}_bolt_{k}", 0.0055, 0.008, segments=6,
                                      center=(x_disc + side * (s_out + 0.004),
                                              (r_in + 0.012) * math.cos(t),
                                              (r_in + 0.012) * math.sin(t))))
    pieces.append(geom.material(geom.join(hardware, f"{name}_hardware"), materials.get("zinc_steel")))
    return pieces


def _front_caliper(side):
    """Nissin two-piston sliding caliper as its parts (fiche 312019): body, two pistons
    with seals, inner and outer pads, pad pin and spring, bleed valve and cap, the
    holder it slides on (two slide pins with boots), the banjo bolt with its copper
    washers, and the two axial bolts into the fork lug."""
    label = "right" if side < 0 else "left"
    name = "front_caliper_" + label
    x = side * FRONT_DISC_OFFSET
    # Photo: caliper centre 16 degrees above rear-horizontal, 122 mm from the axle.
    angle, span = 16.0, 58.0
    r_in, r_out, s_in, s_out, piston_r = 0.098, 0.163, -0.018, 0.030, 0.0175
    t = math.radians(angle)
    radial = Vector((0.0, math.cos(t), math.sin(t)))
    axle = Vector(refs.FRONT_AXLE)
    pivot = axle + Vector((x, 0, 0)) + radial * 0.132
    asm = parts.register_assembly(
        SYSTEM, 5 if side < 0 else 6, name, f"Front brake caliper assembly, {label}", pivot=tuple(pivot),
        explode_dir=(side, 0, 0.4), explode_dist=0.30,
        spec="Nissin two-piston sliding caliper, axial mount",
        assumed="Body proportions, position angle and piston size")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 35)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    out = Vector((side, 0, 0))
    r_mid = (r_in + r_out) / 2
    piston_rad = piston_r - 0.0035
    body = geom.join(_caliper_body(name, x, side, angle, span, r_in, r_out, s_in, s_out, 2, piston_r,
                                   with_hardware=False), f"{name}_body")
    # Machine the twin piston cylinder bores and central disc slot into the caliper body so 100x explode shows real cavities.
    bores = []
    for k, off in enumerate((-span * 0.22, span * 0.22)):
        tk = math.radians(angle + off)
        bores.append(geom.cylinder(f"{name}_cyl_bore_{k}", piston_rad + 0.0003, 0.022, segments=32,
                                   center=(x + side * 0.017, r_mid * math.cos(tk), r_mid * math.sin(tk))))
    geom.boolean_difference(body, bores)
    geom.transform(body, location=refs.FRONT_AXLE)
    add("body", "Caliper body casting (twin-bore Nissin)", body, "caliper_black", out, 0.0)

    for k, off in enumerate((-span * 0.22, span * 0.22)):
        tk = math.radians(angle + off)
        at = axle + Vector((0, r_mid * math.cos(tk), r_mid * math.sin(tk)))
        # Hollow steel cup piston, open towards the pad backing plate.
        piston = hw_lib._revolve(f"{name}_piston_{k}", [
            (0.0, 0.0), (piston_rad - 0.0006, 0.0), (piston_rad, 0.0006),
            (piston_rad, 0.0155), (piston_rad - 0.0022, 0.0155),
            (piston_rad - 0.0022, 0.0028), (0.0, 0.0028),
        ], segments=36)
        hw_lib.place(piston, at + Vector((x + side * 0.0275, 0, 0)), (-side, 0, 0))
        add(f"piston_{k + 1}", f"Hollow caliper piston {k + 1} (27 mm steel)", piston, "chrome",
            out + radial * 0.08, 0.15 + 0.03 * k, assumed="Piston diameter")
        seal = hw_lib.o_ring(f"{name}_piston_seal_{k}", 2 * piston_rad, 0.0022)
        hw_lib.place(seal, at + Vector((x + side * 0.024, 0, 0)), (side, 0, 0))
        add(f"piston_seal_{k + 1}", f"Piston fluid pressure seal {k + 1}", seal, "rubber",
            out + radial * 0.08, 0.22 + 0.03 * k)
        dust = hw_lib.o_ring(f"{name}_piston_dust_{k}", 2 * piston_rad, 0.0014)
        hw_lib.place(dust, at + Vector((x + side * 0.015, 0, 0)), (side, 0, 0))
        add(f"piston_dust_seal_{k + 1}", f"Piston dust wiper seal {k + 1}", dust, "rubber",
            out + radial * 0.08, 0.27 + 0.03 * k)

    # Pads: a steel backing plate with friction material facing the disc, either side.
    for which, sgn in (("outer", 1), ("inner", -1)):
        lining = geom.revolve(f"{name}_{which}_lining", [(r_in + 0.010, 0.0), (r_out - 0.012, 0.0),
                                                          (r_out - 0.012, 0.008), (r_in + 0.010, 0.008)],
                              segments=12, axis="X", angle=math.radians(span * 0.78),
                              start=math.radians(angle - span * 0.39), closed_profile=True)
        backing = geom.revolve(f"{name}_{which}_backing", [(r_in + 0.008, 0.008), (r_out - 0.006, 0.008),
                                                            (r_out - 0.006, 0.011), (r_in + 0.008, 0.011)],
                               segments=12, axis="X", angle=math.radians(span * 0.84),
                               start=math.radians(angle - span * 0.42), closed_profile=True)
        pad = geom.join([geom.material(lining, materials.get("friction_plate")),
                         geom.material(backing, materials.get("zinc_steel"))], f"{name}_{which}_pad")
        # Built facing +X from the disc face; mirror for the side the pad sits on.
        face = side * sgn
        pad.data.transform(Matrix.Diagonal((face, 1, 1, 1)))
        geom.recalc_normals(pad)
        geom.transform(pad, location=tuple(axle + Vector((x + face * DISC_THICKNESS / 2, 0, 0))))
        add(f"pad_{which}", f"Brake pad, {which}", pad, None, radial + Vector((face * 0.5, 0, 0)),
            0.12 if which == "outer" else 0.10, spec="Sintered", assumed="Pad shape")

    pin_c = axle + radial * (r_out - 0.009)
    pin_head = hw_lib.socket_bolt(f"{name}_pad_pin", 0.006, 0.010, thread_length=0.008)
    pin_rod = geom.cylinder(f"{name}_pad_pin_rod", 0.0024, 0.040, segments=18, axis="Z", center=(0, 0, -0.030))
    pin = geom.join([pin_head, pin_rod], f"{name}_pad_pin_full")
    hw_lib.place(pin, pin_c + Vector((x + side * 0.030, 0, 0)), (side, 0, 0))
    add("pad_pin", "Threaded Allen pad hanger pin (M10 plug / 4.8 mm pin)", pin, "zinc_steel", out, 0.21)
    pin_clip = hw_lib.circlip(f"{name}_pad_pin_clip", 0.0052, 0.0009, internal=False)
    hw_lib.place(pin_clip, pin_c + Vector((x - side * 0.015, 0, 0)), (-side, 0, 0))
    add("pad_pin_clip", "Pad pin retaining circlip", pin_clip, "stainless_steel", -out, 0.09)
    spring = geom.box(f"{name}_pad_spring", (0.026, 0.0016, 0.030))
    spring.data.transform(Matrix.Rotation(t, 4, "X"))
    geom.transform(spring, location=tuple(axle + Vector((x, 0, 0)) + radial * (r_out - 0.004)))
    add("pad_spring", "Anti-rattle pad leaf spring", spring, "stainless_steel", radial, 0.16)

    tb = math.radians(angle + span * 0.38)
    rb = Vector((0, math.cos(tb), math.sin(tb)))
    bleed = hw_lib.bleed_nipple(f"{name}_bleed", 0.007, 0.024)
    hw_lib.place(bleed, axle + Vector((x + side * s_out * 0.5, 0, 0)) + rb * (r_out + 0.001), tuple(rb))
    add("bleed_valve", "Hollow brake bleed nipple (M7 x 1.0, 8 mm hex)", bleed, "zinc_steel", rb, 0.10)
    cap = hw_lib._revolve(f"{name}_bleed_cap", [
        (0.0018, 0.0), (0.0046, 0.0), (0.0046, 0.0085), (0.0034, 0.011), (0.0, 0.011)
    ], segments=20)
    hw_lib.place(cap, axle + Vector((x + side * s_out * 0.5, 0, 0)) + rb * (r_out + 0.008), tuple(rb))
    add("bleed_cap", "Bleed nipple rubber dust cap", cap, "rubber", rb, 0.16)

    # Hollow cross-drilled M10 x 1.25 hydraulic banjo bolt with copper crush washers either side.
    ti = math.radians(angle + span * 0.12)
    ri = Vector((0, math.cos(ti), math.sin(ti)))
    inlet = axle + Vector((x + side * s_out * 0.55, 0, 0)) + ri * r_out
    banjo = hw_lib.banjo_bolt(f"{name}_banjo_bolt", 0.010, 0.024)
    hw_lib.place(banjo, inlet + ri * 0.014, tuple(ri))
    add("banjo_bolt", "Cross-drilled hydraulic banjo bolt (M10 x 1.25)", banjo, "zinc_steel", ri, 0.19)
    for k, h in enumerate((0.0, 0.0125)):
        w = hw_lib.washer(f"{name}_banjo_washer_{k}", 0.0102, 0.016, 0.0015)
        hw_lib.place(w, inlet + ri * h, tuple(ri))
        add(f"banjo_washer_{k + 1}", f"Banjo copper crush washer {k + 1} (10 x 16 x 1.5 mm)",
            w, "copper_washer", ri, 0.08 + 0.05 * k)

    # Holder: the bracket the body slides on, bolted axially into the fork lug with drilled M10 bores.
    caliper_dir = Vector((0.0, math.cos(math.radians(16.0)), math.sin(math.radians(16.0))))
    lug_x = side * (0.1025 - 0.012)
    holder = geom.box(f"{name}_holder", (0.011, 0.050, 0.064))
    geom.bevel(holder, 0.003, segments=2)
    geom.apply_modifiers(holder)
    holder.data.transform(Matrix.Rotation(math.radians(16.0), 4, "X"))
    geom.transform(holder, location=tuple(axle + Vector((lug_x - side * 0.010, 0, 0)) + caliper_dir * 0.075))
    h_bores = []
    for k, d in enumerate((0.060, 0.090)):
        base = axle + caliper_dir * d + Vector((0, 0, 0.02 * (k - 0.5)))
        h_bores.append(geom.cylinder(f"{name}_holder_bore_{k}", 0.0052, 0.024, segments=18, axis="X",
                                     center=tuple(base + Vector((lug_x - side * 0.010, 0, 0)))))
    geom.boolean_difference(holder, h_bores)
    add("holder", "Caliper sliding holder bracket", holder, "caliper_black", out, 0.05)
    for k, d in enumerate((0.060, 0.090)):
        base = axle + caliper_dir * d + Vector((0, 0, 0.02 * (k - 0.5)))
        bolt = hw_lib.hex_bolt(f"{name}_mount_bolt_{k}", 0.010, 0.040, flange=True)
        hw_lib.place(bolt, base + Vector((lug_x + side * 0.0135, 0, 0)), (side, 0, 0))
        add(f"mounting_bolt_{k + 1}", f"Caliper mounting flange bolt {k + 1} (M10 x 1.25 x 40)", bolt, "zinc_steel",
            out, 0.23, torque_note="Service-manual value, not published")
        pin_p = axle + caliper_dir * (d + 0.003) + Vector((0, 0, -0.02 * (k - 0.5)))
        slide = hw_lib.hex_bolt(f"{name}_slide_pin_{k}", 0.008, 0.036, flange=False, thread_length=0.010)
        hw_lib.place(slide, pin_p + Vector((lug_x - side * 0.016, 0, 0)), (-side, 0, 0))
        add(f"slide_pin_{k + 1}", f"Caliper guide slide pin {k + 1} (M8 x 1.25)", slide, "chrome", -out, 0.12)
        boot = hw_lib.oil_seal(f"{name}_boot_{k}", 0.008, 0.015, 0.010)
        hw_lib.place(boot, pin_p + Vector((x + side * 0.014, 0, 0)), (side, 0, 0))
        add(f"boot_{k + 1}", f"Slide pin accordion dust boot {k + 1}", boot, "rubber", -out, 0.07)


def _rear_caliper():
    """Nissin single-piston sliding rear caliper, axle-mounted carrier bracket & Bosch ABS sensor
    assembly (fiche 312018 / 312019)."""
    name = "rear_caliper"
    side = -1
    x = side * REAR_DISC_OFFSET
    angle, span = 75.0, 48.0
    r_in, r_out, s_in, s_out, piston_r = 0.084, 0.135, -0.016, 0.026, 0.019
    piston_rad = piston_r - 0.0035
    r_mid = 0.5 * (r_in + r_out)
    t = math.radians(angle)
    radial = Vector((0.0, math.cos(t), math.sin(t)))
    tangent = Vector((0.0, -math.sin(t), math.cos(t)))
    axle = Vector(refs.REAR_AXLE)
    out = Vector((side, 0, 0))
    pivot = axle + Vector((x, 0.110 * math.cos(t), 0.110 * math.sin(t)))

    asm = parts.register_assembly(
        SYSTEM, 11, name, "Rear brake caliper, bracket & ABS sensor assembly",
        pivot=tuple(pivot), explode_dir=(-1, 0, 0.45), explode_dist=0.28,
        spec="Nissin single-piston sliding caliper on swingarm/axle torque bracket with Bosch ABS sensor")
    n = 0

    def add(slug, title, obj, mat, direction, dist, **meta):
        nonlocal n
        n += 1
        geom.smooth(obj, 34)
        parts.register_component(asm, n, slug, title, obj, materials.get(mat) if mat else None,
                                 explode_dir=tuple(direction), explode_dist=dist, **meta)

    body = geom.join(_caliper_body(name, x, side, angle, span, r_in, r_out, s_in, s_out,
                                   pistons=1, piston_r=piston_r, with_hardware=False), f"{name}_body")
    bore = geom.cylinder(f"{name}_cyl_bore", piston_rad + 0.0003, 0.022, segments=32,
                         center=(x + side * 0.015, r_mid * math.cos(t), r_mid * math.sin(t)))
    geom.boolean_difference(body, [bore])
    geom.transform(body, location=refs.REAR_AXLE)
    add("body", "Rear caliper body casting (single-bore Nissin)", body, "caliper_black", out, 0.08)

    # Torque-arm carrier bracket with drilled 20.4 mm axle bore and ABS sensor seat.
    plate_x = x + side * 0.017
    boss = geom.cylinder(f"{name}_bracket_boss", 0.026, 0.010, segments=32, center=(plate_x, 0, 0))
    arm = geom.box(f"{name}_bracket_arm", (0.009, 0.088, 0.048), center=(plate_x, 0.054, 0.0))
    geom.transform(arm, rotation_deg=(angle, 0, 0))
    bracket = geom.join([boss, arm], f"{name}_bracket")
    geom.bevel(bracket, 0.0028, segments=2, angle_deg=30)
    geom.apply_modifiers(bracket)
    axle_hole = geom.cylinder(f"{name}_axle_bore", 0.0102, 0.030, segments=28, center=(plate_x, 0, 0))
    geom.boolean_difference(bracket, [axle_hole])
    geom.transform(bracket, location=refs.REAR_AXLE)
    add("carrier_bracket", "Rear caliper axle torque bracket", bracket, "caliper_black", -out, 0.04)

    # Hollow 31 mm chromed steel cup piston + pressure seal + dust wiper seal.
    at = axle + radial * r_mid
    piston = hw_lib._revolve(f"{name}_piston", [
        (0.0, 0.0), (piston_rad - 0.0006, 0.0), (piston_rad, 0.0006),
        (piston_rad, 0.016), (piston_rad - 0.0024, 0.016),
        (piston_rad - 0.0024, 0.003), (0.0, 0.003),
    ], segments=36)
    hw_lib.place(piston, at + Vector((x + side * 0.025, 0, 0)), (-side, 0, 0))
    add("piston", "Hollow rear caliper piston (31 mm chromed steel)", piston, "chrome", out, 0.16)

    p_seal = hw_lib.o_ring(f"{name}_p_seal", 2 * piston_rad, 0.0022)
    hw_lib.place(p_seal, at + Vector((x + side * 0.021, 0, 0)), (side, 0, 0))
    add("piston_seal", "Piston fluid seal", p_seal, "rubber", out, 0.21)

    d_seal = hw_lib.o_ring(f"{name}_d_seal", 2 * piston_rad, 0.0014)
    hw_lib.place(d_seal, at + Vector((x + side * 0.013, 0, 0)), (side, 0, 0))
    add("piston_dust_seal", "Piston dust wiper seal", d_seal, "rubber", out, 0.25)

    for which, sgn in (("outer", 1), ("inner", -1)):
        lining = geom.revolve(f"{name}_{which}_lining", [(r_in + 0.008, 0.0), (r_out - 0.010, 0.0),
                                                          (r_out - 0.010, 0.0075), (r_in + 0.008, 0.0075)],
                              segments=12, axis="X", angle=math.radians(span * 0.78),
                              start=math.radians(angle - span * 0.39), closed_profile=True)
        backing = geom.revolve(f"{name}_{which}_backing", [(r_in + 0.006, 0.0075), (r_out - 0.005, 0.0075),
                                                            (r_out - 0.005, 0.0105), (r_in + 0.006, 0.0105)],
                               segments=12, axis="X", angle=math.radians(span * 0.84),
                               start=math.radians(angle - span * 0.42), closed_profile=True)
        pad = geom.join([geom.material(lining, materials.get("friction_plate")),
                         geom.material(backing, materials.get("zinc_steel"))], f"{name}_{which}_pad")
        face = side * sgn
        pad.data.transform(Matrix.Diagonal((face, 1, 1, 1)))
        geom.recalc_normals(pad)
        geom.transform(pad, location=tuple(axle + Vector((x + face * DISC_THICKNESS / 2, 0, 0))))
        add(f"pad_{which}", f"Rear brake pad, {which}", pad, None, radial + Vector((face * 0.4, 0, 0)),
            0.13 if which == "outer" else 0.11, spec="Sintered")

    pin_c = axle + radial * (r_out - 0.008)
    pin_head = hw_lib.socket_bolt(f"{name}_pad_pin_h", 0.006, 0.009)
    pin_rod = geom.cylinder(f"{name}_pad_pin_r", 0.0023, 0.036, segments=16, axis="Z", center=(0, 0, -0.027))
    pin = geom.join([pin_head, pin_rod], f"{name}_pad_pin")
    hw_lib.place(pin, pin_c + Vector((x + side * 0.026, 0, 0)), (side, 0, 0))
    add("pad_pin", "Rear pad hanger Allen pin", pin, "zinc_steel", out, 0.23)

    plug = hw_lib.socket_bolt(f"{name}_pin_plug", 0.008, 0.004, thread_length=0.0035)
    hw_lib.place(plug, pin_c + Vector((x + side * 0.029, 0, 0)), (side, 0, 0))
    add("pad_pin_plug", "Pad pin protective screw plug (M10 x 1.0)", plug, "black_oxide", out, 0.29)

    p_spring = geom.box(f"{name}_pad_spring", (0.022, 0.0015, 0.024))
    p_spring.data.transform(Matrix.Rotation(t, 4, "X"))
    geom.transform(p_spring, location=tuple(axle + Vector((x, 0, 0)) + radial * (r_out - 0.004)))
    add("pad_spring", "Anti-rattle pad spring", p_spring, "stainless_steel", radial, 0.17)

    for k, sgn in enumerate((-1, 1)):
        sp_pos = axle + radial * (r_in + 0.008) + tangent * (sgn * 0.024)
        sp = hw_lib.hex_bolt(f"{name}_slide_pin_{k}", 0.008, 0.034, flange=False, thread_length=0.010)
        hw_lib.place(sp, sp_pos + Vector((x - side * 0.014, 0, 0)), (-side, 0, 0))
        add(f"slide_pin_{k + 1}", f"Rear caliper slide guide pin {k + 1} (M8 x 1.25)", sp, "chrome", -out, 0.14 + 0.02 * k)
        sb = hw_lib.oil_seal(f"{name}_slide_boot_{k}", 0.008, 0.014, 0.009)
        hw_lib.place(sb, sp_pos + Vector((x + side * 0.010, 0, 0)), (side, 0, 0))
        add(f"slide_boot_{k + 1}", f"Slide pin dust boot {k + 1}", sb, "rubber", -out, 0.09)

    tb = math.radians(angle + span * 0.34)
    rb = Vector((0, math.cos(tb), math.sin(tb)))
    bleed = hw_lib.bleed_nipple(f"{name}_bleed", 0.007, 0.023)
    hw_lib.place(bleed, axle + Vector((x + side * s_out * 0.5, 0, 0)) + rb * (r_out + 0.001), tuple(rb))
    add("bleed_valve", "Hollow brake bleed nipple (M7 x 1.0)", bleed, "zinc_steel", rb, 0.12)
    b_cap = hw_lib._revolve(f"{name}_bleed_cap", [
        (0.0018, 0.0), (0.0045, 0.0), (0.0045, 0.008), (0.0032, 0.0105), (0.0, 0.0105)
    ], segments=18)
    hw_lib.place(b_cap, axle + Vector((x + side * s_out * 0.5, 0, 0)) + rb * (r_out + 0.008), tuple(rb))
    add("bleed_cap", "Bleed nipple rubber dust cap", b_cap, "rubber", rb, 0.17)

    ti = math.radians(angle - span * 0.22)
    ri = Vector((0, math.cos(ti), math.sin(ti)))
    inlet = axle + Vector((x + side * s_out * 0.52, 0, 0)) + ri * r_out
    banjo = hw_lib.banjo_bolt(f"{name}_banjo", 0.010, 0.024)
    hw_lib.place(banjo, inlet + ri * 0.014, tuple(ri))
    add("banjo_bolt", "Cross-drilled hydraulic banjo bolt (M10 x 1.25)", banjo, "zinc_steel", ri, 0.19)
    for k, h in enumerate((0.0, 0.0125)):
        w = hw_lib.washer(f"{name}_bw_{k}", 0.0102, 0.016, 0.0015)
        hw_lib.place(w, inlet + ri * h, tuple(ri))
        add(f"banjo_washer_{k + 1}", f"Banjo copper crush washer {k + 1}", w, "copper_washer", ri, 0.09 + 0.04 * k)

    # Bosch rear wheel-speed hall sensor facing the 48-window ABS encoder ring + M6 flange bolt.
    sens_pos = axle + radial * 0.053 + Vector((x - 0.011, 0, 0))
    sens_probe = geom.cylinder(f"{name}_abs_probe", 0.0055, 0.018, segments=18, axis="X", center=tuple(sens_pos))
    sens_tab = geom.box(f"{name}_abs_tab", (0.005, 0.018, 0.012),
                        center=tuple(sens_pos + radial * 0.011 + Vector((-0.006, 0, 0))))
    sensor = geom.join([sens_probe, sens_tab], f"{name}_abs_sensor")
    add("abs_wheel_sensor", "Rear Bosch ABS wheel-speed hall sensor", sensor, "plastic_black_textured", out, 0.18)
    sb_bolt = hw_lib.hex_bolt(f"{name}_abs_bolt", 0.006, 0.016, flange=True, af=0.008)
    hw_lib.place(sb_bolt, sens_pos + radial * 0.014 + Vector((-0.009, 0, 0)), (-1, 0, 0))
    add("abs_sensor_bolt", "ABS wheel-speed sensor bolt (M6 x 1.0 x 16)", sb_bolt, "zinc_steel", out, 0.25)
