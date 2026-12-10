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

from kv650 import geom, materials, parts, refs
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


def _peg(name, x_in, x_out, y, z):
    body = geom.cylinder_between(name, Vector((x_in, y, z)), Vector((x_out, y, z)), 0.012, segments=16)
    pad = geom.box(f"{name}_rubber", (abs(x_out - x_in) * 0.8, 0.030, 0.012),
                   center=((x_in + x_out) / 2 + (x_out - x_in) * 0.05, y, z + 0.010))
    return [geom.material(body, materials.get("polished_aluminium")), geom.material(pad, materials.get("rubber"))]


def _rider_footrests():
    outline = [(0.100, 0.600), (0.200, 0.620), (0.290, 0.520), (0.290, 0.410), (0.240, 0.320),
               (0.180, 0.300), (0.130, 0.340), (0.098, 0.470)]
    for s, idx in ((-1, 9), (1, 10)):
        plate = geom.prism(f"footrest_bracket_{s}", outline, s * 0.153, 0.010)
        geom.bevel(plate, 0.004, segments=2)
        geom.apply_modifiers(plate)
        pieces = [geom.material(plate, materials.get("engine_black"))]
        pieces += _peg(f"rider_peg_{s}", s * 0.158, s * 0.250, PEG_Y, PEG_Z)
        fr = geom.join(pieces, f"rider_footrest_{s}")
        geom.smooth(fr, 40)
        side = "right" if s < 0 else "left"
        parts.register(fr, SYSTEM, idx, f"rider_footrest_{side}", f"Rider footrest and bracket, {side}",
                       pivot=(s * 0.153, 0.200, 0.450), explode_dir=(s, 0, 0), explode_dist=0.18,
                       assumed="Bracket outline and peg height")


def _passenger_footrests():
    outline = [(0.450, 0.660), (0.560, 0.665), (0.585, 0.555), (0.555, 0.495), (0.500, 0.500), (0.462, 0.580)]
    py, pz = px_y(463), px_z(610)
    pieces = []
    for s in (-1, 1):
        plate = geom.prism(f"pillion_bracket_{s}", outline, s * 0.130, 0.010)
        geom.bevel(plate, 0.004, segments=2)
        geom.apply_modifiers(plate)
        pieces.append(geom.material(plate, materials.get("engine_black")))
        pieces += _peg(f"pillion_peg_{s}", s * 0.135, s * 0.225, py, pz)
    pf = geom.join(pieces, "passenger_footrests")
    geom.smooth(pf, 40)
    parts.register(pf, SYSTEM, 11, "passenger_footrests", "Passenger footrests and brackets",
                   pivot=(0.0, py, pz), explode_dir=(0, 0.3, -1), explode_dist=0.18,
                   assumed="Bracket outline")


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
