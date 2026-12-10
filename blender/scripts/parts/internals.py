"""SYS-D engine internals for the cutaway view.

From the official spec sheet (references/dimensions.json): 83 x 60 mm bore and
stroke, DOHC 8 valves, wet multi-disc clutch, 6-speed gearbox with its tooth
counts, 88/42 primary reduction. The crank is a 180 degree twin (brief).
Layout from Kawasaki's internal parts diagrams (E1321 crankshaft, E1230
camshafts, E1210 valves, E1350 clutch, E1361 transmission, E1323 balancer;
local reference only): three main bearings; primary gear on the right of the
crank and cam chain on the left; two camshafts with sprockets on the left; a
gear-driven balancer ahead of the crank.

Checks:
  - a 105 mm rod puts the piston crown at the deck height used by
    parts/engine.py (crank to deck 165 mm);
  - the 88/42 primary gears at the photo-traced crank-clutch spacing (134 mm)
    give a 91 mm clutch basket radius, just inside the clutch cover's 92 mm dome;
  - every gearbox pair meshes at the mainshaft-countershaft spacing.

Shown at crank angle 0: right cylinder at top dead centre on compression,
left at bottom dead centre; cam lobes are phased to the valve timing. Metadata carries what the web app needs to
animate it (axes, rod length, phase, speed ratios).
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, materials, parts, refs

SYSTEM = "SYS-D"
C = Vector((0.0, *refs.CRANK))
TILT = math.radians(refs.CYLINDER_TILT_DEG)
AXIS = Vector((0.0, -math.sin(TILT), math.cos(TILT)))     # up the cylinders
FWD = Vector((0.0, -math.cos(TILT), -math.sin(TILT)))     # forwards, square to the axis
R = refs.STROKE / 2                                        # crank throw, 30 mm
ROD = 0.105                                                # rod centres (estimate, fits the deck)
COMP_H = 0.030                                             # pin to crown (estimate)
PITCH = 0.093
CYL_X = (-PITCH / 2, PITCH / 2)                            # right cylinder first
PHASE = (0.0, 180.0)                                       # crank angle of each cylinder's TDC offset
DECK, HEAD_TOP = 0.165, 0.270
CAM_D, CAM_F = 0.245, 0.034                                # camshaft position in the head
CLUTCH = Vector((0.0, *refs.CLUTCH))
OUTPUT = Vector((0.0, *refs.OUTPUT_SHAFT))
BALANCER = C + Vector((0.0, -0.085, -0.053))               # 100 mm from the crank
PRIMARY_X, BALANCE_X, CAM_CHAIN_X = -0.090, -0.060, 0.082

# Valve timing (estimates): crank angle of peak lift, measured from the right
# cylinder's compression TDC (crank angle 0). The left cylinder runs PHASE
# degrees later. Lift follows the lobe: LOBE_LIFT * max(0, cos(cam offset))^3.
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


def _steel():
    return materials.get("forged_steel")


def pin_pos(k):
    """Crank pin centre of cylinder k at crank angle 0."""
    a = math.radians(PHASE[k])
    return C + (AXIS * math.cos(a) + FWD * -math.sin(a)) * R + Vector((CYL_X[k], 0, 0))


def piston_d(k):
    """Gudgeon pin distance from the crank along the cylinder axis."""
    a = math.radians(PHASE[k])
    return R * math.cos(a) + math.sqrt(ROD ** 2 - (R * math.sin(a)) ** 2)


def gear(name, teeth, r_pitch, width, centre, x, bore=0.0):
    """Spur gear in the YZ plane at height x, as a toothed slab."""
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
    if bore:
        geom.boolean_difference(plate, [geom.cylinder(f"{name}_bore", bore, width * 3, segments=24, axis="Z")])
    for v in plate.data.vertices:
        lx, ly, lz = v.co
        v.co = (x + lz, centre.y + lx, centre.z + ly)
    plate.data.update()
    geom.triangulate(plate)
    return plate


def _disc_x(name, r, x0, x1, centre, segments=40):
    return geom.cylinder_between(name, Vector((x0, centre.y, centre.z)), Vector((x1, centre.y, centre.z)),
                                 r, segments=segments)


# ---------------------------------------------------------------- crank, rods, pistons

def _web(name, pin, x):
    """Crank web: a boss round the pin plus a counterweight sector opposite it."""
    to_pin = (pin - C)
    to_pin.x = 0.0
    a0 = math.atan2(to_pin.z, to_pin.y)
    pts = geom.circle_points(R * math.cos(a0), R * math.sin(a0), 0.024, 20)
    pts += geom.circle_points(0.0, 0.0, 0.026, 20)
    for i in range(15):
        a = a0 + math.pi + math.radians(-70 + 140 * i / 14)
        # Counterweight radius clears the piston skirt at bottom dead centre (5 mm).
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
    pieces = []
    for x0, x1 in ((-0.118, -0.080), (-0.012, 0.012), (0.080, 0.150)):     # main journals and ends
        pieces.append(_disc_x(f"crank_journal_{x0}", 0.018, x0, x1, C, 32))
    for k in range(2):
        pin = pin_pos(k)
        x = CYL_X[k]
        pieces.append(geom.cylinder_between(f"crank_pin_{k}", pin - Vector((0.012, 0, 0)), pin + Vector((0.012, 0, 0)),
                                            0.019, segments=28))
        for side in (-1, 1):
            pieces.append(_web(f"crank_web_{k}_{side}", pin, x + side * 0.0185))
    steel = [geom.material(p, _steel()) for p in pieces]
    primary = geom.material(gear("primary_drive_gear", 42, 0.134 * 42 / 130, 0.014, C, PRIMARY_X), _steel())
    bal_gear = geom.material(gear("balancer_drive_gear", 40, 0.050, 0.010, C, BALANCE_X), _steel())
    cam_spr = geom.material(gear("cam_chain_sprocket", 18, 0.020, 0.008, C, CAM_CHAIN_X), _steel())
    rotor = geom.material(_disc_x("generator_rotor", 0.060, 0.118, 0.140, C, 48), materials.get("black_anodised"))
    crank = geom.join(steel + [primary, bal_gear, cam_spr, rotor], "crankshaft")
    geom.smooth(crank, 35)
    parts.register(crank, SYSTEM, 19, "crankshaft", "Crankshaft (180 degree) with primary and cam drive",
                   pivot=tuple(C), explode_dir=(0, -0.3, -1), explode_dist=0.30,
                   rotation_axis="1,0,0", crank_type="180 degree parallel twin",
                   stroke_mm=refs.STROKE * 1000, primary_teeth=42,
                   assumed="Web shape, journal sizes and gear positions")


def _rod_and_piston(k):
    side = "right" if k == 0 else "left"
    pin = pin_pos(k)
    d = piston_d(k)
    small = C + AXIS * d + Vector((CYL_X[k], 0, 0))
    # Connecting rod: big-end eye, I-section shank, small-end eye.
    big = geom.cylinder_between(f"rod_big_{k}", pin - Vector((0.010, 0, 0)), pin + Vector((0.010, 0, 0)),
                                0.031, segments=28)
    little = geom.cylinder_between(f"rod_small_{k}", small - Vector((0.010, 0, 0)), small + Vector((0.010, 0, 0)),
                                   0.0125, segments=20)
    shank_dir = (small - pin).normalized()
    shank = geom.loft(f"rod_shank_{k}", [
        [tuple(pin + shank_dir * 0.026 + Vector((dx, 0, 0)) + side_v * dw) for dx, dw in
         ((-0.009, -0.010), (0.009, -0.010), (0.009, 0.010), (-0.009, 0.010))]
        for side_v in [shank_dir.cross(Vector((1, 0, 0))).normalized()]
    ] + [
        [tuple(small - shank_dir * 0.010 + Vector((dx, 0, 0)) + side_v * dw) for dx, dw in
         ((-0.008, -0.0065), (0.008, -0.0065), (0.008, 0.0065), (-0.008, 0.0065))]
        for side_v in [shank_dir.cross(Vector((1, 0, 0))).normalized()]
    ])
    rod = geom.join([geom.material(o, _steel()) for o in (big, little, shank)], f"con_rod_{side}")
    geom.smooth(rod, 35)
    parts.register(rod, SYSTEM, 20 + k, f"con_rod_{side}", f"Connecting rod, {side} cylinder",
                   pivot=tuple(pin), explode_dir=tuple(AXIS), explode_dist=0.30,
                   rod_length_mm=ROD * 1000, small_end=",".join(f"{v:.4f}" for v in small),
                   assumed="Rod length and section")
    # Piston: skirt, ring lands, slightly domed crown, gudgeon pin.
    bore_r = refs.BORE / 2 - 0.0002
    profile = [(0.0, -0.018), (bore_r - 0.0008, -0.018), (bore_r - 0.0003, 0.012), (bore_r, 0.014),
               (bore_r, 0.017), (bore_r - 0.0012, 0.018), (bore_r, 0.019), (bore_r, 0.022),
               (bore_r - 0.0012, 0.023), (bore_r, 0.024), (bore_r, COMP_H - 0.002),
               (bore_r - 0.003, COMP_H), (0.020, COMP_H + 0.0015), (0.0, COMP_H + 0.002)]
    piston = geom.revolve(f"piston_{k}", profile, segments=48, axis="Z")
    piston.data.transform(Matrix.Translation(small) @ Matrix.Rotation(TILT, 4, "X"))
    piston.data.update()
    gudgeon = geom.cylinder_between(f"gudgeon_{k}", small - Vector((0.030, 0, 0)), small + Vector((0.030, 0, 0)),
                                    0.0085, segments=16)
    p = geom.join([geom.material(piston, materials.get("polished_aluminium")),
                   geom.material(gudgeon, _steel())], f"piston_{side}")
    geom.smooth(p, 35)
    parts.register(p, SYSTEM, 22 + k, f"piston_{side}", f"Piston, {side} cylinder",
                   pivot=tuple(small), explode_dir=tuple(AXIS), explode_dist=0.40,
                   bore_mm=refs.BORE * 1000, slide_axis_gltf=",".join(f"{v:.4f}" for v in (AXIS.x, AXIS.z, -AXIS.y)),
                   crown_at_tdc_mm=round((R + ROD + COMP_H) * 1000, 1),
                   assumed="Compression height and crown shape")


# ---------------------------------------------------------------- valvetrain

def _cam_point(f_sign):
    return C + AXIS * CAM_D + FWD * (CAM_F * f_sign)


def _lobe(name, centre, x, nose_dir, width=0.014):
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
    for idx, (name, f_sign) in ((24, ("intake", -1)), (25, ("exhaust", 1))):
        c = _cam_point(f_sign)
        pieces = [_disc_x(f"{name}_cam_shaft", 0.011, -0.105, CAM_CHAIN_X + 0.006, c, 24)]
        # Each lobe is phased so its nose meets the valve at that valve's peak lift.
        # The cam turns at half crank speed in the crank's direction (+X), so at
        # crank angle 0 the nose sits PEAK/2 behind the valve direction.
        to_valve = -_valve_axis(f_sign)
        for k in range(2):
            peak = PEAK_LIFT_CRANK_DEG[name] + PHASE[k]
            nose = Matrix.Rotation(-math.radians(peak / 2), 3, "X") @ to_valve
            for s in (-1, 1):
                pieces.append(_lobe(f"{name}_lobe_{k}_{s}", c, CYL_X[k] + s * 0.0165, nose))
        pieces = [geom.material(p, _steel()) for p in pieces]
        pieces.append(geom.material(gear(f"{name}_cam_sprocket", 36, 0.038, 0.008, c, CAM_CHAIN_X),
                                    _steel()))
        cam = geom.join(pieces, f"{name}_camshaft")
        geom.smooth(cam, 35)
        parts.register(cam, SYSTEM, idx, f"{name}_camshaft", f"{name.title()} camshaft",
                       pivot=tuple(c), explode_dir=tuple(AXIS * 1.0 + FWD * f_sign * 0.5), explode_dist=0.35,
                       rotation_axis="1,0,0", speed_ratio=0.5, sprocket_teeth=36,
                       peak_lift_crank_deg=PEAK_LIFT_CRANK_DEG[name], lobe_lift_mm=LOBE_LIFT * 1000,
                       assumed="Lobe profile, lift and phasing")


def _valve_axis(f_sign):
    """Valve stem direction: leans from the cylinder axis towards its camshaft."""
    ang = math.radians(11.0) * f_sign
    return (AXIS * math.cos(ang) + FWD * math.sin(ang)).normalized()


def _valves():
    idx = 26
    for k in range(2):
        for name, f_sign, head_r in (("intake", -1, 0.0155), ("exhaust", 1, 0.0135)):
            pieces = []
            ax = _valve_axis(f_sign)
            for s in (-1, 1):
                # Heads sit inside the 83 mm bore (offsets 16.5 mm across, 20 mm fore-aft).
                x = CYL_X[k] + s * 0.0165
                seat = C + AXIS * (DECK + 0.004) + FWD * (0.020 * f_sign) + Vector((x, 0, 0))
                head = geom.cylinder_between(f"{name}_{k}_{s}_head", seat, seat + ax * 0.003, head_r, segments=24)
                stem = geom.cylinder_between(f"{name}_{k}_{s}_stem", seat, seat + ax * 0.074, 0.0028, segments=10)
                bucket = geom.cylinder_between(f"{name}_{k}_{s}_bucket", seat + ax * 0.062, seat + ax * 0.078,
                                               0.0135, segments=20)
                coils = []
                for i in range(64):
                    a = 2 * math.pi * 5 * i / 63
                    p1 = ax.cross(Vector((1, 0, 0))).normalized()
                    p2 = ax.cross(p1)
                    coils.append(tuple(seat + ax * (0.030 + 0.030 * i / 63) + (p1 * math.cos(a) + p2 * math.sin(a)) * 0.0105))
                spring = geom.tube(f"{name}_{k}_{s}_spring", coils, 0.0014, segments=6, smooth=False)
                pieces += [geom.material(head, materials.get("stainless_steel")),
                           geom.material(stem, materials.get("stainless_steel")),
                           geom.material(bucket, _steel()),
                           geom.material(spring, materials.get("zinc_steel"))]
            side = "right" if k == 0 else "left"
            v = geom.join(pieces, f"valves_{name}_{side}")
            geom.smooth(v, 40)
            parts.register(v, SYSTEM, idx, f"valves_{name}_{side}", f"{name.title()} valves, {side} cylinder",
                           pivot=tuple(C + AXIS * (DECK + 0.04) + Vector((CYL_X[k], 0, 0))),
                           explode_dir=tuple(ax), explode_dist=0.25,
                           lift_axis_gltf=",".join(f"{c:.4f}" for c in (ax.x, ax.z, -ax.y)),
                           head_diameter_mm=round(head_r * 2000, 1),
                           assumed="Valve sizes and angles")
            idx += 1


def _cam_chain():
    """Cam chain around the crank sprocket and both cam sprockets, on the left."""
    pts = (geom.circle_points(C.y, C.z, 0.024, 24) + geom.circle_points(_cam_point(-1).y, _cam_point(-1).z, 0.042, 36)
           + geom.circle_points(_cam_point(1).y, _cam_point(1).z, 0.042, 36))
    hull = geom.convex_hull(pts)
    loop = [(CAM_CHAIN_X, y, z) for y, z in hull]
    chain = geom.tube("cam_chain", loop, 0.004, segments=8, smooth=False, cyclic=True)
    geom.smooth(chain, 40)
    parts.register(chain, SYSTEM, 30, "cam_chain", "Cam chain", materials.get("chain_steel"),
                   pivot=(CAM_CHAIN_X, *((C + _cam_point(1)) / 2).yz), explode_dir=(1, 0, 0), explode_dist=0.20,
                   assumed="Shown as a band; route without guides")


# ---------------------------------------------------------------- clutch, gearbox, balancer

def _clutch():
    pieces = []
    basket = geom.revolve("clutch_basket", [(0.0, -0.118), (0.082, -0.118), (0.082, -0.074), (0.079, -0.074),
                                            (0.079, -0.114), (0.0, -0.114)], segments=64, axis="X")
    geom.transform(basket, location=tuple(CLUTCH))
    pieces.append(geom.material(basket, materials.get("cast_aluminium")))
    pieces.append(geom.material(gear("primary_driven_gear", 88, 0.134 * 88 / 130, 0.014, CLUTCH, PRIMARY_X),
                                _steel()))
    x = -0.109
    for i in range(13):
        friction = i % 2 == 0
        r_out, r_in = (0.077, 0.055) if friction else (0.071, 0.045)
        ring = geom.revolve(f"clutch_plate_{i}", [(r_in, 0.0), (r_out, 0.0), (r_out, 0.0026), (r_in, 0.0026)],
                            segments=48, axis="X", closed_profile=True)
        geom.transform(ring, location=(x, CLUTCH.y, CLUTCH.z))
        pieces.append(geom.material(ring, materials.get("friction_plate" if friction else "forged_steel")))
        x += 0.0029
    pressure = _disc_x("pressure_plate", 0.072, -0.074, -0.068, CLUTCH, 48)
    pieces.append(geom.material(pressure, materials.get("cast_aluminium")))
    clutch = geom.join(pieces, "clutch")
    geom.smooth(clutch, 35)
    parts.register(clutch, SYSTEM, 31, "clutch", "Wet multi-plate clutch and primary driven gear",
                   pivot=tuple(CLUTCH), explode_dir=(-1, 0, 0), explode_dist=0.35,
                   spec=refs.DATA["drivetrain"]["clutch"], primary_teeth=88, friction_plates=7,
                   rotation_axis="1,0,0", speed_ratio=round(42 / 88, 4),
                   assumed="Plate count and sizes")


def _gearbox():
    centre_dist = (OUTPUT - CLUTCH).length
    ratios = refs.DATA["drivetrain"]["gear_ratios"]
    order = {2: -0.055, 6: -0.035, 3: -0.015, 4: 0.005, 5: 0.025, 1: 0.045}   # X position per gear
    main, counter = [], []
    for g in ratios:
        driven, drive = (int(t) for t in g["teeth"].split("/"))
        total = driven + drive
        x = order[g["gear"]]
        main.append(gear(f"main_gear_{g['gear']}", drive, centre_dist * drive / total, 0.011, CLUTCH, x))
        counter.append(gear(f"counter_gear_{g['gear']}", driven, centre_dist * driven / total, 0.011, OUTPUT, x))
    main.append(_disc_x("mainshaft", 0.011, -0.118, 0.068, CLUTCH, 24))
    counter.append(_disc_x("countershaft", 0.0125, -0.068, refs.CHAIN_X + 0.010, OUTPUT, 24))
    for name, idx, pieces, centre, title in (("mainshaft", 32, main, CLUTCH, "Mainshaft (input) with gears"),
                                             ("countershaft", 33, counter, OUTPUT,
                                              "Countershaft (output) with gears")):
        shaft = geom.join([geom.material(p, _steel()) for p in pieces], name)
        geom.smooth(shaft, 35)
        parts.register(shaft, SYSTEM, idx, name, title, pivot=tuple(centre),
                       explode_dir=(0, 1 if name == "countershaft" else 0.3, 0.8), explode_dist=0.30,
                       rotation_axis="1,0,0", gears=6,
                       ratios=", ".join(f"{g['gear']}:{g['teeth']}" for g in ratios),
                       centre_distance_mm=round(centre_dist * 1000, 1),
                       assumed="Gear widths, X positions and tooth form")


def _balancer():
    pieces = [_disc_x("balancer_shaft", 0.012, -0.075, 0.100, BALANCER, 24)]
    pieces.append(gear("balancer_gear", 40, 0.050, 0.010, BALANCER, BALANCE_X))
    for x in (-0.088, 0.088):
        outline = [(0.0, 0.0)] + [(0.040 * math.cos(a), 0.040 * math.sin(a))
                                  for a in [math.pi * (0.15 + 0.7 * i / 16) for i in range(17)]]
        w = geom.slab(f"balancer_weight_{x}", outline, 0.0, 0.020)
        for v in w.data.vertices:
            ly, lz, lx = v.co
            v.co = (x + lx, BALANCER.y + ly, BALANCER.z + lz)
        w.data.update()
        geom.recalc_normals(w)
        geom.triangulate(w)
        pieces.append(w)
    bal = geom.join([geom.material(p, _steel()) for p in pieces], "balancer")
    geom.smooth(bal, 35)
    parts.register(bal, SYSTEM, 34, "balancer", "Balancer shaft", pivot=tuple(BALANCER),
                   explode_dir=(0, -1, -0.5), explode_dist=0.25, rotation_axis="1,0,0", speed_ratio=-1.0,
                   assumed="Position (100 mm ahead of the crank) and weight shape")
