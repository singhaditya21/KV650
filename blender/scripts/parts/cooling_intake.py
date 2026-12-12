"""SYS-D cooling and intake (100x teardown grade).

Rebuilt against official Kawasaki KLE650 parts fiches:
  - E3032 Radiator & Fan (39060 radiator core/tanks, 49085 1.1 bar pressure cap, 220 stopper
    screw, 92075/92071 isolation grommets, 92152 collars, 130 M6 flange bolts, 49016 rubber
    cylinder-head heat screen + 11056 bracket, 59502 fan shroud & motor + 3x92153 bolts)
  - E3037 Water Pipes, Thermostat & Reserve Tank (16160 thermostat cap, 49054 wax thermostat,
    92055 O-ring, 92154 M6 bolts, 39062A/B hoses, 92171/92173 clamps, 43078 coolant reserve
    tank + 11065 cap + 92002 M6 bolts, water pump housing & cover + M6 bolts + drain bolt)
  - E1130 Air Cleaner (11010 upper/lower airbox, 92093 perimeter seal, 11013 pleated filter
    element + 92093A seal + M5 screw, 8x92172 tapping screws, dual intake velocity stacks,
    21176B intake air temp sensor, 16126 idle/vacuum valve, 14073/A intake ducts)
  - E1530 Fuel Injection (dual 38 mm Keihin throttle bodies, main & sub-throttle brass
    butterfly plates + M3 brass screws, throttle shaft & return spring, TPS sensor + 2xM4
    screws, fuel delivery rail + 2xM5 bolts, 2x fuel injectors + O-rings, 2x92173 clamps)

Rig contracts preserved:
  - SYS-D_14_radiator_fan:       switch_on_c=95, switch_off_c=91
  - SYS-D_35_radiator_fan_rotor: simple mesh part with fan_rpm=2400, spin_axis_gltf
"""

import math

from mathutils import Matrix, Vector

from kv650 import geom, hardware, materials, parts, refs

SYSTEM = "SYS-D"
RAD_CENTRE = Vector((0.0, -0.325, 0.660))
RAD_TILT = math.radians(25.0)
RAD_W, RAD_H, RAD_T = 0.300, 0.200, 0.032
TANK_W = 0.026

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


def _comp(asm, idx, slug, title, obj, mat_name, **kw):
    geom.smooth(obj, 34)
    return parts.register_component(asm, idx, slug, title, obj,
                                    material=materials.get(mat_name), **kw)


def _on_radiator(obj):
    m = Matrix.Translation(RAD_CENTRE) @ Matrix.Rotation(-RAD_TILT, 4, "X")
    obj.data.transform(m)
    obj.data.update()
    return obj


def _rad_point(x, y, z):
    return RAD_CENTRE + Matrix.Rotation(-RAD_TILT, 3, "X") @ Vector((x, y, z))


def _rad_dir(x, y, z):
    return (Matrix.Rotation(-RAD_TILT, 3, "X") @ Vector((x, y, z))).normalized()


def _cyl_point(d, f, x=0.0):
    return CRANK + CYL_AXIS * d + CYL_FWD * f + Vector((x, 0, 0))


# ---------------------------------------------------------------- E3032: radiator & fan


