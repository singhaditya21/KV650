"""SYS-E bodywork and lighting.

Side profiles are traced from the studio side photo in pixels and converted with
its camera match (kv650/surface.px), so every number below can be checked
against the photo. Rounded volumes (tank, seat, tail, nose) are lofted through
superellipse sections; thin panels (side panels, side covers, lower cowl) are
curved sheets cut to their traced outlines.

Heights and outlines come from the photo; widths are estimates guided by
Kawasaki's cowling, tank, seat-cover and fender diagrams (F2870, F2871, F2872,
F2410, F2510, F2612, F2610, F2171, F2172, F2710, F2720, F2730; local
reference only), the 840 mm overall width and clearance to the chassis.
Checks against the photo: rider seat low point 0.854 m (spec seat height
845 mm); the front fender runs 22 mm outside the tyre.
"""

import math

from mathutils import Vector

from kv650 import geom, materials, parts, refs
from kv650.surface import mirror_x, panel, pod, pod_poly, px_y, px_z, template_half_width

SYSTEM = "SYS-E"


def grey():
    return materials.paint("versys_grey", "#3c3e41", flake=0.15, roughness=0.30)


def gloss_black():
    return materials.get("plastic_black_gloss")


def accent():
    """Second colour of the two-tone colourways (Metallic Spark Black on the reference bike)."""
    return materials.paint("accent", "#141518", flake=0.35, roughness=0.26)


def build():
    _fuel_tank()
    _side_panels()
    _front_cowling()
    _windscreen()
    _headlights()
    _front_fender()
    _seat()
    _side_covers()
    _tail_cowl()
    _tail_light()
    _rear_fender()
    _lower_cowl()
    _indicators()


def _finish(obj, angle=45, subsurf=1):
    if subsurf:
        geom.subsurf(obj, subsurf)
        geom.apply_modifiers(obj)
    geom.smooth(obj, angle)
    return obj


# ---------------------------------------------------------------- tank

def _fuel_tank():
    """Tank over the frame and airbox; top line traced from the photo (about Z 1.08 at its peak)."""
    stations = [(-0.270, 1.040, 0.885, 0.120), (-0.220, 1.072, 0.862, 0.165),
                (-0.120, 1.080, 0.845, 0.182), (-0.020, 1.070, 0.845, 0.176),
                (0.050, 1.045, 0.850, 0.152), (0.100, 1.015, 0.870, 0.118),
                (0.140, 0.965, 0.895, 0.080)]
    tank = _finish(pod("fuel_tank", stations, e_top=2.4, e_bottom=4.0))
    geom.material(tank, accent())
    cap = geom.cylinder("tank_cap", 0.040, 0.012, segments=40, axis="Z", center=(0.0, -0.075, 1.080))
    geom.material(cap, materials.get("zinc_steel"))
    tank = geom.join([tank, cap], "fuel_tank")
    parts.register(tank, SYSTEM, 1, "fuel_tank", "Fuel tank", pivot=(0.0, -0.06, 0.96),
                   explode_dir=(0, 0, 1), explode_dist=0.35,
                   capacity_l=refs.DATA["mass_and_capacity"]["fuel_capacity_l"],
                   assumed="Widths and underside (hidden)")


# ---------------------------------------------------------------- side panels

# Big grey panel from the tank side down over the radiator (diagram F2871, 55027),
# traced in photo pixels.
SIDE_PANEL_PX = [(700, 345), (790, 335), (900, 328), (980, 338), (1005, 395), (1050, 440),
                 (1035, 470), (1010, 520), (990, 575), (970, 635), (955, 690), (938, 688),
                 (925, 640), (905, 580), (880, 530), (855, 490), (820, 468), (760, 460),
                 (705, 455), (690, 420)]


# Crease line between the upper tank cover and the lower wing, traced from
# (700, 455) to (1050, 430) px in the side photo.
_CREASE_A, _CREASE_B = (px_y(700), px_z(455)), (px_y(1050), px_z(430))


def CREASE_Z(y):
    (ya, za), (yb, zb) = _CREASE_A, _CREASE_B
    return za + (zb - za) * (y - ya) / (yb - ya)


