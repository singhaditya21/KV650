"""SYS-G touring accessories for the configurator: panniers, top case, engine guards, fog lamps.

These follow Kawasaki's genuine Versys 650 range in kind and capacity (28 L
panniers, a 47 L top case, engine guards and an LED fog lamp kit), but their
shapes are generic: no reference photos of the accessories were used, and no
logos are modelled. The web app hides them until they are chosen.

Placement is set from the built bike's extents so each item clears its
neighbours (checked in the viewer):
- panniers sit outboard of the tail at X +-0.175-0.335, above the muffler
  (top Z 0.39) and behind the passenger pegs (Y 0.584);
- the top case sits on a carrier plate above the tail cowl (top Z 1.011);
- the engine guards loop outside the side panels (X 0.227) and radiator
  (X 0.184) and stay behind the front tyre at full lock and full compression;
- the fog lamps hang off the guards' front bends.

Lid panels use the bodywork paint, so the panniers and top case follow the
colourway the configurator picks.
"""

import math

from mathutils import Vector

from kv650 import geom, materials, parts
from kv650.surface import pod

SYSTEM = "SYS-G"
SIDES = (("right", -1.0), ("left", 1.0))     # rider's left is +X


def build():
    _panniers()
    _pannier_rails()
    _top_case()
    _top_case_carrier()
    _engine_guards()
    _fog_lamps()


def _paint():
    from parts.bodywork import grey
    return grey()


def _shell():
    return materials.get("plastic_black_textured")


def _frame_black():
    return materials.get("satin_black_frame")


# Pannier side profile (Y, Z top, Z bottom) with its half-depth across X; the
# lower front corner is cut back to keep the passenger's heel clear.
PANNIER = [(0.625, 0.835, 0.610, 0.060), (0.665, 0.858, 0.545, 0.076),
           (0.780, 0.866, 0.505, 0.080), (0.920, 0.866, 0.505, 0.080),
           (1.000, 0.858, 0.525, 0.077), (1.035, 0.838, 0.565, 0.062)]
PANNIER_X = 0.255                            # centre of the case, each side


def _panniers():
    for idx, (name, s) in enumerate(SIDES, start=1):
        cx = s * PANNIER_X
        body = pod(f"pannier_body_{name}", PANNIER, e_top=5.0, e_bottom=5.0)
        geom.transform(body, location=(cx, 0.0, 0.0))
        geom.material(body, _shell())
        geom.smooth(body, 50)
        # Colour-matched lid panel on the outer face, inset from the edges.
        panel_stations = [(y, zt - 0.040, zb + 0.050, 0.0) for y, zt, zb, _ in PANNIER[1:-1]]
        panel = pod(f"pannier_panel_{name}", [(y, zt, zb, 0.010) for y, zt, zb, _ in panel_stations],
                    e_top=4.0, e_bottom=4.0)
        geom.transform(panel, location=(cx + s * 0.074, 0.0, 0.0))
        geom.material(panel, _paint())
        geom.smooth(panel, 50)
        # Lid seal: a rubber band around the case where the lid meets the body.
        seal_x = cx + s * 0.030
        loop = [(seal_x, 0.640, 0.852), (seal_x, 0.990, 0.852), (seal_x, 1.030, 0.800),
                (seal_x, 1.030, 0.600), (seal_x, 0.990, 0.522), (seal_x, 0.700, 0.510),
                (seal_x, 0.640, 0.560), (seal_x, 0.628, 0.720)]
        seal = geom.material(geom.tube(f"pannier_seal_{name}", loop, 0.0035, segments=8, cyclic=True,
                                       caps=False), materials.get("rubber"))
        # Carry handle on top and a keyed latch on the outer face.
        handle = geom.material(geom.tube(f"pannier_handle_{name}", [
            (cx, 0.770, 0.864), (cx, 0.790, 0.885), (cx, 0.870, 0.885), (cx, 0.890, 0.864)],
            0.007, segments=10), _shell())
        latch = geom.material(geom.box(f"pannier_latch_{name}", (0.012, 0.060, 0.030),
                                       center=(cx + s * 0.080, 0.840, 0.800)), materials.get("black_anodised"))
        lock = geom.material(geom.cylinder(f"pannier_lock_{name}", 0.008, 0.006, segments=20, axis="X",
                                           center=(cx + s * 0.087, 0.840, 0.800)), materials.get("chrome"))
        reflector = geom.material(geom.box(f"pannier_reflector_{name}", (0.040, 0.006, 0.050),
                                           center=(cx, 1.036, 0.700)), materials.get("lens_red"))
        case = geom.join([body, panel, seal, handle, latch, lock, reflector], f"pannier_{name}")
        parts.register(case, SYSTEM, idx, f"pannier_{name}", f"Pannier, 28 L, {name}",
                       pivot=(cx, 0.83, 0.69), explode_dir=(s, 0.2, 0.1), explode_dist=0.30,
                       accessory=True, capacity_l=28, max_load_kg=5,
                       spec="Hard pannier with colour-matched lid panel, keyed latch",
                       assumed="Case shape and size (capacity and fit from Kawasaki's range)")