def _radiator():
    asm = parts.register_assembly(
        SYSTEM, 13, "radiator",
        "Aluminium radiator, pressure cap & isolation mounts (E3032)",
        pivot=tuple(RAD_CENTRE), explode_dir=(0, -1, 0.3), explode_dist=0.30,
        spec=refs.DATA["engine"]["type"].split(", ")[-1].capitalize(),
    )

    # 1. Brazed aluminium core, tubes, rails, side end-tanks & filler neck (39060)
    core_pieces = [geom.box("radiator_core", (RAD_W, RAD_T, RAD_H))]
    for k in range(40):
        x = -RAD_W / 2 + (k + 0.5) * RAD_W / 40
        core_pieces.append(geom.box(f"rad_tube_{k}", (0.0022, 0.0038, RAD_H - 0.010),
                                    center=(x, -RAD_T / 2 - 0.001, 0)))
    for z in (RAD_H / 2 + 0.005, -RAD_H / 2 - 0.005):
        core_pieces.append(geom.box(f"rad_rail_{z:.2f}", (RAD_W, RAD_T + 0.004, 0.009), center=(0, 0, z)))
    for s in (-1, 1):
        tank = geom.box(f"rad_tank_{s}", (TANK_W, RAD_T + 0.010, RAD_H + 0.012),
                        center=(s * (RAD_W / 2 + TANK_W / 2), 0, 0))
        geom.bevel(tank, 0.005, segments=2)
        geom.apply_modifiers(tank)
        core_pieces.append(tank)
        for z in (RAD_H / 2 + 0.010, -RAD_H / 2 - 0.010):
            core_pieces.append(geom.box(f"rad_tab_{s}_{z:.2f}", (0.018, 0.012, 0.022),
                                        center=(s * (RAD_W / 2 + 0.006), RAD_T / 2 + 0.004, z)))
    neck_x = -(RAD_W / 2 + TANK_W / 2)
    core_pieces.append(geom.cylinder("rad_neck", 0.014, 0.022, segments=24, axis="Z",
                                     center=(neck_x, 0, RAD_H / 2 + 0.017)))
    core_pieces.append(geom.cylinder("rad_overflow_nipple", 0.004, 0.016, segments=14, axis="X",
                                     center=(neck_x - 0.016, 0.006, RAD_H / 2 + 0.020)))
    rad_body = _on_radiator(geom.join(core_pieces, "radiator_39060"))
    _comp(asm, 1, "radiator_core_assembly", "Brazed aluminium radiator core & tanks (39060)",
          rad_body, "radiator_core", pivot=tuple(RAD_CENTRE))

    # 2 & 3. 1.1 bar bayoneted radiator pressure cap (49085) + JIS M3 stopper screw (220)
    cap_c = _rad_point(neck_x, 0, RAD_H / 2 + 0.028)
    cap_up = _rad_dir(0, 0, 1)
    cap_prof = [
        (0.0, 0.0), (0.013, 0.0), (0.013, 0.004), (0.021, 0.004),
        (0.022, 0.011), (0.018, 0.013), (0.0, 0.013),
    ]
    cap_base = geom.revolve("rad_cap_base", cap_prof, segments=28, axis="Z", closed_profile=True)
    ears = geom.box("rad_cap_ears", (0.048, 0.014, 0.004), center=(0, 0, 0.009))
    cap_obj = hardware.place(geom.join([cap_base, ears], "rad_pressure_cap"), cap_c, cap_up)
    _comp(asm, 2, "pressure_cap", "Radiator 1.1 bar pressure cap (49085)",
          cap_obj, "zinc_steel", pivot=tuple(cap_c), explode_dir=tuple(cap_up), explode_dist=0.07)

    scr_p = cap_c + _rad_dir(0, 1, 0) * 0.015 + cap_up * 0.004
    scr = hardware.place(hardware.jis_screw("rad_cap_screw", 0.003, 0.007), scr_p, _rad_dir(0, 1, 0))
    _comp(asm, 3, "cap_stopper_screw", "Radiator cap JIS M3x7 stopper screw (220)",
          scr, "zinc_steel", pivot=tuple(scr_p), explode_dir=tuple(_rad_dir(0, 1, 0)), explode_dist=0.09)

    # 4..9. Left & right upper rubber isolation grommets (92075), flanged collars (92152) & M6x25 bolts (130)
    n = 4
    for s, side in ((-1, "right"), (1, "left")):
        mp = _rad_point(s * (RAD_W / 2 + 0.006), RAD_T / 2 + 0.010, RAD_H / 2 + 0.010)
        b_dir = _rad_dir(0, -1, 0)      # bolted from front into frame tab
        grom = hardware.place(hardware.bush(f"rad_grom_{side}", 0.010, 0.020, 0.010), mp - b_dir * 0.005, b_dir)
        _comp(asm, n, f"mount_grommet_{side}", f"Radiator upper rubber grommet, {side} (92075)",
              grom, "rubber", pivot=tuple(mp), explode_dir=tuple(b_dir), explode_dist=0.05)
        n += 1

        col = hardware.place(hardware.bush(f"rad_col_{side}", 0.0064, 0.010, 0.013), mp - b_dir * 0.006, b_dir)
        _comp(asm, n, f"mount_collar_{side}", f"Radiator mount steel collar, {side} (92152)",
              col, "zinc_steel", pivot=tuple(mp), explode_dir=tuple(b_dir), explode_dist=0.08)
        n += 1

        blt = hardware.place(hardware.hex_bolt(f"rad_bolt_{side}", 0.006, 0.025, flange=True),
                             mp + b_dir * 0.008, b_dir)
        _comp(asm, n, f"mount_bolt_{side}", f"Radiator upper mount flange bolt M6x25, {side} (130)",
              blt, "zinc_steel", pivot=tuple(mp + b_dir * 0.008),
              explode_dir=tuple(b_dir), explode_dist=0.12, torque_nm=10)
        n += 1

    # 10. Lower support grommet (92071) & 11. Cylinder-head rubber heat baffle + bracket (49016 / 11056)
    lg_p = _rad_point(RAD_W / 2 + 0.006, RAD_T / 2 + 0.006, -RAD_H / 2 - 0.010)
    lg = hardware.place(hardware.bush("rad_low_grom", 0.008, 0.018, 0.009), lg_p, (1, 0, 0))
    _comp(asm, n, "lower_support_grommet", "Radiator lower pin grommet (92071)",
          lg, "rubber", pivot=tuple(lg_p), explode_dir=(1, 0, 0), explode_dist=0.06)
    n += 1

    baffle_p = _cyl_point(0.302, 0.048, 0.0)
    baffle = geom.box("head_heat_baffle", (0.175, 0.085, 0.003), center=tuple(baffle_p))
    _comp(asm, n, "rubber_heat_screen", "Cylinder-head radiator rubber heat screen (49016)",
          baffle, "rubber", pivot=tuple(baffle_p), explode_dir=(0, 0, 1), explode_dist=0.06)
    n += 1

    for b_i, bx in enumerate((-0.055, 0.055), start=1):
        bp = baffle_p + Vector((bx, 0.020, 0.003))
        hb = hardware.place(hardware.hex_bolt(f"baffle_bolt_{b_i}", 0.006, 0.012, flange=True), bp, CYL_AXIS)
        _comp(asm, n, f"heat_screen_bolt_{b_i}", f"Heat screen stay bolt M6x12 #{b_i} (92150)",
              hb, "zinc_steel", pivot=tuple(bp), explode_dir=tuple(CYL_AXIS), explode_dist=0.10, torque_nm=8)
        n += 1


