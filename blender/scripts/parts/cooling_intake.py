"""SYS-D cooling and intake: radiator, fan, coolant hoses, airbox, throttle bodies.

Layout from Kawasaki's parts diagrams (E3032 radiator, E3037 water pipes,
E1130 air cleaner, E1530 fuel injection; local reference only): a wide
rectangular radiator on the frame's down pipes with the fan shroud on its back
face; the airbox under the tank, its lower case feeding two throttle bodies
that run down to the intake ports at the back of the head. Throttle body bore
(38 mm) is from the spec sheet.

Placement is solved for clearance rather than measured (the photos only show
the radiator core through the side shroud):
  - radiator leans back 25 degrees, parallel to the fork; its bottom edge stays
    307 mm from the front axle with the fork fully compressed (150 mm travel,
    300 mm tyre radius);
  - the fan's back face clears the head cover by about 6 mm;
  - the airbox fits between the frame's main pipes, behind the head cover and
    ahead of the upper cross tube and the shock's upper eye.
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, materials, parts, refs

SYSTEM = "SYS-D"
RAD_CENTRE = Vector((0.0, -0.325, 0.660))
RAD_TILT = math.radians(25.0)
RAD_W, RAD_H, RAD_T = 0.300, 0.200, 0.032        # core width, height, thickness (estimates)
TANK_W = 0.026

# Engine reference points (match parts/engine.py).
CRANK = Vector((0.0, *refs.CRANK))
CYL_TILT = math.radians(refs.CYLINDER_TILT_DEG)
CYL_AXIS = Vector((0.0, -math.sin(CYL_TILT), math.cos(CYL_TILT)))
CYL_FWD = Vector((0.0, -math.cos(CYL_TILT), -math.sin(CYL_TILT)))
PITCH = 0.093

AIRBOX_X, AIRBOX_Y, AIRBOX_Z = 0.095, (-0.120, 0.060), (0.690, 0.830)


def build():
    _radiator()
    _fan()
    _hoses()
    _airbox()
    _throttle_bodies()
    _intake_duct()


def _on_radiator(obj):
    """Place an object built in radiator space (X across, Z up the core, -Y forwards)."""
    m = Matrix.Translation(RAD_CENTRE) @ Matrix.Rotation(-RAD_TILT, 4, "X")
    obj.data.transform(m)
    obj.data.update()
    return obj


def _rad_point(x, y, z):
    return RAD_CENTRE + Matrix.Rotation(-RAD_TILT, 3, "X") @ Vector((x, y, z))


def _cyl_point(d, f, x=0.0):
    return CRANK + CYL_AXIS * d + CYL_FWD * f + Vector((x, 0, 0))


# ---------------------------------------------------------------- cooling

def _radiator():
    core = geom.box("radiator_core", (RAD_W, RAD_T, RAD_H))
    pieces = [geom.material(core, materials.get("radiator_core"))]
    # Vertical tubes on the front face (fins come later as a normal map).
    for k in range(48):
        x = -RAD_W / 2 + (k + 0.5) * RAD_W / 48
        tube = geom.box(f"radiator_tube_{k}", (0.0022, 0.004, RAD_H - 0.012), center=(x, -RAD_T / 2 - 0.001, 0))
        pieces.append(geom.material(tube, materials.get("radiator_core")))
    plastic = materials.get("plastic_black_textured")
    for s in (-1, 1):
        tank = geom.box(f"radiator_tank_{s}", (TANK_W, RAD_T + 0.010, RAD_H + 0.012),
                        center=(s * (RAD_W / 2 + TANK_W / 2), 0, 0))
        geom.bevel(tank, 0.006, segments=3)
        geom.apply_modifiers(tank)
        pieces.append(geom.material(tank, plastic))
        # Mounting tabs top and bottom, towards the frame's down pipes (diagram E3032).
        for z in (RAD_H / 2 + 0.010, -RAD_H / 2 - 0.010):
            tab = geom.box(f"radiator_tab_{s}_{z:.2f}", (0.018, 0.012, 0.022),
                           center=(s * (RAD_W / 2 + 0.006), RAD_T / 2 + 0.004, z))
            pieces.append(geom.material(tab, materials.get("black_anodised")))
    for z in (RAD_H / 2 + 0.006, -RAD_H / 2 - 0.006):
        rail = geom.box(f"radiator_rail_{z:.2f}", (RAD_W, RAD_T + 0.004, 0.010), center=(0, 0, z))
        pieces.append(geom.material(rail, materials.get("radiator_core")))
    # Filler neck and cap on the right-hand tank top.
    neck = geom.cylinder("radiator_neck", 0.014, 0.022, segments=24, axis="Z",
                         center=(-(RAD_W / 2 + TANK_W / 2), 0, RAD_H / 2 + 0.017))
    cap = geom.cylinder("radiator_cap", 0.021, 0.010, segments=24, axis="Z",
                        center=(-(RAD_W / 2 + TANK_W / 2), 0, RAD_H / 2 + 0.032))
    pieces += [geom.material(neck, materials.get("black_anodised")),
               geom.material(cap, materials.get("zinc_steel"))]
    rad = geom.join(pieces, "radiator")
    _on_radiator(rad)
    geom.smooth(rad, 30)
    parts.register(rad, SYSTEM, 13, "radiator", "Radiator", pivot=tuple(RAD_CENTRE),
                   explode_dir=(0, -1, 0.3), explode_dist=0.30,
                   spec=refs.DATA["engine"]["type"].split(", ")[-1].capitalize(),
                   assumed="Core size and exact position (hidden behind the side shrouds)")


def _fan():
    """Fan in a shroud on the radiator's back face, a little left of centre."""
    x0, r = 0.050, 0.082
    shroud_t = 0.010
    ring = geom.revolve("fan_shroud", [(r - 0.004, 0.0), (r + 0.012, 0.0), (r + 0.012, 0.030),
                                       (r - 0.004, 0.030)], segments=48, axis="Y", closed_profile=True)
    plate = geom.box("fan_plate", (2 * r + 0.040, shroud_t, 2 * r + 0.020), center=(0, 0.002, 0))
    geom.boolean_difference(plate, [geom.cylinder("fan_hole", r, 0.05, segments=48, axis="Y")])
    hub = geom.cylinder("fan_motor", 0.030, 0.040, segments=32, axis="Y", center=(0, 0.022, 0))
    pieces = [geom.material(o, materials.get("plastic_black_textured")) for o in (ring, plate)]
    pieces.append(geom.material(hub, materials.get("black_anodised")))
    fan = geom.join(pieces, "radiator_fan")
    geom.transform(fan, location=(x0, RAD_T / 2 + 0.004, 0))
    _on_radiator(fan)
    geom.smooth(fan, 35)
    parts.register(fan, SYSTEM, 14, "radiator_fan", "Radiator fan shroud and motor",
                   pivot=tuple(_rad_point(x0, RAD_T / 2 + 0.02, 0)), explode_dir=(0, 1, 0.2),
                   explode_dist=0.15, switch_on_c=95, switch_off_c=91,
                   assumed="Fan size and its position on the core")

    # The rotor is its own part so the web app can spin it about the motor's axis.
    # Five blades, each pitched 28 degrees about its own span so the spin reads clearly.
    rotor_pieces = [geom.material(geom.cylinder("fan_rotor_hub", 0.022, 0.016, segments=32, axis="Y",
                                                center=(0, 0.004, 0)), materials.get("plastic_black_textured"))]
    for k in range(5):
        a = 2 * math.pi * k / 5
        blade = geom.box(f"fan_blade_{k}", (0.030, 0.0025, r - 0.026))
        geom.transform(blade, rotation_deg=(0, 0, 28))
        geom.transform(blade, rotation_deg=(0, math.degrees(a), 0),
                       location=(0.5 * (r + 0.016) * math.sin(a), 0.010, 0.5 * (r + 0.016) * math.cos(a)))
        rotor_pieces.append(geom.material(blade, materials.get("plastic_black_textured")))
    rotor = geom.join(rotor_pieces, "radiator_fan_rotor")
    geom.transform(rotor, location=(x0, RAD_T / 2 + 0.004, 0))
    _on_radiator(rotor)
    geom.smooth(rotor, 35)
    axis = Matrix.Rotation(-RAD_TILT, 3, "X") @ Vector((0.0, 1.0, 0.0))     # motor shaft, along the core's normal
    parts.register(rotor, SYSTEM, 35, "radiator_fan_rotor", "Radiator fan rotor (5 blades)",
                   pivot=tuple(_rad_point(x0, RAD_T / 2 + 0.014, 0)), explode_dir=(0, 1, 0.2),
                   explode_dist=0.22, fan_rpm=2400,
                   spin_axis_gltf=",".join(f"{c:.4f}" for c in (axis.x, axis.z, -axis.y)),
                   assumed="Blade count, pitch and fan speed")