def _pannier_rails():
    pieces = []
    for name, s in SIDES:
        x = s * 0.168
        loop = [(s * 0.140, 0.560, 0.790), (x, 0.660, 0.825), (x, 0.990, 0.840), (x, 1.025, 0.790),
                (x, 1.020, 0.600), (x, 0.940, 0.535), (x, 0.700, 0.560), (s * 0.140, 0.590, 0.640)]
        pieces.append(geom.tube(f"rail_{name}", loop, 0.009, segments=12))
        # Two mounting tabs per side, where the rail meets the rear frame.
        for y, z in ((0.560, 0.790), (0.590, 0.640)):
            pieces.append(geom.box(f"rail_tab_{name}_{y}", (0.030, 0.024, 0.024), center=(s * 0.140, y, z)))
    # Cross tube behind the rear fender ties the two sides together.
    pieces.append(geom.tube("rail_cross", [(-0.168, 1.020, 0.620), (0.0, 1.050, 0.610),
                                           (0.168, 1.020, 0.620)], 0.008, segments=12))
    rails = geom.join([geom.material(p, _frame_black()) for p in pieces], "pannier_rails")
    geom.smooth(rails, 40)
    parts.register(rails, SYSTEM, 3, "pannier_rails", "Pannier mounting rails",
                   pivot=(0.0, 0.80, 0.70), explode_dir=(0, 0.6, -0.4), explode_dist=0.20,
                   accessory=True, spec="Tubular steel, satin black, bolts to the rear frame",
                   assumed="Rail routing and mount points")


# Top case plan (Y, Z top, Z bottom) with its half-width across X.
TOP_CASE = [(0.745, 1.265, 1.075, 0.160), (0.785, 1.305, 1.060, 0.188),
            (0.900, 1.325, 1.055, 0.200), (1.020, 1.315, 1.055, 0.198),
            (1.100, 1.280, 1.060, 0.184), (1.130, 1.225, 1.075, 0.150)]


def _top_case():
    body = pod("top_case_body", TOP_CASE, e_top=4.0, e_bottom=5.0)
    geom.material(body, _shell())
    geom.smooth(body, 50)
    lid = pod("top_case_panel", [(y, zt + 0.006, zt - 0.006, hw - 0.045) for y, zt, _, hw in TOP_CASE[1:-1]],
              e_top=3.0, e_bottom=3.0)
    geom.material(lid, _paint())
    geom.smooth(lid, 50)
    seal = geom.material(geom.tube("top_case_seal", [
        (0.0, 0.752, 1.180), (0.165, 0.770, 1.180), (0.200, 0.900, 1.180), (0.198, 1.020, 1.180),
        (0.170, 1.120, 1.180), (0.0, 1.138, 1.180), (-0.170, 1.120, 1.180), (-0.198, 1.020, 1.180),
        (-0.200, 0.900, 1.180), (-0.165, 0.770, 1.180)], 0.0035, segments=8, cyclic=True, caps=False),
        materials.get("rubber"))
    reflector = geom.material(geom.box("top_case_reflector", (0.200, 0.006, 0.035),
                                       center=(0.0, 1.136, 1.150)), materials.get("lens_red"))
    lock = geom.material(geom.cylinder("top_case_lock", 0.009, 0.008, segments=20, axis="Y",
                                       center=(0.0, 1.137, 1.215)), materials.get("chrome"))
    case = geom.join([body, lid, seal, reflector, lock], "top_case")
    parts.register(case, SYSTEM, 4, "top_case", "Top case, 47 L",
                   pivot=(0.0, 0.94, 1.19), explode_dir=(0, 0.3, 1), explode_dist=0.30,
                   accessory=True, capacity_l=47, max_load_kg=5,
                   spec="Holds a full-face helmet; colour-matched lid panel, rear reflector",
                   assumed="Case shape and size (capacity from Kawasaki's range)")