def _fan():
    """Fiche E3032: 59502 fan shroud + pancake DC motor + 3x M6x14 shroud bolts (92153) + 3x M5 motor screws;
    SYS-D_35_radiator_fan_rotor remains a standalone spinning mesh part for web/src/rig.js."""
    x0, r = 0.050, 0.082
    fan_piv = _rad_point(x0, RAD_T / 2 + 0.020, 0)
    back_dir = _rad_dir(0, 1, 0)

    asm = parts.register_assembly(
        SYSTEM, 14, "radiator_fan",
        "Radiator cooling fan shroud & DC motor assembly (59502)",
        pivot=tuple(fan_piv), explode_dir=(0, 1, 0.2), explode_dist=0.15,
        switch_on_c=95, switch_off_c=91,
    )

    # 1. Moulded 3-ear fan shroud + motor spider struts
    ring = geom.revolve("fan_shroud_ring", [
        (r - 0.004, 0.0), (r + 0.010, 0.0), (r + 0.010, 0.026), (r - 0.004, 0.026),
    ], segments=44, axis="Y", closed_profile=True)
    plate = geom.box("fan_shroud_plate", (2 * r + 0.036, 0.008, 2 * r + 0.018), center=(0, 0.004, 0))
    geom.boolean_difference(plate, [geom.cylinder("fan_hole", r, 0.05, segments=44, axis="Y")])
    shroud_pieces = [ring, plate]
    mount_coords = [(0.0, 0.006, r + 0.016), (-r - 0.014, 0.006, -r + 0.012), (r + 0.014, 0.006, -r + 0.012)]
    for i, (mx, my, mz) in enumerate(mount_coords):
        shroud_pieces.append(geom.cylinder(f"fan_ear_{i}", 0.009, 0.008, segments=16, axis="Y", center=(mx, my, mz)))
        a_st = 2 * math.pi * i / 3
        shroud_pieces.append(geom.cylinder_between(
            f"fan_strut_{i}", (0.022 * math.sin(a_st), 0.024, 0.022 * math.cos(a_st)),
            (r * math.sin(a_st), 0.020, r * math.cos(a_st)), 0.004, segments=8))
    shroud = geom.join(shroud_pieces, "fan_shroud_59502")
    geom.transform(shroud, location=(x0, RAD_T / 2 + 0.004, 0))
    _on_radiator(shroud)
    _comp(asm, 1, "fan_shroud", "Glass-filled nylon cooling fan shroud (59502)",
          shroud, "plastic_black_textured", pivot=tuple(fan_piv))

    # 2. Pancake DC fan motor
    motor = geom.cylinder("fan_dc_motor", 0.030, 0.034, segments=32, axis="Y",
                          center=(x0, RAD_T / 2 + 0.024, 0))
    _on_radiator(motor)
    _comp(asm, 2, "fan_dc_motor", "12V DC radiator cooling fan motor (59502)",
          motor, "black_anodised", pivot=tuple(_rad_point(x0, RAD_T / 2 + 0.024, 0)),
          explode_dir=tuple(back_dir), explode_dist=0.06)

    # 3..5. 3x M6x14 flange bolts fastening shroud to radiator clip-nuts (92153)
    for i, (mx, my, mz) in enumerate(mount_coords, start=1):
        bp = _rad_point(x0 + mx, RAD_T / 2 + 0.012, mz)
        fb = hardware.place(hardware.hex_bolt(f"fan_mount_bolt_{i}", 0.006, 0.014, flange=True), bp, back_dir)
        _comp(asm, 2 + i, f"shroud_bolt_{i}", f"Fan shroud mounting flange bolt M6x14 #{i} (92153)",
              fb, "zinc_steel", pivot=tuple(bp), explode_dir=tuple(back_dir), explode_dist=0.09, torque_nm=8)

    # 6..8. 3x M5x10 motor mounting screws
    for i in range(3):
        a_m = 2 * math.pi * i / 3 + math.pi / 3
        mp = _rad_point(x0 + 0.023 * math.sin(a_m), RAD_T / 2 + 0.030, 0.023 * math.cos(a_m))
        ms = hardware.place(hardware.jis_screw(f"fan_motor_scr_{i}", 0.005, 0.010), mp, back_dir)
        _comp(asm, 6 + i, f"motor_screw_{i + 1}", f"Fan motor spider JIS screw M5x10 #{i + 1}",
              ms, "zinc_steel", pivot=tuple(mp), explode_dir=tuple(back_dir), explode_dist=0.11)

    # SYS-D_35: Standalone spinning 5-blade fan rotor mesh (keep as simple part for rig.js!)
    rotor_pieces = [
        geom.material(geom.cylinder("fan_rotor_hub", 0.022, 0.016, segments=32, axis="Y",
                                    center=(0, 0.006, 0)), materials.get("plastic_black_textured")),
    ]
    shaft_nut = hardware.place(hardware.nut("fan_rotor_nut", 0.006, flange=True), (0, -0.002, 0), (0, -1, 0))
    rotor_pieces.append(geom.material(shaft_nut, materials.get("zinc_steel")))
    for k in range(5):
        a = 2 * math.pi * k / 5
        blade = geom.box(f"fan_blade_{k}", (0.031, 0.0024, r - 0.025))
        geom.transform(blade, rotation_deg=(0, 0, 28))
        geom.transform(blade, rotation_deg=(0, math.degrees(a), 0),
                       location=(0.5 * (r + 0.016) * math.sin(a), 0.010, 0.5 * (r + 0.016) * math.cos(a)))
        rotor_pieces.append(geom.material(blade, materials.get("plastic_black_textured")))
    rotor = geom.join(rotor_pieces, "radiator_fan_rotor")
    geom.transform(rotor, location=(x0, RAD_T / 2 + 0.004, 0))
    _on_radiator(rotor)
    geom.smooth(rotor, 35)
    axis = Matrix.Rotation(-RAD_TILT, 3, "X") @ Vector((0.0, 1.0, 0.0))
    parts.register(rotor, SYSTEM, 35, "radiator_fan_rotor", "Radiator fan 5-blade rotor & shaft nut",
                   pivot=tuple(_rad_point(x0, RAD_T / 2 + 0.014, 0)), explode_dir=(0, 1, 0.2),
                   explode_dist=0.22, fan_rpm=2400,
                   spin_axis_gltf=",".join(f"{c:.4f}" for c in (axis.x, axis.z, -axis.y)))


# ---------------------------------------------------------------- E3037: water pump, thermostat, hoses & reserve tank


def _hose_clamp(name, p, axis, r_hose=0.0155):
    """Band hose clamp with worm-drive screw housing at 100x."""
    ax = Vector(axis).normalized()
    band = hardware.place(hardware.washer(f"{name}_band", 2 * (r_hose - 0.0005),
                                          2 * (r_hose + 0.0014), 0.009, chamfer=False),
                          Vector(p) - ax * 0.0045, ax)
    perp = ax.cross(Vector((1, 0, 0)))
    if perp.length < 1e-4:
        perp = ax.cross(Vector((0, 1, 0)))
    perp.normalize()
    screw_dir = ax.cross(perp).normalized()
    scr_p = Vector(p) + perp * (r_hose + 0.003) + screw_dir * 0.008
    scr = hardware.place(hardware.hex_bolt(f"{name}_worm", 0.005, 0.014, flange=False), scr_p, screw_dir)
    return geom.join([band, scr], name)