def _side_panel_x(y, z):
    """Distance from the centreline: hugs the tank at the back, widens over the radiator."""
    ramp = min(1.0, max(0.0, (0.12 - y) / 0.20))
    base = 0.140 + 0.062 * (3 * ramp ** 2 - 2 * ramp ** 3)
    wrap = max(0.0, z - 0.985) * 1.1            # tucks in towards the tank top
    tuck = max(0.0, 0.55 - z) * 0.55            # and under at the lowest tip
    # The lower wing wraps in around the front of the radiator (three-quarter photos).
    front = max(0.0, -0.28 - y) * 0.75 * min(1.0, max(0.0, (0.90 - z) / 0.25))
    belly = 0.012 * math.sin(math.pi * min(1.0, max(0.0, (z - 0.40) / 0.65)))
    # Character crease: below the traced diagonal the lower wing steps out 10 mm.
    t = (CREASE_Z(y) - z) / 0.006
    step = 0.010 * (0.0 if t <= 0 else 1.0 if t >= 1 else 3 * t * t - 2 * t * t * t)
    return base - wrap - tuck - front + belly + step


# Black accent band above the crease and the black vent insert in the lower wing
# (both traced in the side photo).
ACCENT_PX = [(700, 440), (860, 418), (1000, 402), (1045, 425), (1000, 422), (860, 436), (705, 456)]
VENT_PX = [(865, 478), (985, 468), (980, 520), (950, 560), (905, 556), (880, 520)]


def _side_panels():
    pieces_r = [panel("side_panel_right", SIDE_PANEL_PX, _side_panel_x, thickness=0.004,
                      resolution=0.008, side=-1)]
    geom.material(pieces_r[0], grey())
    # Sits clear of the 10 mm crease step so it never sinks into the panel.
    stripe = panel("side_accent_right", ACCENT_PX, lambda y, z: _side_panel_x(y, z) + 0.013,
                   thickness=0.003, resolution=0.006, side=-1)
    vent = panel("side_vent_right", VENT_PX, lambda y, z: _side_panel_x(y, z) + 0.002,
                 thickness=0.003, resolution=0.008, side=-1)
    pieces_r += [geom.material(stripe, accent()),
                 geom.material(vent, materials.get("plastic_black_textured"))]
    right = geom.join(pieces_r, "side_panel_right")
    left = mirror_x(right, "side_panel_left")
    for obj, s, idx in ((right, -1, 2), (left, 1, 3)):
        geom.smooth(obj, 35)
        name = "right" if s < 0 else "left"
        parts.register(obj, SYSTEM, idx, f"side_panel_{name}", f"Side panel (tank and radiator cover), {name}",
                       pivot=(s * 0.19, -0.15, 0.75), explode_dir=(s, 0, 0.2), explode_dist=0.30,
                       assumed="Panel curvature across the bike; the left mirrors the right")


# ---------------------------------------------------------------- front

# Nose stations (Y, top Z, bottom Z, half-width): heights traced from the side
# photo, widths estimated.
NOSE_STATIONS = [(px_y(975), px_z(338), px_z(445), 0.195),
                 (px_y(1040), px_z(332), px_z(447), 0.188),
                 (px_y(1100), px_z(330), px_z(460), 0.165),
                 (px_y(1140), px_z(345), px_z(466), 0.128),
                 (px_y(1170), px_z(365), px_z(442), 0.078),
                 (px_y(1192), px_z(392), px_z(415), 0.028)]

# Creased cross-section (u across, v up): flat flanks for the headlights, a
# sharp shoulder crease and a raised centre ridge on top, like the real
# fairing in the three-quarter studio photos.
NOSE_TEMPLATE = [(0.50, 0.00), (0.86, 0.10), (1.00, 0.42), (0.95, 0.70), (0.62, 0.93),
                 (0.00, 1.00), (-0.62, 0.93), (-0.95, 0.70), (-1.00, 0.42), (-0.86, 0.10),
                 (-0.50, 0.00), (0.00, -0.01)]


def _nose_x(y, z):
    """Nose surface distance from the centreline at (y, z), for parts set into it."""
    st = sorted(NOSE_STATIONS)
    for (y0, t0, b0, w0), (y1, t1, b1, w1) in zip(st, st[1:]):
        if y0 <= y <= y1:
            f = (y - y0) / (y1 - y0)
            break
    else:
        (y0, t0, b0, w0), (y1, t1, b1, w1), f = st[-2], st[-1], 1.0 if y > st[-1][0] else 0.0
    zt, zb, hw = t0 + (t1 - t0) * f, b0 + (b1 - b0) * f, w0 + (w1 - w0) * f
    v = min(1.0, max(0.0, (z - zb) / max(zt - zb, 1e-6)))
    return hw * template_half_width(NOSE_TEMPLATE, v)


