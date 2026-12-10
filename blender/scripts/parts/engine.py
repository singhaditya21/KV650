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

from kv650 import geom, materials, parts, refs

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


# ---------------------------------------------------------------- side covers

def _dome_x(name, r_base, r_top, depth, x_base, out, centre):
    """Revolved cover dome on an X axis. out = -1 bulges to the right (-X), +1 to the left."""
    prof = [(0.0, 0.0), (r_base, 0.0), (r_base, depth * 0.35), (r_top + 0.012, depth * 0.85),
            (r_top, depth), (0.0, depth)]
    dome = geom.revolve(name, [(r, out * a) for r, a in prof], segments=64, axis="X")
    geom.transform(dome, location=(x_base, centre[0], centre[1]))
    return dome


def _bolt_ring(prefix, centre, x, r, count, start_deg=0.0):
    bolts = []
    for k in range(count):
        a = math.radians(start_deg + 360.0 * k / count)
        bolts.append(geom.cylinder(f"{prefix}_bolt_{k}", 0.0055, 0.008, segments=6,
                                   center=(x, centre[0] + r * math.cos(a), centre[1] + r * math.sin(a))))
    return bolts


def _clutch_cover():
    """Right-side clutch cover: a domed cover with the eight-spike star pattern (photo)."""
    cy, cz = refs.CLUTCH
    x0 = CASE_RIGHT - 0.012
    # Right crankcase cover plate: hull around the clutch and the crank end.
    outline = geom.convex_hull(geom.circle_points(cy, cz, 0.100, 40)
                               + geom.circle_points(refs.CRANK[0], refs.CRANK[1], 0.072, 32))
    plate = geom.prism("right_cover_plate", outline, CASE_RIGHT - 0.006, 0.012)
    geom.bevel(plate, 0.004, segments=2, angle_deg=40)
    geom.apply_modifiers(plate)
    dome = _dome_x("clutch_dome", 0.0915, 0.066, 0.034, x0, -1, (cy, cz))
    pieces = [geom.material(plate, _black()), geom.material(dome, _black())]
    # Star pattern: eight tapered spikes on the dome face.
    face_x = x0 - 0.034
    for k in range(8):
        a = math.radians(22.5 + 45.0 * k)
        radial = Vector((0, math.cos(a), math.sin(a)))
        tangent = Vector((0, -math.sin(a), math.cos(a)))
        base, tip = 0.020, 0.078
        pts = [Vector((face_x, cy, cz)) + radial * base + tangent * 0.007,
               Vector((face_x, cy, cz)) + radial * tip,
               Vector((face_x, cy, cz)) + radial * base - tangent * 0.007]
        verts = [tuple(p) for p in pts] + [tuple(p + Vector((-0.003, 0, 0))) for p in pts]
        spike = geom.mesh_object(f"clutch_spike_{k}", verts, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1),
                                                              (1, 4, 5, 2), (2, 5, 3, 0)])
        pieces.append(geom.material(spike, _black()))
    hardware = _bolt_ring("clutch", (cy, cz), x0 - 0.004, 0.096, 10, 9.0)
    # Oil level window and filler cap below the cover, crank end plug ahead of it (photo).
    window = geom.cylinder("oil_window", 0.012, 0.006, segments=24, center=(CASE_RIGHT - 0.014, 0.0195, 0.3435))
    filler = geom.cylinder("oil_filler", 0.016, 0.012, segments=24, center=(CASE_RIGHT - 0.016, 0.105, 0.411))
    plug = geom.cylinder("crank_plug", 0.017, 0.010, segments=24, center=(CASE_RIGHT - 0.016, *refs.CRANK))
    pieces += [geom.material(b, materials.get("zinc_steel")) for b in hardware]
    pieces.append(geom.material(window, materials.get("glass_clear")))
    pieces += [geom.material(o, _black()) for o in (filler, plug)]
    cover = geom.join(pieces, "clutch_cover")
    geom.smooth(cover, 35)
    parts.register(cover, SYSTEM, 5, "clutch_cover", "Clutch cover, right side",
                   pivot=(x0, cy, cz), explode_dir=(-1, 0, 0), explode_dist=0.20,
                   spec=refs.DATA["drivetrain"]["clutch"],
                   assumed="Dome depth and spike shape")


def _left_cover():
    """Left-side cover over the generator on the crank end (diagram E1431)."""
    cy, cz = refs.CRANK
    x0 = CASE_LEFT + 0.004
    dome = _dome_x("generator_dome", 0.080, 0.058, 0.032, x0, 1, (cy, cz))
    pieces = [geom.material(dome, _black())]
    pieces += [geom.material(b, materials.get("zinc_steel"))
               for b in _bolt_ring("generator", (cy, cz), x0 + 0.004, 0.085, 8, 0.0)]
    cover = geom.join(pieces, "left_cover")
    geom.smooth(cover, 35)
    parts.register(cover, SYSTEM, 6, "generator_cover", "Generator cover, left side",
                   pivot=(x0, cy, cz), explode_dir=(1, 0, 0), explode_dist=0.20,
                   assumed="Size and depth (no left-side photo)")


def _sprocket_cover():
    """Left cover over the front sprocket (diagram E1431, part 14026)."""
    oy, oz = refs.OUTPUT_SHAFT
    outline = geom.convex_hull(geom.circle_points(oy, oz, 0.060, 32)
                               + geom.circle_points(oy - 0.070, oz + 0.040, 0.030, 16)
                               + geom.circle_points(oy - 0.040, oz - 0.055, 0.025, 16))
    x = refs.CHAIN_X + 0.022
    cover = geom.prism("sprocket_cover", outline, x, 0.006)
    geom.bevel(cover, 0.003, segments=2)
    geom.apply_modifiers(cover)
    geom.smooth(cover, 35)
    parts.register(cover, SYSTEM, 7, "sprocket_cover", "Front sprocket cover",
                   _black(), pivot=(x, oy, oz), explode_dir=(1, 0, 0.3), explode_dist=0.18,
                   assumed="Outline (no left-side photo)")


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