def _hoses():
    """Fiche E3037: right-side water pump housing & cover + M6 flange bolts + coolant drain bolt,
    thermostat housing & wax valve, upper radiator hose, lower radiator-to-pump feed hose,
    right-side pump-to-cylinder-block delivery hose, 6 worm-drive clamps, and coolant reserve tank."""
    top_right = _rad_point(-(RAD_W / 2 + TANK_W / 2), RAD_T / 2 + 0.010, RAD_H / 2 - 0.020)
    thermostat = _cyl_point(0.285, 0.055, -0.020)
    bottom_right = _rad_point(-(RAD_W / 2 + TANK_W / 2), RAD_T / 2 + 0.010, -RAD_H / 2 + 0.022)
    # KLE650 water pump sits on the right crankcase face (-X), immediately ahead of the crank dome.
    water_pump = Vector((-0.114, -0.172, 0.376))

    asm = parts.register_assembly(
        SYSTEM, 15, "coolant_hoses",
        "Right-side water pump, thermostat, coolant hoses & reserve tank (E3037)",
        pivot=tuple(water_pump), explode_dir=(-0.6, -0.8, 0), explode_dist=0.20,
    )

    # 1..4. Water pump volute cover (16142), O-ring gasket, 3x M6x28 flange bolts & M6 drain bolt + copper washer
    wp_dome = geom.cylinder("wp_cover_dome", 0.036, 0.022, segments=32, axis="X",
                            center=tuple(water_pump + Vector((-0.011, 0, 0))))
    wp_inlet_tip = water_pump + Vector((-0.014, -0.038, 0.012))
    wp_outlet_tip = water_pump + Vector((-0.013, -0.008, 0.046))
    wp_inlet = geom.cylinder_between("wp_inlet_spigot", water_pump + Vector((-0.012, -0.006, 0.002)),
                                     wp_inlet_tip, 0.0125, segments=18)
    wp_outlet = geom.cylinder_between("wp_outlet_spigot", water_pump + Vector((-0.012, 0.002, 0.016)),
                                      wp_outlet_tip, 0.0120, segments=18)
    wp_cov = geom.join([wp_dome, wp_inlet, wp_outlet], "water_pump_cover")
    _comp(asm, 1, "water_pump_cover", "Die-cast right-side water pump volute cover (16142)",
          wp_cov, "engine_black", pivot=tuple(water_pump + Vector((-0.012, 0, 0))),
          explode_dir=(-1, 0, 0), explode_dist=0.06)

    wp_or = hardware.place(hardware.o_ring("wp_oring", 0.064, 0.0025), water_pump, (-1, 0, 0))
    _comp(asm, 2, "water_pump_o_ring", "Water pump cover O-ring gasket (92055)",
          wp_or, "rubber", pivot=tuple(water_pump), explode_dir=(-1, 0, 0), explode_dist=0.03)

    n = 3
    for i, ang_d in enumerate((40.0, 158.0, 272.0), start=1):
        ar = math.radians(ang_d)
        bp = water_pump + Vector((-0.022, 0.034 * math.cos(ar), 0.034 * math.sin(ar)))
        wb = hardware.place(hardware.hex_bolt(f"wp_bolt_{i}", 0.006, 0.028, flange=True), bp, (-1, 0, 0))
        _comp(asm, n, f"water_pump_bolt_{i}", f"Water pump cover flange bolt M6x28 #{i} (92154)",
              wb, "zinc_steel", pivot=tuple(bp), explode_dir=(-1, 0, 0), explode_dist=0.10, torque_nm=10)
        n += 1

    dp = water_pump + Vector((-0.022, -0.010, -0.032))
    dw = hardware.place(hardware.washer("wp_drain_washer", 0.0062, 0.012, 0.0015), dp, (-1, 0, 0))
    _comp(asm, n, "coolant_drain_gasket", "Coolant drain copper sealing washer 6.2x12 (11061)",
          dw, "copper_washer", pivot=tuple(dp), explode_dir=(-1, 0, 0), explode_dist=0.09)
    n += 1

    db = hardware.place(hardware.hex_bolt("wp_drain_bolt", 0.006, 0.012, flange=True),
                        dp + Vector((-0.0016, 0, 0)), (-1, 0, 0))
    _comp(asm, n, "coolant_drain_bolt", "Water pump coolant drain bolt M6x12 (92153)",
          db, "zinc_steel", pivot=tuple(dp), explode_dir=(-1, 0, 0), explode_dist=0.12, torque_nm=9)
    n += 1

    # Thermostat housing cap (16160), wax pellet thermostat (49054), O-ring (92055) & 2x M6x20 bolts (92154)
    th_cap = geom.join([
        geom.cylinder("thermo_dome", 0.022, 0.022, segments=24, axis="Y", center=tuple(thermostat)),
        geom.cylinder_between("thermo_spigot", thermostat, thermostat + Vector((-0.018, -0.032, 0.014)),
                              0.0125, segments=18),
    ], "thermostat_cap_16160")
    _comp(asm, n, "thermostat_cover", "Cast thermostat housing cover (16160)",
          th_cap, "engine_black", pivot=tuple(thermostat), explode_dir=(0, -1, 0.3), explode_dist=0.07)
    n += 1

    wax = hardware.place(geom.revolve("wax_thermostat", [
        (0.0, -0.010), (0.006, -0.010), (0.006, 0.0), (0.019, 0.0),
        (0.019, 0.0018), (0.008, 0.002), (0.005, 0.012), (0.0, 0.012),
    ], segments=24, axis="Z", closed_profile=True), thermostat + Vector((0, 0.008, 0)), (0, -1, 0))
    _comp(asm, n, "wax_thermostat", "82 C wax-pellet coolant thermostat (49054)",
          wax, "brass", pivot=tuple(thermostat), explode_dir=(0, -1, 0.3), explode_dist=0.04)
    n += 1

    th_or = hardware.place(hardware.o_ring("thermo_oring", 0.040, 0.0022),
                           thermostat + Vector((0, 0.010, 0)), (0, -1, 0))
    _comp(asm, n, "thermostat_o_ring", "Thermostat housing O-ring (92055)",
          th_or, "rubber", pivot=tuple(thermostat), explode_dir=(0, -1, 0.3), explode_dist=0.05)
    n += 1

    for b_i, s_x in enumerate((-0.022, 0.022), start=1):
        bp = thermostat + Vector((s_x, -0.008, 0.0))
        tb = hardware.place(hardware.hex_bolt(f"thermo_bolt_{b_i}", 0.006, 0.020, flange=True), bp, (0, -1, 0))
        _comp(asm, n, f"thermostat_bolt_{b_i}", f"Thermostat cover flange bolt M6x20 #{b_i} (92154)",
              tb, "zinc_steel", pivot=tuple(bp), explode_dir=(0, -1, 0.3), explode_dist=0.10, torque_nm=10)
        n += 1

    # Moulded upper (39062B), lower radiator-to-pump (39062A) & right pump-to-cylinder (39062C) EPDM hoses + 6 clamps
    up_pts = [tuple(top_right), tuple(top_right + Vector((0.02, 0.04, 0.02))),
              tuple(thermostat + Vector((0, -0.03, 0.01))), tuple(thermostat)]
    upper = geom.tube("hose_upper_39062b", up_pts, 0.0135, segments=16)
    _comp(asm, n, "upper_radiator_hose", "Moulded upper EPDM radiator hose (39062B)",
          upper, "rubber", pivot=up_pts[1], explode_dir=(-0.5, -1, 0.3), explode_dist=0.08)
    n += 1

    lo_pts = [tuple(bottom_right), tuple(bottom_right + Vector((0.010, 0.042, -0.036))),
              (-0.140, -0.244, 0.440), tuple(wp_inlet_tip)]
    lower = geom.tube("hose_lower_39062a", lo_pts, 0.0130, segments=16)
    _comp(asm, n, "lower_radiator_hose", "Moulded right radiator-to-water-pump feed hose (39062A)",
          lower, "rubber", pivot=lo_pts[2], explode_dir=(-0.6, -1, -0.2), explode_dist=0.08)
    n += 1

    cyl_wj_in = _cyl_point(0.106, 0.064, -0.126)
    deliv_pts = [tuple(wp_outlet_tip), (-0.130, -0.184, 0.462),
                 tuple(cyl_wj_in + Vector((-0.006, -0.012, -0.020))), tuple(cyl_wj_in)]
    delivery = geom.tube("hose_pump_cyl_39062c", deliv_pts, 0.0122, segments=16)
    _comp(asm, n, "cylinder_delivery_hose", "Right water-pump-to-cylinder-jacket EPDM hose (39062C)",
          delivery, "rubber", pivot=deliv_pts[1], explode_dir=(-0.8, -0.5, 0.1), explode_dist=0.09)
    n += 1

    clamp_defs = [
        ("upper_rad_clamp", "Upper hose radiator worm clamp (92171)", up_pts[0], Vector(up_pts[1]) - Vector(up_pts[0]), 0.0140),
        ("upper_eng_clamp", "Upper hose thermostat worm clamp (92173)", up_pts[3], Vector(up_pts[3]) - Vector(up_pts[2]), 0.0140),
        ("lower_rad_clamp", "Lower hose radiator worm clamp (92171)", lo_pts[0], Vector(lo_pts[1]) - Vector(lo_pts[0]), 0.0135),
        ("lower_wp_clamp", "Lower hose water-pump worm clamp (92173)", lo_pts[3], Vector(lo_pts[3]) - Vector(lo_pts[2]), 0.0135),
        ("deliv_wp_clamp", "Pump outlet delivery hose worm clamp (92171B)", deliv_pts[0], Vector(deliv_pts[1]) - Vector(deliv_pts[0]), 0.0128),
        ("deliv_cyl_clamp", "Cylinder water-jacket inlet worm clamp (92171B)", deliv_pts[3], Vector(deliv_pts[3]) - Vector(deliv_pts[2]), 0.0128),
    ]
    for c_slug, c_title, cp, c_ax, r_cl in clamp_defs:
        cl = _hose_clamp(c_slug, cp, c_ax, r_hose=r_cl)
        _comp(asm, n, c_slug, c_title, cl, "zinc_steel", pivot=tuple(cp),
              explode_dir=(-0.6, -1, 0.2), explode_dist=0.11)
        n += 1

    # Coolant expansion / reserve tank (43078) behind right side fairing + snap cap (11065) + 2x M6 bolts (92002)
    res_c = Vector((-0.132, -0.295, 0.725))
    res_box = geom.box("coolant_reserve_tank", (0.042, 0.135, 0.082), center=tuple(res_c))
    geom.bevel(res_box, 0.008, segments=2)
    geom.apply_modifiers(res_box)
    res_neck = geom.cylinder("res_tank_neck", 0.012, 0.022, segments=20, axis="Z",
                             center=tuple(res_c + Vector((0, -0.020, 0.048))))
    res_tank = geom.join([res_box, res_neck], "reserve_tank_43078")
    _comp(asm, n, "coolant_reserve_tank", "Translucent PP coolant expansion tank (43078)",
          res_tank, "coolant_tank", pivot=tuple(res_c), explode_dir=(-1, 0, 0.2), explode_dist=0.10)
    n += 1

    rcap_p = res_c + Vector((0, -0.020, 0.060))
    rcap = geom.cylinder("res_tank_cap", 0.015, 0.010, segments=22, axis="Z", center=tuple(rcap_p))
    _comp(asm, n, "reserve_tank_cap", "Coolant reserve tank cap (11065)",
          rcap, "plastic_black_textured", pivot=tuple(rcap_p), explode_dir=(0, 0, 1), explode_dist=0.12)
    n += 1

    for b_i, dy in enumerate((-0.072, 0.072), start=1):
        bp = res_c + Vector((-0.022, dy, 0.010))
        rb = hardware.place(hardware.hex_bolt(f"res_bolt_{b_i}", 0.006, 0.016, flange=True), bp, (-1, 0, 0))
        _comp(asm, n, f"reserve_tank_bolt_{b_i}", f"Coolant reserve tank mount bolt M6x16 #{b_i} (92002)",
              rb, "zinc_steel", pivot=tuple(bp), explode_dir=(-1, 0, 0), explode_dist=0.14, torque_nm=8)
        n += 1


