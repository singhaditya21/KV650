"""SYS-F controls: handlebar, grips, switches, levers, mirrors, instruments, footrests.

Heights come from the studio side photo (traced in pixels, converted with its
camera match): bar end at Y -0.161, Z 1.147; switch housing and master cylinder
just inboard; mirror heads at Z 1.33-1.44; passenger pegs at Y 0.539, Z 0.521.
Widths come from the rider's-view photo (kaw_top_cockpit), scaled by the
205 mm fork spacing: bar ends at about +-0.41 m (inside the 840 mm overall
width), grips about 150 mm long, switch housings at +-0.22-0.27 m.
Layout follows Kawasaki's handlebar and footrest diagrams (F2310, F2160;
local reference only). The rider's pegs sit at Z 0.35 m, just clear of the
muffler on the right.

Parts on the handlebar steer with the yokes: they pivot on the steering axis.
"""

import math

from mathutils import Vector

from kv650 import geom, hardware as hw_lib, materials, parts, refs
from kv650.surface import px_y, px_z

SYSTEM = "SYS-F"
CLAMP = Vector((0.0, -0.360, 1.030))         # bar clamp on the top yoke pedestals
BAR_END = Vector((0.415, px_y(845), px_z(268)))
STEER = refs.steering_point(1.03)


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
    """Point along the right (s=-1) or left (s=+1) half of the bar, t from clamp (0) to end (1)."""
    pts = [CLAMP, Vector((0.12, -0.345, 1.075)), Vector((0.24, -0.292, 1.122)),
           Vector((0.30, -0.248, 1.140)), Vector((0.415, BAR_END.y, BAR_END.z))]
    seg = t * (len(pts) - 1)
    i = min(int(seg), len(pts) - 2)
    f = seg - i
    p = pts[i] + (pts[i + 1] - pts[i]) * f
    return Vector((s * p.x, p.y, p.z))


def _bar_dir(s, t):
    a, b = _bar_point(s, max(0.0, t - 0.01)), _bar_point(s, min(1.0, t + 0.01))
    return (b - a).normalized()


def _steering(obj, idx, slug, title, mat=None, explode=(0, 0, 1), dist=0.2, **meta):
    parts.register(obj, SYSTEM, idx, slug, title, mat, pivot=STEER, explode_dir=explode,
                   explode_dist=dist, steers=True, **meta)


# ---------------------------------------------------------------- handlebar

def _handlebar():
    path = []
    for t in (1.0, 0.75, 0.5, 0.25):
        path.append(tuple(_bar_point(-1, t)))
    path.append(tuple(CLAMP))
    for t in (0.25, 0.5, 0.75, 1.0):
        path.append(tuple(_bar_point(1, t)))
    bar = geom.tube("handlebar", path, 0.0125, segments=20)
    clamp = geom.box("bar_clamp", (0.110, 0.040, 0.030), center=tuple(CLAMP + Vector((0, 0, 0.012))))
    geom.bevel(clamp, 0.006, segments=2)
    geom.apply_modifiers(clamp)
    pieces = [geom.material(bar, materials.get("black_anodised")),
              geom.material(clamp, materials.get("black_anodised"))]
    for x in (-0.04, 0.04):
        for y in (-0.012, 0.012):
            pieces.append(geom.material(geom.cylinder(f"clamp_bolt_{x}_{y}", 0.005, 0.006, segments=6, axis="Z",
                                                      center=(x, CLAMP.y + y, CLAMP.z + 0.030)),
                                        materials.get("zinc_steel")))
    hb = geom.join(pieces, "handlebar")
    geom.smooth(hb, 40)
    _steering(hb, 1, "handlebar", "Handlebar and clamp", explode=(0, 0.2, 1), dist=0.25,
              width_mm=830, assumed="Bend and rise between the traced clamp and bar end")


def _grips():
    pieces = []
    for s in (-1, 1):
        a, b = _bar_point(s, 0.80), _bar_point(s, 1.0)
        grip = geom.cylinder_between(f"grip_{s}", a, b, 0.0165, segments=24)
        d = _bar_dir(s, 1.0)
        weight = geom.cylinder_between(f"bar_end_{s}", b, b + d * 0.024, 0.0175, segments=24)
        pieces += [geom.material(grip, materials.get("rubber")),
                   geom.material(weight, materials.get("black_anodised"))]
    grips = geom.join(pieces, "grips")
    geom.smooth(grips, 40)
    _steering(grips, 2, "grips", "Grips and bar-end weights", explode=(0, 0, 1), dist=0.22)


