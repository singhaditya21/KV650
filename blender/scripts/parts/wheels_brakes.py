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
    tread = [(a, crown(a)) for a in (-a_edge, -0.6 * hw, -0.3 * hw, 0.0,
                                      0.3 * hw, 0.6 * hw, a_edge)]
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


def _tyre(end):
    width, height, bead_r, outer_r = refs.FRONT_TYRE if end == "front" else refs.REAR_TYRE
    rim_hw = FRONT_RIM_HALF_WIDTH if end == "front" else REAR_RIM_HALF_WIDTH
    centre = refs.FRONT_AXLE if end == "front" else refs.REAR_AXLE
    size = refs.DATA["chassis"][f"{end}_tyre"]
    tyre = geom.revolve(f"{end}_tyre", _tyre_section(width, height, rim_hw, bead_r),
                        segments=144, axis="X", closed_profile=True)
    geom.transform(tyre, location=centre)
    geom.smooth(tyre, 60)
    parts.register(
        tyre, SYSTEM, 2 if end == "front" else 9, f"{end}_tyre", f"{end.title()} tyre",
        materials.get("tyre_rubber"), pivot=centre, explode_dir=(0, 0, 1), explode_dist=0.42,
        spec=size, outer_diameter_mm=round(outer_r * 2000, 1),
        note="Tread pattern to be added as a normal map in phase 3",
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
    """Tapered spoke with chamfered corners, along the radial direction theta."""
    radial = Vector((0.0, math.cos(theta), math.sin(theta)))
    tangent = Vector((0.0, -math.sin(theta), math.cos(theta)))
    axial = Vector((1.0, 0.0, 0.0))
    stations = [(r_hub, 0.030, 0.036), (r_hub + 0.035, 0.022, 0.027),
                (r_rim - 0.03, 0.0175, 0.021), (r_rim, 0.019, 0.022)]
    sections = []
    for r, w, d in stations:
        c = 0.3   # chamfer as a fraction of the half size
        hw, hd = w / 2, d / 2
        octagon = [(hw, hd * (1 - c)), (hw * (1 - c), hd), (-hw * (1 - c), hd), (-hw, hd * (1 - c)),
                   (-hw, -hd * (1 - c)), (-hw * (1 - c), -hd), (hw * (1 - c), -hd), (hw, -hd * (1 - c))]
        sections.append([tuple(radial * r + tangent * t + axial * a) for t, a in octagon])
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
    parts.register(
        wheel, SYSTEM, 1 if front else 8, f"{end}_wheel", f"{end.title()} wheel",
        pivot=centre, explode_dir=(0, 0, 0), explode_dist=0.0,
        spec=f"Cast aluminium, {SPOKES} spokes, {rim_size}",
        assumed="Rim width and hub dimensions",
    )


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
        bearing = hw_lib.bush(f"wheel_bearing_{side}", 0.020, 0.042, 0.012)
        hw_lib.place(bearing, c + Vector((s * 0.048, 0, 0)), (s, 0, 0))
        add(f"bearing_{side}", f"Wheel bearing 6004, {side}", bearing, "bearing_steel", (s, 0, 0), 0.10,
            spec="6004 ball bearing, 20 x 42 x 12 mm")
        seal = hw_lib.bush(f"grease_seal_{side}", 0.026, 0.044, 0.005)
        hw_lib.place(seal, c + Vector((s * 0.061, 0, 0)), (s, 0, 0))
        add(f"grease_seal_{side}", f"Grease seal, {side}", seal, "rubber", (s, 0, 0), 0.15)
        collar = hw_lib.bush(f"axle_collar_{side}", 0.020, 0.030, 0.024)
        hw_lib.place(collar, c + Vector((s * 0.066, 0, 0)), (s, 0, 0))
        add(f"axle_collar_{side}", f"Axle collar, {side}", collar, "zinc_steel", (s, 0, 0), 0.22)
    spacer = hw_lib.bush("distance_collar", 0.020, 0.026, 0.096)
    hw_lib.place(spacer, c + Vector((-0.048, 0, 0)), (1, 0, 0))
    add("distance_collar", "Bearing distance collar", spacer, "zinc_steel", (-1, 0, 0), 0.30)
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
    steel = materials.get("zinc_steel")
    if front:
        # Hollow axle with a flanged head on the right side.
        profile = [(0.0065, -0.124), (0.016, -0.124), (0.016, -0.112), (0.0098, -0.112),
                   (0.0098, 0.112), (0.0065, 0.112)]
        axle = geom.material(geom.revolve("front_axle", profile, 48, "X", closed_profile=True), steel)
        explode = (-1, 0, 0)
    else:
        # Solid axle, head on the left, hex nut on the right; head and nut sit
        # just outboard of the chain adjuster blocks on the swingarm ends.
        profile = [(0.0, -0.150), (0.0098, -0.150), (0.0098, 0.137), (0.017, 0.137),
                   (0.017, 0.149), (0.0, 0.149)]
        shaft = geom.material(geom.revolve("rear_axle", profile, 48, "X"), steel)
        nut = geom.material(geom.cylinder("rear_axle_nut", 0.0165, 0.012, segments=6,
                                          center=(-0.143, 0.0, 0.0)), steel)
        axle = geom.join([shaft, nut], "rear_axle")
        explode = (1, 0, 0)
    geom.transform(axle, location=centre)
    geom.smooth(axle, 40)
    parts.register(axle, SYSTEM, 7 if front else 12, f"{end}_axle", f"{end.title()} axle",
                   pivot=centre, explode_dir=explode, explode_dist=0.45,
                   spec="Steel, 20 mm", assumed="Diameter and length")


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
        btn = geom.cylinder(f"{name}_button_{b}", 0.0062, 0.0085, segments=20, center=(0, 0, 0))
        geom.bevel(btn, 0.0008, segments=2)
        geom.apply_modifiers(btn)
        geom.transform(btn, location=tuple(centre + Vector((x, 0, 0)) + radial * 0.1035))
        geom.smooth(btn, 30)
        n += 1
        parts.register_component(asm, n, f"button_{b + 1:02d}", f"Floating button {b + 1}", btn,
                                 materials.get("polished_aluminium"),
                                 explode_dir=tuple(Vector((side * 0.6, 0, 0)) + radial), explode_dist=0.07)
    for b in range(bolts):
        t = 2 * math.pi * b / bolts
        radial = Vector((0, math.cos(t), math.sin(t)))
        bolt = hw_lib.socket_bolt(f"{name}_bolt_{b}", 0.008, 0.020)
        hw_lib.place(bolt, centre + Vector((x + side * 0.00225, 0, 0)) + radial * 0.050, (side, 0, 0))
        geom.smooth(bolt, 30)
        n += 1
        parts.register_component(asm, n, f"disc_bolt_{b + 1}", f"Disc bolt {b + 1} (M8)", bolt,
                                 materials.get("zinc_steel"), explode_dir=(side, 0, 0), explode_dist=0.22)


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
    """250 mm one-piece petal disc with lightening holes, on the right side."""
    name = "rear_disc"
    x = -REAR_DISC_OFFSET
    petals = 20
    disc = _plate(name, lambda t: 0.034, _petal(0.125, 0.004, petals), x, DISC_THICKNESS,
                  segments=petals * 12, rings=6)
    holes = []
    for p in range(petals):
        t0 = 2 * math.pi * p / petals
        holes += [(0.1020, t0, 0.0062), (0.1140, t0 + math.radians(4.5), 0.0055)]
    for k in range(8):
        holes.append((0.0745, 2 * math.pi * (k + 0.5) / 8, 0.0165))
    for b in range(5):
        holes.append((0.050, 2 * math.pi * b / 5, 0.0085))
    geom.boolean_difference(disc, _hole_cutters(name, x, holes, DISC_THICKNESS))
    geom.material(disc, materials.get("disc_steel"))
    bolts = [geom.cylinder(f"{name}_bolt_{b}", 0.0062, 0.0055, segments=6,
                           center=(x - 0.004, 0.050 * math.cos(2 * math.pi * b / 5),
                                   0.050 * math.sin(2 * math.pi * b / 5))) for b in range(5)]
    bolts = geom.material(geom.join(bolts, f"{name}_bolts"), materials.get("zinc_steel"))
    disc = geom.join([disc, bolts], name)
    geom.transform(disc, location=refs.REAR_AXLE)
    geom.smooth(disc, 30)
    parts.register(disc, SYSTEM, 10, name, "Rear brake disc", pivot=refs.REAR_AXLE,
                   explode_dir=(-1, 0, 0), explode_dist=0.18,
                   spec="250 mm petal disc",
                   assumed="Hole pattern, 5 mm thickness")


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
    body = geom.join(_caliper_body(name, x, side, angle, span, r_in, r_out, s_in, s_out, 2, piston_r,
                                   with_hardware=False), f"{name}_body")
    geom.transform(body, location=refs.FRONT_AXLE)
    add("body", "Caliper body", body, None, out, 0.0)

    r_mid = (r_in + r_out) / 2
    for k, off in enumerate((-span * 0.22, span * 0.22)):
        tk = math.radians(angle + off)
        at = axle + Vector((0, r_mid * math.cos(tk), r_mid * math.sin(tk)))
        piston = geom.cylinder(f"{name}_piston_{k}", piston_r - 0.0035, 0.014, segments=32,
                               center=tuple(at + Vector((x + side * 0.0205, 0, 0))))
        geom.bevel(piston, 0.0008, segments=2)
        geom.apply_modifiers(piston)
        add(f"piston_{k + 1}", f"Piston {k + 1}", piston, "chrome", out + radial * 0.1, 0.16 + 0.03 * k,
            assumed="Piston diameter")
        seal = hw_lib.o_ring(f"{name}_piston_seal_{k}", 2 * (piston_r - 0.0035), 0.0022)
        hw_lib.place(seal, at + Vector((x + side * 0.024, 0, 0)), (side, 0, 0))
        add(f"piston_seal_{k + 1}", f"Piston seal {k + 1}", seal, "rubber", out + radial * 0.1, 0.24 + 0.03 * k)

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
    pin = geom.cylinder_between(f"{name}_pad_pin", pin_c + Vector((x - side * 0.016, 0, 0)),
                                pin_c + Vector((x + side * 0.034, 0, 0)), 0.0025, segments=16)
    add("pad_pin", "Pad pin", pin, "zinc_steel", out, 0.20)
    spring = geom.box(f"{name}_pad_spring", (0.026, 0.002, 0.030))
    spring.data.transform(Matrix.Rotation(t, 4, "X"))
    geom.transform(spring, location=tuple(axle + Vector((x, 0, 0)) + radial * (r_out - 0.004)))
    add("pad_spring", "Pad spring", spring, "stainless_steel", radial, 0.16)

    tb = math.radians(angle + span * 0.38)
    rb = Vector((0, math.cos(tb), math.sin(tb)))
    bleed = hw_lib.hex_bolt(f"{name}_bleed", 0.007, 0.014, flange=False)
    hw_lib.place(bleed, axle + Vector((x + side * s_out * 0.5, 0, 0)) + rb * (r_out + 0.004), tuple(rb))
    add("bleed_valve", "Bleed valve", bleed, "zinc_steel", rb, 0.08)
    cap = geom.cylinder_between(f"{name}_bleed_cap", axle + Vector((x + side * s_out * 0.5, 0, 0)) + rb * (r_out + 0.009),
                                axle + Vector((x + side * s_out * 0.5, 0, 0)) + rb * (r_out + 0.019), 0.0048, segments=16)
    add("bleed_cap", "Bleed valve cap", cap, "rubber", rb, 0.13)

    # Banjo bolt into the inlet on the top of the body, with a copper washer either side of the banjo.
    ti = math.radians(angle + span * 0.12)
    ri = Vector((0, math.cos(ti), math.sin(ti)))
    inlet = axle + Vector((x + side * s_out * 0.55, 0, 0)) + ri * r_out
    banjo = hw_lib.hex_bolt(f"{name}_banjo_bolt", 0.010, 0.022, flange=False)
    hw_lib.place(banjo, inlet + ri * 0.016, tuple(ri))
    add("banjo_bolt", "Banjo bolt (M10)", banjo, "zinc_steel", ri, 0.16)
    for k, h in enumerate((0.0, 0.014)):
        w = hw_lib.washer(f"{name}_banjo_washer_{k}", 0.0102, 0.016, 0.0015)
        hw_lib.place(w, inlet + ri * h, tuple(ri))
        add(f"banjo_washer_{k + 1}", f"Banjo copper washer {k + 1}", w, "copper_washer", ri, 0.07 + 0.04 * k)

    # Holder: the bracket the body slides on, bolted axially into the fork lug.
    caliper_dir = Vector((0.0, math.cos(math.radians(16.0)), math.sin(math.radians(16.0))))
    lug_x = side * (0.1025 - 0.012)
    holder = geom.box(f"{name}_holder", (0.010, 0.048, 0.060))
    geom.bevel(holder, 0.003, segments=2)
    geom.apply_modifiers(holder)
    holder.data.transform(Matrix.Rotation(math.radians(16.0), 4, "X"))
    geom.transform(holder, location=tuple(axle + Vector((lug_x - side * 0.010, 0, 0)) + caliper_dir * 0.075))
    add("holder", "Caliper holder (bracket)", holder, "caliper_black", out, 0.05)
    for k, d in enumerate((0.060, 0.090)):
        base = axle + caliper_dir * d + Vector((0, 0, 0.02 * (k - 0.5)))
        bolt = hw_lib.hex_bolt(f"{name}_mount_bolt_{k}", 0.010, 0.040)
        hw_lib.place(bolt, base + Vector((lug_x + side * 0.0135, 0, 0)), (side, 0, 0))
        add(f"mounting_bolt_{k + 1}", f"Caliper mounting bolt {k + 1} (M10, into the fork)", bolt, "zinc_steel",
            out, 0.20, torque_note="Service-manual value, not published")
        pin_p = axle + caliper_dir * (d + 0.003) + Vector((0, 0, -0.02 * (k - 0.5)))
        slide = geom.cylinder_between(f"{name}_slide_pin_{k}", pin_p + Vector((lug_x - side * 0.004, 0, 0)),
                                      pin_p + Vector((x + side * 0.012, 0, 0)), 0.0045, segments=16)
        add(f"slide_pin_{k + 1}", f"Slide pin {k + 1}", slide, "chrome", -out, 0.10)
        boot = hw_lib.bush(f"{name}_boot_{k}", 0.009, 0.015, 0.010)
        hw_lib.place(boot, pin_p + Vector((x + side * 0.014, 0, 0)), (side, 0, 0))
        add(f"boot_{k + 1}", f"Slide pin boot {k + 1}", boot, "rubber", -out, 0.06)


def _rear_caliper():
    name = "rear_caliper"
    side = -1
    x = side * REAR_DISC_OFFSET
    angle, span = 75.0, 48.0
    pieces = _caliper_body(name, x, side, angle, span, r_in=0.084, r_out=0.135,
                           s_in=-0.016, s_out=0.026, pistons=1, piston_r=0.019)
    # Bracket plate from the axle up to the caliper, in the gap between the disc
    # and the swingarm's right arm.
    t = math.radians(angle)
    plate_x = x + side * 0.016
    boss = geom.cylinder(f"{name}_bracket_boss", 0.027, 0.008, segments=32, center=(plate_x, 0, 0))
    arm = geom.box(f"{name}_bracket_arm", (0.008, 0.085, 0.046),
                   center=(plate_x, 0.0, 0.0))
    geom.transform(arm, location=(0, 0.055, 0))
    geom.transform(arm, rotation_deg=(angle, 0, 0))
    bracket = geom.join([boss, arm], f"{name}_bracket")
    geom.bevel(bracket, 0.003, segments=2, angle_deg=30)
    geom.apply_modifiers(bracket)
    pieces.append(geom.material(bracket, materials.get("caliper_black")))
    caliper = geom.join(pieces, name)
    geom.transform(caliper, location=refs.REAR_AXLE)
    geom.smooth(caliper, 35)
    pivot = Vector(refs.REAR_AXLE) + Vector((x, 0.110 * math.cos(t), 0.110 * math.sin(t)))
    parts.register(caliper, SYSTEM, 11, name, "Rear brake caliper and bracket",
                   pivot=tuple(pivot), explode_dir=(-1, 0, 0.5), explode_dist=0.32,
                   spec="Single-piston",
                   assumed="Body proportions, bracket shape and position angle")