# ---------------------------------------------------------------- E1130 & E1530: airbox, 38 mm throttle bodies & duct


def _rounded_rect(w, h, r, n=6):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _airbox():
    """Fiche E1130: split upper/lower airbox (11010), perimeter seal (92093), pleated filter element (11013)
    + screw, dual internal intake velocity bellmouths, IAT sensor (21176B) + screw, and 8x JIS tapping screws."""
    (y0, y1), (z0, z1) = AIRBOX_Y, AIRBOX_Z
    yc = (y0 + y1) / 2
    w, depth = 2 * AIRBOX_X, y1 - y0
    outline = [(x, y + yc) for x, y in _rounded_rect(w, depth, 0.025)]
    z_split = z0 + 0.065

    asm = parts.register_assembly(
        SYSTEM, 16, "airbox",
        "Air cleaner housing, pleated element & velocity stacks (E1130)",
        pivot=(0.0, yc, (z0 + z1) / 2), explode_dir=(0, 0, 1), explode_dist=0.30,
    )

    # 1. Lower airbox case + perimeter flange
    lower = geom.slab("airbox_lower", outline, (z0 + z_split) / 2, z_split - z0)
    geom.bevel(lower, 0.012, segments=3, angle_deg=40)
    geom.apply_modifiers(lower)
    lip_lo = geom.slab("airbox_lip_lo", [(x * 1.05, (y - yc) * 1.05 + yc) for x, y in outline],
                       z_split - 0.002, 0.004)
    lower_obj = geom.join([lower, lip_lo], "airbox_lower_case")
    _comp(asm, 1, "lower_case", "Moulded PP air cleaner lower housing (11010)",
          lower_obj, "plastic_black_textured", pivot=(0.0, yc, (z0 + z_split) / 2))

    # 2. Dual tuned intake velocity bellmouth funnels inside lower airbox
    stacks = []
    for s in (-1, 1):
        sx = s * PITCH / 2
        st = geom.revolve(f"vel_stack_{s}", [
            (0.019, z0 + 0.002), (0.021, z0 + 0.002), (0.022, z0 + 0.036),
            (0.030, z0 + 0.048), (0.028, z0 + 0.050), (0.019, z0 + 0.036),
        ], segments=28, axis="Z", closed_profile=True)
        geom.transform(st, location=(sx, -0.068, 0.0))
        stacks.append(st)
    st_obj = geom.join(stacks, "velocity_stacks")
    _comp(asm, 2, "intake_velocity_stacks", "Dual tuned rubber intake velocity bellmouths (14073A)",
          st_obj, "rubber", pivot=(0.0, -0.068, z0 + 0.026), explode_dir=(0, 0, 1), explode_dist=0.05)

    # 3 & 4. Pleated paper air filter element (11013) + plastic frame & JIS retaining screw (92172)
    f_frame = geom.box("air_filter_frame", (0.128, 0.116, 0.018), center=(0.0, yc, z_split - 0.004))
    pleats = [f_frame]
    for p_i in range(11):
        py = yc - 0.046 + 0.0092 * p_i
        pleats.append(geom.box(f"filter_pleat_{p_i}", (0.106, 0.0045, 0.022),
                               center=(0.0, py, z_split - 0.003)))
    filt_obj = geom.join(pleats, "air_filter_11013")
    _comp(asm, 3, "air_filter_element", "Pleated viscous-paper air filter element (11013)",
          filt_obj, "filter_paper", pivot=(0.0, yc, z_split - 0.003),
          explode_dir=(0, 0, 1), explode_dist=0.10)

    fs_p = (0.0, yc + 0.054, z_split + 0.006)
    f_scr = hardware.place(hardware.jis_screw("filter_ret_screw", 0.005, 0.016), fs_p, (0, 0, 1))
    _comp(asm, 4, "filter_retaining_screw", "Air filter element JIS tapping screw M5x16 (92172)",
          f_scr, "zinc_steel", pivot=fs_p, explode_dir=(0, 0, 1), explode_dist=0.14)

    # 5. Perimeter lid sealing gasket (92093)
    gask_path = [(x * 1.01, (y - yc) * 1.01 + yc, z_split) for x, y in outline]
    seal = geom.tube("airbox_lid_seal", gask_path, 0.0022, segments=8, cyclic=True)
    _comp(asm, 5, "perimeter_seal", "Airbox cover perimeter rubber seal (92093)",
          seal, "rubber", pivot=(0.0, yc, z_split), explode_dir=(0, 0, 1), explode_dist=0.16)

    # 6. Domed upper airbox cover
    upper = geom.slab("airbox_upper", [(x * 0.96, (y - yc) * 0.96 + yc) for x, y in outline],
                      (z_split + z1) / 2, z1 - z_split)
    geom.bevel(upper, 0.028, segments=3, angle_deg=40)
    geom.apply_modifiers(upper)
    lip_up = geom.slab("airbox_lip_up", [(x * 1.05, (y - yc) * 1.05 + yc) for x, y in outline],
                       z_split + 0.002, 0.004)
    up_obj = geom.join([upper, lip_up], "airbox_upper_cover")
    _comp(asm, 6, "upper_cover", "Air cleaner upper resonator cover (11010)",
          up_obj, "plastic_black_textured", pivot=(0.0, yc, (z_split + z1) / 2),
          explode_dir=(0, 0, 1), explode_dist=0.20)

    # 7 & 8. Intake air temperature (IAT) sensor (21176B) & JIS mounting screw (92009)
    iat_p = Vector((0.048, yc + 0.056, z_split + 0.028))
    iat = geom.box("iat_sensor", (0.018, 0.026, 0.016), center=tuple(iat_p))
    _comp(asm, 7, "intake_air_temp_sensor", "Intake air temperature (IAT) thermistor sensor (21176B)",
          iat, "plastic_black_gloss", pivot=tuple(iat_p), explode_dir=(0, 1, 0.4), explode_dist=0.24)

    iat_s = hardware.place(hardware.jis_screw("iat_screw", 0.005, 0.014),
                           iat_p + Vector((0, 0.014, 0)), (0, 1, 0))
    _comp(asm, 8, "iat_sensor_screw", "IAT sensor JIS screw M5x14 (92009)",
          iat_s, "zinc_steel", pivot=tuple(iat_p + Vector((0, 0.014, 0))),
          explode_dir=(0, 1, 0.4), explode_dist=0.27)

    # 9..16. 8x Perimeter JIS M5x18 flange tapping screws (92172) clamping upper cover to lower case
    screw_angles = [25, 65, 115, 155, 205, 245, 295, 335]
    for idx_s, ang_d in enumerate(screw_angles, start=1):
        ar = math.radians(ang_d)
        sx = (AIRBOX_X * 1.01) * math.cos(ar)
        sy = yc + (0.5 * depth * 1.01) * math.sin(ar)
        sp = (sx, sy, z_split + 0.0045)
        sc = hardware.place(hardware.jis_screw(f"airbox_screw_{idx_s}", 0.005, 0.018), sp, (0, 0, 1))
        _comp(asm, 8 + idx_s, f"cover_screw_{idx_s}", f"Airbox lid perimeter JIS screw M5x18 #{idx_s} (92172)",
              sc, "zinc_steel", pivot=sp, explode_dir=(0, 0, 1), explode_dist=0.25)