def _switches():
    pieces = []
    for s in (-1, 1):
        c = _bar_point(s, 0.70)
        box = geom.box(f"switch_{s}", (0.042, 0.050, 0.055), center=tuple(c + Vector((0, -0.004, 0.004))))
        geom.bevel(box, 0.010, segments=3)
        geom.apply_modifiers(box)
        pieces.append(geom.material(box, materials.get("plastic_black_textured")))
        if s < 0:   # red engine stop switch on the right housing (rider's view photo)
            kill = geom.box("kill_switch", (0.014, 0.016, 0.012), center=tuple(c + Vector((0, 0.006, 0.034))))
            pieces.append(geom.material(kill, materials.get("switch_red")))
    sw = geom.join(pieces, "switches")
    geom.smooth(sw, 40)
    _steering(sw, 3, "switch_housings", "Switch housings", explode=(0, 0, 1), dist=0.2)


def _lever(name, pivot, s):
    """Lever from its pivot ahead of the bar, reaching out in front of the grip."""
    tip = _bar_point(s, 0.98) + Vector((0, -0.065, -0.010))
    mid = pivot + (tip - pivot) * 0.5 + Vector((0, -0.006, 0))
    blade = geom.tube(name, [tuple(pivot), tuple(mid), tuple(tip)], 0.0055, segments=10)
    return geom.material(blade, materials.get("polished_aluminium"))


def _master_cylinder_and_lever():
    s = -1
    c = _bar_point(s, 0.58)
    body = geom.box("master_cylinder", (0.050, 0.040, 0.032), center=tuple(c + Vector((0, -0.012, 0.012))))
    res = geom.cylinder("brake_reservoir", 0.019, 0.020, segments=24, axis="Z",
                        center=tuple(c + Vector((0, -0.010, 0.040))))
    pivot = c + Vector((s * 0.025, -0.040, 0.0))
    pieces = [geom.material(body, materials.get("black_anodised")),
              geom.material(res, materials.get("plastic_black_gloss")), _lever("brake_lever", pivot, s)]
    mc = geom.join(pieces, "front_brake_master")
    geom.smooth(mc, 40)
    _steering(mc, 4, "front_brake_master", "Front brake master cylinder and lever",
              explode=(-1, -0.3, 0.6), dist=0.22)


def _clutch_lever():
    s = 1
    c = _bar_point(s, 0.58)
    perch = geom.box("clutch_perch", (0.040, 0.030, 0.028), center=tuple(c + Vector((0, -0.010, 0.006))))
    pivot = c + Vector((s * 0.022, -0.035, 0.0))
    pieces = [geom.material(perch, materials.get("black_anodised")), _lever("clutch_lever", pivot, s)]
    cl = geom.join(pieces, "clutch_lever")
    geom.smooth(cl, 40)
    _steering(cl, 5, "clutch_lever", "Clutch perch and lever", explode=(1, -0.3, 0.6), dist=0.22,
              spec=refs.DATA["drivetrain"]["clutch"])


def _mirrors():
    """Kite-shaped mirrors on stems from the master cylinder and clutch perch (traced heights)."""
    head_c = Vector((0.330, px_y(880), px_z(150)))
    for s, idx in ((-1, 6), (1, 7)):
        base = _bar_point(s, 0.58) + Vector((0, 0.000, 0.030))
        # Stem meets the head just below its centre (the head's lowest edge).
        top = Vector((s * (head_c.x - 0.010), head_c.y, head_c.z - 0.040))
        stem = geom.tube(f"mirror_stem_{s}", [tuple(base), tuple(base + Vector((s * 0.02, 0.005, 0.10))), tuple(top)],
                         0.0065, segments=12)
        outline = [(-0.105, 0.010), (-0.020, 0.052), (0.115, 0.040), (0.100, -0.035), (-0.010, -0.050)]
        shell = geom.slab(f"mirror_head_{s}", [(s * x, z) for x, z in outline][::(1 if s > 0 else -1)], 0.0, 0.028)
        glass = geom.slab(f"mirror_glass_{s}", [(s * x * 0.9, z * 0.85) for x, z in outline][::(1 if s > 0 else -1)],
                          0.0145, 0.002)
        for o in (shell, glass):
            # Slab is in XY with thickness on Z: turn it upright, facing back along +Y.
            for v in o.data.vertices:
                x, y, z = v.co
                v.co = (head_c.x * s + x, head_c.y + z, head_c.z + y)
            o.data.update()
            geom.recalc_normals(o)
        geom.bevel(shell, 0.006, segments=3)
        geom.apply_modifiers(shell)
        # Kite outlines are concave n-gons: triangulate so the exporter can compute tangents.
        geom.triangulate(shell)
        geom.triangulate(glass)
        pieces = [geom.material(stem, materials.get("black_anodised")),
                  geom.material(shell, materials.get("plastic_black_gloss")),
                  geom.material(glass, materials.get("mirror_glass"))]
        mirror = geom.join(pieces, f"mirror_{s}")
        geom.smooth(mirror, 40)
        side = "right" if s < 0 else "left"
        _steering(mirror, idx, f"mirror_{side}", f"Mirror, {side}", explode=(s, 0, 1), dist=0.25,
                  assumed="Head outline from the rider's-view photo")