def _front_cowling():
    """Upper cowling (nose): traced side profile, creased sections, headlights on its flanks."""
    nose = pod_poly("front_cowling", NOSE_STATIONS, NOSE_TEMPLATE, samples=6)
    geom.smooth(nose, 28)
    geom.material(nose, accent())
    # Black chin (the beak under the nose).
    chin_st = [(px_y(1060), px_z(430), px_z(470), 0.150), (px_y(1120), px_z(440), px_z(472), 0.110),
               (px_y(1160), px_z(432), px_z(460), 0.060), (px_y(1185), px_z(420), px_z(430), 0.020)]
    chin = _finish(pod("front_chin", chin_st, e_top=3.0, e_bottom=2.6))
    geom.material(chin, accent())
    cowl = geom.join([nose, chin], "front_cowling")
    parts.register(cowl, SYSTEM, 4, "front_cowling", "Upper cowling (nose)",
                   pivot=(0.0, px_y(1080), px_z(400)), explode_dir=(0, -1, 0.3), explode_dist=0.30,
                   assumed="Widths and the shape seen from the front")


def _windscreen():
    """Screen leaning back about 51 degrees; top edge traced at Z 1.33 m (high position)."""
    bottom = Vector((0.0, px_y(1110), px_z(330)))
    top = Vector((0.0, px_y(1015), px_z(162)))
    up = (top - bottom).normalized()
    fwd = Vector((0.0, -up.z, up.y))                    # square to the screen, pointing forwards
    height = (top - bottom).length
    rows, cols = 14, 16
    verts, faces = [], []
    for j in range(rows + 1):
        v = j / rows
        half = 0.170 - 0.030 * v                        # narrower towards the top
        round_ = 0.035 if v > 0.85 else 0.0
        for i in range(cols + 1):
            u = -1 + 2 * i / cols
            x = u * (half - round_ * abs(u) ** 6)
            sag = 0.050 * u * u                         # sides curve back
            p = bottom + up * (v * height) - fwd * sag + Vector((x, 0, 0))
            verts.append(tuple(p))
    for j in range(rows):
        for i in range(cols):
            a = j * (cols + 1) + i
            faces.append((a, a + 1, a + cols + 2, a + cols + 1))
    screen = geom.mesh_object("windscreen", verts, faces)
    mod = screen.modifiers.new("Thickness", "SOLIDIFY")
    mod.thickness = 0.004
    geom.apply_modifiers(screen)
    geom.smooth(screen, 60)
    parts.register(screen, SYSTEM, 5, "windscreen", "Windscreen", materials.get("screen_tint"),
                   pivot=tuple((bottom + top) / 2), explode_dir=(0, -0.4, 1), explode_dist=0.25,
                   spec="Height-adjustable (four positions, 80 mm range)", assumed="Width and curvature")


def _headlights():
    """Twin LED headlights: lens on each flank of the nose, traced at about Y -0.44 to -0.60."""
    lens_px = [(1000, 345), (1060, 350), (1090, 376), (1086, 405), (1040, 410), (1002, 400)]
    # Lens sits just proud of the nose surface; the LED strip just inside the lens.
    lens = panel("headlight_lens_right", lens_px, lambda y, z: _nose_x(y, z) + 0.006,
                 thickness=0.005, resolution=0.008, side=-1)
    led = panel("headlight_led_right", [(1010, 360), (1070, 362), (1075, 385), (1015, 390)],
                lambda y, z: _nose_x(y, z) + 0.0025, thickness=0.002, resolution=0.008, side=-1)
    geom.material(lens, materials.get("lens_clear"))
    geom.material(led, materials.led("headlight", "#eef4ff", 4.2))
    right = geom.join([lens, led], "headlights_right")
    left = mirror_x(right, "headlights_left")
    lights = geom.join([right, left], "headlights")
    geom.smooth(lights, 50)
    parts.register(lights, SYSTEM, 6, "headlights", "Twin LED headlights",
                   pivot=(0.0, px_y(1045), px_z(378)), explode_dir=(0, -1, 0), explode_dist=0.20,
                   assumed="Lens shape on the hidden left side mirrors the right")