def _throttle_bodies():
    """Fiche E1530: dual 38 mm Keihin sub-throttle bodies (16163), brass main & sub butterfly plates
    with M3 brass screws, throttle shaft & return spring, TPS sensor + 2x Torx/Allen screws,
    high-pressure fuel delivery rail + 2x M5 bolts, 2x 12-hole fuel injectors + O-rings, and 2x boot clamps."""
    piv = _cyl_point(0.215, -0.105)
    asm = parts.register_assembly(
        SYSTEM, 17, "throttle_bodies",
        "Keihin 2 x 38 mm dual-throttle-valve bodies & fuel rail (E1530)",
        pivot=tuple(piv), explode_dir=(0, 0.6, 0.8), explode_dist=0.22,
        spec=refs.DATA["engine"]["fuel_system"],
    )

    p_right = _cyl_point(0.215, -0.0775, -PITCH / 2)
    top_right = Vector((-PITCH / 2, -0.070, AIRBOX_Z[0] + 0.004))
    ax = (top_right - p_right).normalized()
    perp_y = ax.cross(Vector((1, 0, 0))).normalized()

    # 1. Twin die-cast 38 mm venturi barrels (bored hollow!) & linkage bridge
    barrels = []
    for s in (-1, 1):
        x = s * PITCH / 2
        port = _cyl_point(0.215, -0.0775, x)
        top = Vector((x, -0.070, AIRBOX_Z[0] + 0.004))
        length = (top - port).length - 0.020
        b_start = port + ax * 0.020
        b_tube = hardware.place(geom.revolve(f"tb_barrel_{s}", [
            (0.019, 0.0), (0.0245, 0.0), (0.0245, length), (0.019, length),
        ], segments=32, axis="Z", closed_profile=True), b_start, ax)
        boss = geom.box(f"tb_boss_{s}", (0.052, 0.028, 0.042), center=tuple(port + ax * 0.048))
        geom.boolean_difference(boss, [
            geom.cylinder_between(f"tb_bore_cut_{s}", port, top + ax * 0.01, 0.019, segments=28)
        ])
        barrels += [b_tube, boss]
    barrels.append(geom.cylinder_between("tb_main_shaft",
                                         p_right + ax * 0.040 + Vector((-0.032, 0, 0)),
                                         p_right + ax * 0.040 + Vector((PITCH + 0.032, 0, 0)),
                                         0.004, segments=14))
    barrels.append(geom.cylinder_between("tb_sub_shaft",
                                         p_right + ax * 0.064 + Vector((-0.028, 0, 0)),
                                         p_right + ax * 0.064 + Vector((PITCH + 0.028, 0, 0)),
                                         0.004, segments=14))
    tb_casting = geom.join(barrels, "keihin_38mm_casting")
    _comp(asm, 1, "throttle_body_casting", "Die-cast Keihin 2 x 38 mm dual-bore throttle body (16163)",
          tb_casting, "cast_aluminium", pivot=tuple(piv))

    # 2 & 3. Brass main & sub-throttle butterfly discs + 8x M3 brass butterfly screws visible inside bores!
    plates = []
    screws = []
    for s in (-1, 1):
        x = s * PITCH / 2
        port = _cyl_point(0.215, -0.0775, x)
        for kind, d_along, tilt_d in (("main", 0.040, 12.0), ("sub", 0.064, 55.0)):
            c_bf = port + ax * d_along
            n_bf = (Matrix.Rotation(math.radians(tilt_d), 3, "X") @ ax).normalized()
            disc = hardware.place(geom.cylinder(f"bf_{kind}_{s}", 0.0188, 0.0014, segments=28, axis="Z"),
                                  c_bf, n_bf)
            plates.append(disc)
            for sc_x in (-0.007, 0.007):
                sp = c_bf + Vector((sc_x, 0, 0)) + n_bf * 0.0008
                screws.append(hardware.place(hardware.jis_screw(f"bf_scr_{kind}_{s}_{sc_x:.3f}", 0.003, 0.006),
                                             sp, n_bf))
    _comp(asm, 2, "brass_butterfly_plates", "4 x 38 mm main & sub-throttle brass butterfly valves",
          geom.join(plates, "tb_butterflies"), "brass", pivot=tuple(p_right + ax * 0.052),
          explode_dir=tuple(ax), explode_dist=0.05)
    _comp(asm, 3, "butterfly_shaft_screws", "8 x M3x6 staked brass throttle butterfly JIS screws",
          geom.join(screws, "tb_bf_screws"), "brass", pivot=tuple(p_right + ax * 0.052),
          explode_dir=tuple(ax), explode_dist=0.08)

    # 4. Central cable drum & coaxial return torsion spring
    drum_c = p_right + ax * 0.040 + Vector((PITCH / 2, 0, 0))
    drum = hardware.place(hardware.washer("tb_cable_drum", 0.008, 0.036, 0.007), drum_c - Vector((0.0035, 0, 0)), (1, 0, 0))
    tspr = hardware.place(hardware.coil_spring("tb_ret_spring", 0.022, 0.0020, 0.014, coils=4.5),
                          drum_c + Vector((0.005, 0, 0)), (1, 0, 0))
    _comp(asm, 4, "cable_drum_and_spring", "Throttle cable pulley sector & return torsion spring",
          geom.join([drum, tspr], "tb_drum_spring"), "zinc_steel", pivot=tuple(drum_c),
          explode_dir=(0, 1, 0), explode_dist=0.05)

    # 5..7. Throttle position sensor (TPS, 21176) on right shaft end + 2x M4 button Allen screws
    tps_c = p_right + ax * 0.040 + Vector((-0.035, 0, 0))
    tps = geom.cylinder("tb_tps_sensor", 0.018, 0.016, segments=22, axis="X", center=tuple(tps_c))
    _comp(asm, 5, "throttle_position_sensor", "Main throttle position sensor (TPS, 21176)",
          tps, "plastic_black_gloss", pivot=tuple(tps_c), explode_dir=(-1, 0, 0), explode_dist=0.06)

    for b_i, dz in enumerate((-0.013, 0.013), start=1):
        bp = tps_c + Vector((-0.008, 0, dz))
        ts = hardware.place(hardware.button_bolt(f"tps_scr_{b_i}", 0.004, 0.012), bp, (-1, 0, 0))
        _comp(asm, 5 + b_i, f"tps_screw_{b_i}", f"TPS calibration Torx/Allen screw M4x12 #{b_i}",
              ts, "zinc_steel", pivot=tuple(bp), explode_dir=(-1, 0, 0), explode_dist=0.09)

    # 8..13. 2x Fuel injectors (49033) + O-rings, extruded fuel delivery rail, and 2x M5x16 rail bolts
    n = 8
    rail_pts = []
    for i_idx, (s, side) in enumerate(((-1, "right"), (1, "left")), start=1):
        x = s * PITCH / 2
        port = _cyl_point(0.215, -0.0775, x)
        inj_tip = port + ax * 0.032 + perp_y * 0.016
        inj_top = inj_tip + perp_y * 0.038 + ax * 0.012
        rail_pts.append(inj_top)
        inj_dir = (inj_top - inj_tip).normalized()
        inj = geom.cylinder_between(f"fuel_injector_{side}", inj_tip, inj_top, 0.0072, segments=18)
        _comp(asm, n, f"fuel_injector_{side}", f"12-hole fine-atomizing fuel injector, {side} (49033)",
              inj, "plastic_black_gloss", pivot=tuple((inj_tip + inj_top) * 0.5),
              explode_dir=tuple(inj_dir), explode_dist=0.07)
        n += 1

        ior = hardware.place(hardware.o_ring(f"inj_oring_{side}", 0.008, 0.002), inj_tip + inj_dir * 0.004, inj_dir)
        _comp(asm, n, f"injector_o_ring_{side}", f"Fuel injector FKM viton O-ring, {side} (92055)",
              ior, "rubber", pivot=tuple(inj_tip), explode_dir=tuple(inj_dir), explode_dist=0.04)
        n += 1

    rail_c = (rail_pts[0] + rail_pts[1]) * 0.5
    rail = geom.join([
        geom.cylinder_between("fuel_rail_pipe", rail_pts[0] - Vector((0.022, 0, 0)),
                              rail_pts[1] + Vector((0.022, 0, 0)), 0.0095, segments=20),
        geom.cylinder_between("fuel_inlet_spigot", rail_c, rail_c + Vector((0, 0.026, -0.010)), 0.005, segments=14),
    ], "fuel_delivery_rail")
    _comp(asm, n, "fuel_delivery_rail", "High-pressure aluminium fuel delivery rail (16163)",
          rail, "black_anodised", pivot=tuple(rail_c), explode_dir=tuple(perp_y), explode_dist=0.11)
    n += 1

    for b_i, bx in enumerate((-0.026, 0.026), start=1):
        bp = rail_c + Vector((bx, 0, 0)) + perp_y * 0.010
        rb = hardware.place(hardware.hex_bolt(f"rail_bolt_{b_i}", 0.005, 0.016, flange=True), bp, perp_y)
        _comp(asm, n, f"fuel_rail_bolt_{b_i}", f"Fuel delivery rail flange bolt M5x16 #{b_i}",
              rb, "zinc_steel", pivot=tuple(bp), explode_dir=tuple(perp_y), explode_dist=0.14, torque_nm=7)
        n += 1

    # Rubber spigot boots & 2x band clamps (92173)
    for b_i, (s, side) in enumerate(((-1, "right"), (1, "left")), start=1):
        x = s * PITCH / 2
        port = _cyl_point(0.215, -0.0775, x)
        boot = hardware.place(hardware.washer(f"tb_boot_{side}", 0.038, 0.052, 0.020, chamfer=False), port, ax)
        _comp(asm, n, f"intake_spigot_boot_{side}", f"Rubber throttle-body spigot sleeve, {side}",
              boot, "rubber", pivot=tuple(port + ax * 0.010), explode_dir=tuple(-ax), explode_dist=0.05)
        n += 1

        cl = _hose_clamp(f"tb_clamp_{side}", port + ax * 0.010, ax, r_hose=0.026)
        _comp(asm, n, f"spigot_clamp_{side}", f"Throttle body band clamp, {side} (92173)",
              cl, "zinc_steel", pivot=tuple(port + ax * 0.010), explode_dir=(s, 0, 0), explode_dist=0.06)
        n += 1