def _hoses():
    """Upper hose to the thermostat on the head, lower hose to the water pump (diagram E3037)."""
    top_right = _rad_point(-(RAD_W / 2 + TANK_W / 2), RAD_T / 2 + 0.010, RAD_H / 2 - 0.020)
    thermostat = _cyl_point(0.285, 0.055, -0.020)
    bottom_left = _rad_point(RAD_W / 2 + TANK_W / 2, RAD_T / 2 + 0.010, -RAD_H / 2 + 0.020)
    water_pump = Vector((0.118, -0.200, 0.380))
    upper = geom.tube("hose_upper", [tuple(top_right), tuple(top_right + Vector((0.02, 0.04, 0.02))),
                                     tuple(thermostat + Vector((0, -0.03, 0.01))), tuple(thermostat)],
                      0.014, segments=16)
    lower = geom.tube("hose_lower", [tuple(bottom_left), tuple(bottom_left + Vector((0.01, 0.04, -0.03))),
                                     (0.130, -0.270, 0.430), tuple(water_pump)], 0.014, segments=16)
    pump = geom.cylinder("water_pump", 0.040, 0.030, segments=32, center=tuple(water_pump + Vector((0.010, 0, 0))))
    pieces = [geom.material(upper, materials.get("rubber")), geom.material(lower, materials.get("rubber")),
              geom.material(pump, materials.get("engine_black"))]
    hoses = geom.join(pieces, "coolant_hoses")
    geom.smooth(hoses, 50)
    parts.register(hoses, SYSTEM, 15, "coolant_hoses", "Coolant hoses and water pump cover",
                   pivot=tuple(water_pump), explode_dir=(0.5, -1, 0), explode_dist=0.20,
                   assumed="Routing, thermostat and water pump positions")