def _top_case_carrier():
    plate = geom.box("carrier_plate", (0.240, 0.300, 0.010), center=(0.0, 0.930, 1.042))
    geom.bevel(plate, 0.003, segments=2)
    pieces = [plate]
    for name, s in SIDES:
        pieces.append(geom.tube(f"carrier_strut_front_{name}", [(s * 0.115, 0.815, 1.040), (s * 0.150, 0.780, 0.960),
                                                                (s * 0.140, 0.760, 0.880)], 0.008, segments=12))
        pieces.append(geom.tube(f"carrier_strut_rear_{name}", [(s * 0.115, 1.050, 1.040), (s * 0.150, 1.010, 0.950),
                                                               (s * 0.135, 0.980, 0.860)], 0.008, segments=12))
    carrier = geom.join([geom.material(p, _frame_black()) for p in pieces], "top_case_carrier")
    geom.smooth(carrier, 40)
    parts.register(carrier, SYSTEM, 5, "top_case_carrier", "Top case carrier and base plate",
                   pivot=(0.0, 0.93, 1.00), explode_dir=(0, 0.5, 1), explode_dist=0.15,
                   accessory=True, spec="Steel carrier with a quick-release base plate",
                   assumed="Carrier shape and mount points")


def _guard_path(s):
    """One side's guard loop: upper frame mount, out round the engine's front, lower mount."""
    return [(s * 0.105, -0.120, 0.665), (s * 0.200, -0.170, 0.650), (s * 0.248, -0.230, 0.600),
            (s * 0.258, -0.290, 0.505), (s * 0.245, -0.270, 0.400), (s * 0.190, -0.200, 0.340),
            (s * 0.125, -0.150, 0.330)]


def _engine_guards():
    pieces = []
    for name, s in SIDES:
        pieces.append(geom.tube(f"guard_{name}", _guard_path(s), 0.0127, segments=16))
        for p in (_guard_path(s)[0], _guard_path(s)[-1]):
            pieces.append(geom.cylinder(f"guard_mount_{name}_{p[2]}", 0.016, 0.022, segments=16,
                                        axis="X", center=(p[0] - s * 0.008, p[1], p[2])))
        # Rubber bump stop on the outermost point.
        pieces.append(geom.material(geom.cylinder(f"guard_bumper_{name}", 0.018, 0.030, segments=16, axis="X",
                                                  center=(s * 0.262, -0.262, 0.455)), materials.get("rubber")))
    guards = geom.join([p if p.data.materials else geom.material(p, _frame_black()) for p in pieces],
                       "engine_guards")
    geom.smooth(guards, 40)
    parts.register(guards, SYSTEM, 6, "engine_guards", "Engine guards, left and right",
                   pivot=(0.0, -0.20, 0.50), explode_dir=(0, -1, 0.2), explode_dist=0.25,
                   accessory=True, tube_mm=25.4,
                   spec="25.4 mm steel tube, satin black, rubber bump stops",
                   assumed="Tube routing and mount points")


def _fog_lamps():
    pieces = []
    for name, s in SIDES:
        c = Vector((s * 0.262, -0.338, 0.520))
        # Housing: (radius, axial) with the back at c and the open front 56 mm forward (-Y).
        body = geom.revolve(f"fog_body_{name}", [(0.0, 0.0), (0.022, -0.004), (0.034, -0.018),
                                                (0.036, -0.050), (0.031, -0.056)], segments=32, axis="Y")
        geom.transform(body, location=c)
        geom.material(body, materials.get("black_anodised"))
        lens = geom.cylinder(f"fog_lens_{name}", 0.029, 0.004, segments=32, axis="Y",
                             center=tuple(c + Vector((0, -0.053, 0))))
        geom.material(lens, materials.led("fog", "#fff4e0", 3.0))
        bracket = geom.cylinder_between(f"fog_bracket_{name}", c + Vector((0, -0.010, -0.020)),
                                        Vector((s * 0.258, -0.292, 0.505)), 0.007, segments=12)
        geom.material(bracket, _frame_black())
        pieces += [body, lens, bracket]
    lamps = geom.join(pieces, "fog_lamps")
    geom.smooth(lamps, 40)
    parts.register(lamps, SYSTEM, 7, "fog_lamps", "LED fog lamps, pair",
                   pivot=(0.0, -0.35, 0.52), explode_dir=(0, -1, 0.3), explode_dist=0.25,
                   accessory=True, requires="SYS-G_06_engine_guards",
                   spec="LED, about 10 W each, on brackets off the engine guards",
                   assumed="Lamp size and power")