def _front_fender():
    """Fender arcing over the front tyre, about 25 mm outside it; moves with the wheel."""
    axle = Vector(refs.FRONT_AXLE)
    r_tyre = refs.FRONT_TYRE[3]
    r = r_tyre + 0.025
    hw = 0.072
    outer = [(r - 0.022, -hw), (r - 0.006, -hw - 0.004), (r + 0.006, -hw + 0.012),
             (r + 0.012, 0.0), (r + 0.006, hw - 0.012), (r - 0.006, hw + 0.004), (r - 0.022, hw)]
    inner = [(rr - 0.004, a * 0.94) for rr, a in reversed(outer)]
    fender = geom.revolve("front_fender", outer + inner, segments=40, axis="X",
                          angle=math.radians(84), start=math.radians(36), closed_profile=True)
    geom.transform(fender, location=tuple(axle))
    geom.smooth(fender, 50)
    parts.register(fender, SYSTEM, 7, "front_fender", "Front fender", grey(), pivot=tuple(axle),
                   explode_dir=(0, -0.3, 1), explode_dist=0.20,
                   note="Mounted to the fork's axle brackets, so it moves with the wheel",
                   assumed="Width and side profile")


# ---------------------------------------------------------------- seat and tail

def _seat():
    """Stepped seat; top line from the photo silhouette (rider low point 0.854 m, spec 845 mm)."""
    stations = [(0.115, 0.905, 0.810, 0.070), (0.196, 0.870, 0.745, 0.130),
                (0.269, 0.854, 0.740, 0.155), (0.342, 0.856, 0.740, 0.155),
                (0.416, 0.861, 0.745, 0.150), (0.489, 0.881, 0.760, 0.140),
                (0.525, 0.910, 0.800, 0.135), (0.553, 0.960, 0.880, 0.130),
                (0.580, 0.997, 0.920, 0.128), (0.654, 1.004, 0.925, 0.124),
                (0.745, 1.011, 0.930, 0.115), (0.837, 1.024, 0.940, 0.100),
                (0.900, 1.015, 0.955, 0.075)]
    seat = _finish(pod("seat", stations, e_top=3.2, e_bottom=6.0, samples=3))
    parts.register(seat, SYSTEM, 8, "seat", "Seat (rider and passenger)", materials.get("seat_vinyl"),
                   pivot=(0.0, 0.40, 0.85), explode_dir=(0, 0, 1), explode_dist=0.30,
                   seat_height_mm=refs.DATA["dimensions_mm"]["seat_height"],
                   assumed="Seat widths")


def _side_covers():
    """Black side covers under the rider's seat, traced from the photo."""
    outline = [(705, 470), (700, 520), (640, 540), (560, 530), (500, 505), (475, 485),
               (560, 492), (650, 492)]
    right = panel("side_cover_right", outline, lambda y, z: 0.142 - 0.02 * max(0.0, y - 0.35),
                  thickness=0.003, side=-1)
    left = mirror_x(right, "side_cover_left")
    covers = geom.join([right, left], "side_covers")
    geom.smooth(covers, 50)
    parts.register(covers, SYSTEM, 9, "side_covers", "Side covers, left and right",
                   materials.get("plastic_black_textured"), pivot=(0.0, 0.30, 0.68),
                   explode_dir=(0, 0, -0.2), explode_dist=0.15, assumed="Curvature")


def _tail_cowl():
    """Tail cowl under the passenger seat; bottom edge traced from the photo."""
    stations = [(0.500, 0.935, 0.785, 0.136), (px_y(430), 0.930, px_z(470), 0.132),
                (px_y(350), 0.935, px_z(450), 0.120), (px_y(300), 0.955, px_z(437), 0.108),
                (px_y(260), 0.985, px_z(410), 0.092), (px_y(230), 1.008, px_z(392), 0.078),
                (px_y(212), 1.012, px_z(380), 0.060)]
    tail = _finish(pod("tail_cowl", stations, e_top=3.0, e_bottom=3.0))
    parts.register(tail, SYSTEM, 10, "tail_cowl", "Tail cowl (seat covers)", accent(),
                   pivot=(0.0, 0.75, 0.90), explode_dir=(0, 1, 0.4), explode_dist=0.25,
                   assumed="Widths and the shape seen from behind")