# ---------------------------------------------------------------- intake

def _airbox():
    """Airbox between the main pipes, under the tank: lower case plus a domed cover."""
    (y0, y1), (z0, z1) = AIRBOX_Y, AIRBOX_Z
    yc = (y0 + y1) / 2
    w, depth = 2 * AIRBOX_X, y1 - y0
    outline = [(x, y + yc) for x, y in _rounded_rect(w, depth, 0.025)]
    z_split = z0 + 0.065
    lower = geom.slab("airbox_lower", outline, (z0 + z_split) / 2, z_split - z0)
    upper = geom.slab("airbox_cover", [(x * 0.96, (y - yc) * 0.96 + yc) for x, y in outline],
                      (z_split + z1) / 2, z1 - z_split)
    pieces = []
    for p, bev in ((lower, 0.012), (upper, 0.030)):
        geom.bevel(p, bev, segments=4, angle_deg=40)
        geom.apply_modifiers(p)
        pieces.append(geom.material(p, materials.get("plastic_black_textured")))
    lip = geom.slab("airbox_lip", [(x * 1.04, (y - yc) * 1.04 + yc) for x, y in outline], z_split, 0.006)
    pieces.append(geom.material(lip, materials.get("plastic_black_textured")))
    box = geom.join(pieces, "airbox")
    geom.smooth(box, 35)
    parts.register(box, SYSTEM, 16, "airbox", "Airbox (air cleaner housing)",
                   pivot=(0.0, yc, (z0 + z1) / 2), explode_dir=(0, 0, 1), explode_dist=0.30,
                   assumed="Size and shape: hidden under the tank")


def _rounded_rect(w, h, r, n=6):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _throttle_bodies():
    """Two 38 mm throttle bodies from the head's intake ports up into the airbox."""
    pieces = []
    for s in (-1, 1):
        x = s * PITCH / 2
        port = _cyl_point(0.215, -0.0775, x)
        top = Vector((x, -0.070, AIRBOX_Z[0] + 0.004))
        axis = (top - port).normalized()
        boot = geom.cylinder_between(f"intake_boot_{s}", port, port + axis * 0.024, 0.027, segments=28)
        body = geom.cylinder_between(f"throttle_body_{s}", port + axis * 0.022, top, 0.025, segments=28)
        housing = geom.box(f"throttle_housing_{s}", (0.056, 0.030, 0.050))
        angle = math.degrees(math.atan2(axis.y, axis.z))
        geom.transform(housing, rotation_deg=(-angle, 0, 0), location=tuple(port + axis * 0.050))
        injector = geom.cylinder_between(f"injector_{s}", port + axis * 0.035 + Vector((0, -0.02, 0.012)),
                                         port + axis * 0.035 + Vector((0, -0.045, 0.030)), 0.006, segments=12)
        pieces += [geom.material(boot, materials.get("rubber")),
                   geom.material(body, materials.get("cast_aluminium")),
                   geom.material(housing, materials.get("cast_aluminium")),
                   geom.material(injector, materials.get("black_anodised"))]
    tb = geom.join(pieces, "throttle_bodies")
    geom.smooth(tb, 35)
    parts.register(tb, SYSTEM, 17, "throttle_bodies", "Throttle bodies and intake boots",
                   pivot=tuple(_cyl_point(0.215, -0.11)), explode_dir=(0, 0.6, 0.8), explode_dist=0.22,
                   spec=refs.DATA["engine"]["fuel_system"], assumed="Body length and housing shape")


def _intake_duct():
    """Inlet duct from the airbox front, forwards under the tank (diagram E1130, 14073)."""
    duct = geom.tube("intake_duct", [(0.0, AIRBOX_Y[0] + 0.02, 0.790), (0.0, -0.180, 0.805),
                                     (0.0, -0.240, 0.818)], 0.028, segments=24, caps=True)
    mouth = geom.cylinder_between("intake_mouth", Vector((0.0, -0.236, 0.817)), Vector((0.0, -0.252, 0.820)),
                                  0.036, segments=28)
    pieces = [geom.material(duct, materials.get("plastic_black_textured")),
              geom.material(mouth, materials.get("plastic_black_textured"))]
    d = geom.join(pieces, "intake_duct")
    geom.smooth(d, 40)
    parts.register(d, SYSTEM, 18, "intake_duct", "Air intake duct", pivot=(0.0, -0.180, 0.805),
                   explode_dir=(0, -1, 0.5), explode_dist=0.20, assumed="Route and size")