def _instruments():
    """4.3-inch TFT cluster ahead of the bar clamp, tilted back towards the rider."""
    centre = Vector((0.0, -0.470, 1.118))
    tilt = 50.0
    housing = geom.box("tft_housing", (0.150, 0.026, 0.105))
    screen = geom.box("tft_screen", (0.096, 0.004, 0.056), center=(0, 0.013, 0.006))
    pieces = [geom.material(housing, materials.get("plastic_black_textured")),
              geom.material(screen, materials.get("tft_screen"))]
    for o in pieces:
        geom.transform(o, rotation_deg=(tilt, 0, 0), location=tuple(centre))
    geom.bevel(pieces[0], 0.008, segments=3)
    geom.apply_modifiers(pieces[0])
    tft = geom.join(pieces, "instrument_cluster")
    geom.smooth(tft, 40)
    parts.register(tft, SYSTEM, 8, "instrument_cluster", "TFT instrument cluster (4.3 in)",
                   pivot=tuple(centre), explode_dir=(0, -0.5, 1), explode_dist=0.20,
                   note="Mounted to the cowling stay, so it does not steer",
                   assumed="Exact position and tilt (hidden behind the screen in side views)")

    # The display panel is its own part, a flat quad just proud of the screen glass with
    # 0-1 UVs as the rider sees it (u left to right, v bottom to top), so the web app can
    # draw a live dashboard on it. Kept separate so the finishing pass's box mapping of the
    # housing can't overwrite its UVs. Active area of a 16:9 4.3-inch panel: 94 x 53 mm.
    hw, hh, y, zc = 0.047, 0.0265, 0.0152, 0.006
    verts = [(hw, y, zc - hh), (-hw, y, zc - hh), (-hw, y, zc + hh), (hw, y, zc + hh)]   # rider's view: BL, BR, TR, TL
    panel = geom.mesh_object("tft_display", verts, [(0, 1, 2, 3)], recalc_normals=False)
    uv_layer = panel.data.uv_layers.new(name="UVMap")
    for loop, uv in zip(panel.data.polygons[0].loop_indices, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv_layer.data[loop].uv = uv
    geom.transform(panel, rotation_deg=(tilt, 0, 0), location=tuple(centre))
    parts.register(panel, SYSTEM, 15, "tft_display", "TFT display panel (4.3 in, 16:9)",
                   materials.get("tft_display"), pivot=tuple(centre), explode_dir=(0, -0.5, 1),
                   explode_dist=0.26, screen_mm="94 x 53",
                   note="Shows live revs, speed, gear, coolant and fuel in the web app",
                   assumed="Screen layout (an original design, not Kawasaki's)")


# ---------------------------------------------------------------- footrests and pedals

PEG_Y, PEG_Z = 0.200, 0.350


def _trussed_footrest_stay(name, s):
    """Open-window die-cast rider footrest / swingarm-pivot stay (35063A right, 35063 left;
    fiche F2131): triangular perimeter frame with machined triangular lightening window and
    bosses for the two rubber-damped M10 frame bolts, pivot cover plug, heel guard and peg clevis."""
    x = s * 0.153
    outline = [
        (0.116, 0.585), (0.182, 0.605), (0.278, 0.505), (0.274, 0.402),
        (0.232, 0.322), (0.178, 0.308), (0.134, 0.348), (0.108, 0.455),
    ]
    plate = geom.prism(f"{name}_plate", outline, x, 0.011)
    geom.bevel(plate, 0.003, segments=2)
    geom.apply_modifiers(plate)

    # Cut open triangular truss pockets and drilled fastener bores (as in kaw_diagram_frame_fittings.gif).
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
    """Build articulated folding footpeg components (fiche F2160): cast alloy peg body (34028A/B/C/D),
    ribbed rubber tread (34028), two M5 underside tread screws (92172), clevis pin (92043),
    retaining circlip (482) and optional bank-angle sensor bolt (92154)."""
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
    """Rider footrest stays, vibration dampers, heel guards & folding pegs (fiche F2131 & F2160)."""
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

        # Two rubber vibration dampers (92161), stepped steel collars (92152) & M10 flange bolts (92154).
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

        # Stamped heel guard plate (55020 / 55020A) + two M6 button-head Allen screws (92154A).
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

        # Articulated rider peg assembly (fiche F2160).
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
    """Passenger footrest hangers, detent ball/spring mechanisms & folding pegs (fiche F2160)."""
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

        # Detent ball (92140), detent spring (92145A) & stop plate (32085) inside the folding clevis!
        dplate = hw_lib.washer(f"pil_detent_plate_{side}", 0.0085, 0.020, 0.002)
        hw_lib.place(dplate, (x + s * 0.012, py, pz + 0.011), (0, 0, 1))
        add(f"detent_plate_{side}", f"Folding detent stop plate, {side} (32085)", dplate, "zinc_steel", (s, 0, 0.4), 0.18)
        dball = hw_lib._uv_sphere(f"pil_ball_{side}", 0.0032, (x + s * 0.018, py, pz - 0.004))
        add(f"detent_ball_{side}", f"Folding detent steel ball, {side} (92140, 6.35 mm)", dball, "bearing_steel", (s, 0, -0.4), 0.20)
        dspr = hw_lib.coil_spring(f"pil_dspr_{side}", 0.0055, 0.0009, 0.012, 5)
        hw_lib.place(dspr, (x + s * 0.021, py, pz - 0.004), (s, 0, 0))
        add(f"detent_spring_{side}", f"Detent compression spring, {side} (92145A)", dspr, "spring_steel", (s, 0, -0.4), 0.24)


def _pedal(name, s, tip_y, tip_z):
    pivot = Vector((s * 0.165, PEG_Y + 0.012, PEG_Z - 0.010))
    arm = geom.tube(name, [tuple(pivot), (s * 0.172, (PEG_Y + tip_y) / 2, (PEG_Z + tip_z) / 2 - 0.02),
                           (s * 0.180, tip_y, tip_z)], 0.0075, segments=12)
    pad = geom.cylinder(f"{name}_pad", 0.011, 0.040, segments=16, center=(s * 0.195, tip_y, tip_z))
    boss = geom.cylinder(f"{name}_boss", 0.013, 0.016, segments=16, center=tuple(pivot))
    return [geom.material(arm, materials.get("black_anodised")),
            geom.material(pad, materials.get("rubber" if s > 0 else "black_anodised")),
            geom.material(boss, materials.get("black_anodised"))], pivot


def _brake_pedal():
    pieces, pivot = _pedal("brake_pedal", -1, 0.020, 0.305)
    pedal = geom.join(pieces, "brake_pedal")
    geom.smooth(pedal, 40)
    parts.register(pedal, SYSTEM, 12, "brake_pedal", "Rear brake pedal", pivot=tuple(pivot),
                   explode_dir=(-1, -0.4, 0), explode_dist=0.15, assumed="Shape and length")


def _gear_lever():
    pieces, pivot = _pedal("gear_lever", 1, 0.020, 0.340)
    rod = geom.cylinder_between("shift_rod", Vector((0.168, 0.060, 0.345)), Vector((0.150, 0.080, 0.420)), 0.004,
                                segments=10)
    pieces.append(geom.material(rod, materials.get("zinc_steel")))
    lever = geom.join(pieces, "gear_lever")
    geom.smooth(lever, 40)
    parts.register(lever, SYSTEM, 13, "gear_lever", "Gear change lever", pivot=tuple(pivot),
                   explode_dir=(1, -0.4, 0), explode_dist=0.15,
                   spec=refs.DATA["drivetrain"]["transmission"], assumed="Shape and linkage")


def _side_stand():
    """Side stand on the left, shown retracted under the swingarm pivot area."""
    pivot = Vector((0.125, 0.080, 0.300))
    foot = Vector((0.135, 0.380, 0.270))
    leg = geom.cylinder_between("side_stand_leg", pivot, foot, 0.011, segments=14)
    pad = geom.box("side_stand_foot", (0.030, 0.050, 0.010), center=tuple(foot + Vector((0.004, 0.010, -0.008))))
    boss = geom.cylinder("side_stand_boss", 0.016, 0.024, segments=16, center=tuple(pivot))
    st = geom.join([geom.material(o, materials.get("black_anodised")) for o in (leg, pad, boss)], "side_stand")
    geom.smooth(st, 40)
    parts.register(st, SYSTEM, 14, "side_stand", "Side stand (retracted)", pivot=tuple(pivot),
                   explode_dir=(1, 0, -0.5), explode_dist=0.15, assumed="Length and mounting point")