def _tail_light():
    stations = [(px_y(245), 1.002, 0.948, 0.070), (px_y(225), 1.006, 0.950, 0.062),
                (px_y(208), 1.000, 0.958, 0.040)]
    lens = _finish(pod("tail_light", stations, e_top=3.0, e_bottom=3.0))
    parts.register(lens, SYSTEM, 11, "tail_light", "LED tail light", materials.led("tail", "#ff1a1a", 6.0),
                   pivot=(0.0, px_y(225), 0.975), explode_dir=(0, 1, 0), explode_dist=0.15,
                   assumed="Lens shape")


def _rear_fender():
    """Plate holder arm from under the tail down to the licence plate (traced)."""
    arm = geom.cylinder_between("plate_arm", Vector((0.0, px_y(300), px_z(440))),
                                Vector((0.0, px_y(175), px_z(458))), 0.022, segments=8)
    bracket = geom.box("plate_bracket", (0.190, 0.006, 0.140))
    geom.transform(bracket, rotation_deg=(12, 0, 0), location=(0.0, px_y(170), px_z(505)))
    for o in (arm, bracket):
        geom.bevel(o, 0.004, segments=2)
        geom.apply_modifiers(o)
    holder = geom.join([geom.material(arm, gloss_black()), geom.material(bracket, gloss_black())],
                       "rear_fender")
    geom.smooth(holder, 40)
    parts.register(holder, SYSTEM, 12, "rear_fender", "Rear fender and licence plate holder",
                   pivot=(0.0, px_y(240), px_z(460)), explode_dir=(0, 1, -0.3), explode_dist=0.20,
                   assumed="Cross-section and bracket size")


def _lower_cowl():
    """Black lower cowl over the front of the engine, both sides (seen in the right-side photos)."""
    outline_yz = [(-0.125, 0.445), (-0.215, 0.430), (-0.265, 0.330), (-0.255, 0.230),
                  (-0.150, 0.195), (-0.020, 0.210), (0.020, 0.270), (-0.050, 0.330)]
    outline_px = [((-0.7075 - y) * 546.2 + 1143.8, 894.3 - z * 546.2) for y, z in outline_yz]
    right = panel("lower_cowl_right", outline_px, lambda y, z: 0.140 - 0.25 * max(0.0, 0.26 - z),
                  thickness=0.004, side=-1)
    left = mirror_x(right, "lower_cowl_left")
    cowl = geom.join([right, left], "lower_cowl")
    geom.smooth(cowl, 50)
    parts.register(cowl, SYSTEM, 13, "lower_cowl", "Lower engine cowl",
                   materials.get("plastic_black_textured"), pivot=(0.0, -0.14, 0.32),
                   explode_dir=(0, -0.3, -1), explode_dist=0.20, assumed="Outline and curvature")


def _indicators():
    """Front indicators on the side panels (traced) and rear indicators on the plate arm."""
    pieces = []
    for s in (-1, 1):
        body = pod(f"front_indicator_{s}", [(px_y(1000), px_z(440) + 0.016, px_z(440) - 0.016, 0.014),
                                            (px_y(1015), px_z(440) + 0.020, px_z(440) - 0.020, 0.018),
                                            (px_y(1028), px_z(440) + 0.012, px_z(440) - 0.012, 0.012)],
                   around=16, e_top=2.0, e_bottom=2.0, samples=2)
        geom.transform(body, location=(s * 0.214, 0, 0))
        pieces.append(geom.material(body, materials.get("lens_amber")))
        for y in (px_y(158), ):
            rear = pod(f"rear_indicator_{s}", [(y + 0.040, 0.842, 0.828, 0.008), (y, 0.848, 0.822, 0.014),
                                               (y - 0.012, 0.844, 0.826, 0.010)],
                       around=16, e_top=2.0, e_bottom=2.0, samples=2)
            geom.transform(rear, location=(s * 0.090, 0, 0))
            pieces.append(geom.material(rear, materials.get("lens_amber")))
    ind = geom.join(pieces, "indicators")
    geom.smooth(ind, 50)
    parts.register(ind, SYSTEM, 14, "indicators", "Turn indicators, front and rear",
                   pivot=(0.0, 0.0, 0.84), explode_dir=(0, 0, 0.5), explode_dist=0.15,
                   assumed="Size; rear spacing")