def _intake_duct():
    """Fiche E1130: forward snorkel air intake duct (14073) & retaining lip/clamp."""
    asm = parts.register_assembly(
        SYSTEM, 18, "intake_duct",
        "Forward air-cleaner intake snorkel duct assembly (14073)",
        pivot=(0.0, -0.180, 0.805), explode_dir=(0, -1, 0.5), explode_dist=0.20,
    )

    duct = geom.tube("intake_duct_tube", [
        (0.0, AIRBOX_Y[0] + 0.02, 0.790), (0.0, -0.180, 0.805), (0.0, -0.240, 0.818),
    ], 0.028, segments=24, caps=True)
    mouth = geom.cylinder_between("intake_mouth", Vector((0.0, -0.236, 0.817)),
                                  Vector((0.0, -0.252, 0.820)), 0.036, segments=28)
    d_obj = geom.join([duct, mouth], "intake_snorkel_14073")
    _comp(asm, 1, "snorkel_duct", "Moulded rubber forward air intake duct (14073)",
          d_obj, "rubber", pivot=(0.0, -0.180, 0.805))

    collar = _hose_clamp("intake_duct_clamp", (0.0, AIRBOX_Y[0] + 0.008, 0.793), (0, -1, 0.15), r_hose=0.029)
    _comp(asm, 2, "duct_retaining_clamp", "Airbox snorkel retaining band clamp (92173)",
          collar, "zinc_steel", pivot=(0.0, AIRBOX_Y[0] + 0.008, 0.793),
          explode_dir=(0, -1, 0.3), explode_dist=0.06)
