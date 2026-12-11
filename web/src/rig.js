// Animation rig: engine, drivetrain, suspension and steering, driven by the
// metadata the Blender pipeline exports on each part (glTF extras).
//
// glTF space: +X rider's left, +Y up, +Z forwards. A positive rotation about
// +X turns "up" towards "forwards", the direction the wheels and crank turn.
import * as THREE from 'three';

const X = new THREE.Vector3(1, 0, 0);
const IDLE_RPM = 1200;
const STARTER_RPM = 280;
const REDLINE = 10500;              // the dyno slider's top end
const AMBIENT_C = 30;
const FAN_ROTOR = 'SYS-D_35_radiator_fan_rotor';
const DEG = Math.PI / 180;

// Blender-space "x,y,z" metadata -> glTF vector.
function blenderVec(s) {
  const [x, y, z] = s.split(',').map(Number);
  return new THREE.Vector3(x, z, -y);
}
function vec(s) { return new THREE.Vector3(...s.split(',').map(Number)); }

const rotAbout = (point, axis, angle) =>
  new THREE.Matrix4().makeTranslation(point.x, point.y, point.z)
    .multiply(new THREE.Matrix4().makeRotationAxis(axis, angle))
    .multiply(new THREE.Matrix4().makeTranslation(-point.x, -point.y, -point.z));
const move = (v) => new THREE.Matrix4().makeTranslation(v.x, v.y, v.z);

// Parts that steer with the yokes; the first group is unsprung (moves with the fork travel).
const FRONT_UNSPRUNG = ['SYS-B_03_fork_inner_right', 'SYS-B_04_fork_inner_left', 'SYS-C_01_front_wheel',
  'SYS-C_02_front_tyre', 'SYS-C_03_front_disc_right', 'SYS-C_04_front_disc_left', 'SYS-C_05_front_caliper_right',
  'SYS-C_06_front_caliper_left', 'SYS-C_07_front_axle', 'SYS-E_07_front_fender'];
const FRONT_SPINS = ['SYS-C_01_front_wheel', 'SYS-C_02_front_tyre', 'SYS-C_03_front_disc_right', 'SYS-C_04_front_disc_left'];
const STEERED_SPRUNG = ['SYS-B_01_fork_outer_right', 'SYS-B_02_fork_outer_left', 'SYS-B_05_lower_yoke', 'SYS-B_06_top_yoke'];
const REAR_UNSPRUNG = ['SYS-A_02_swingarm', 'SYS-A_04_chain_adjusters', 'SYS-A_05_chain_slider', 'SYS-C_08_rear_wheel',
  'SYS-C_09_rear_tyre', 'SYS-C_10_rear_disc', 'SYS-C_11_rear_caliper', 'SYS-C_12_rear_axle', 'SYS-D_11_rear_sprocket'];
const REAR_SPINS = ['SYS-C_08_rear_wheel', 'SYS-C_09_rear_tyre', 'SYS-C_10_rear_disc', 'SYS-D_11_rear_sprocket'];

// 6-speed shift cam drum target index angles (deg) & fork + sliding dog-gear axial throws (metres along +X) for gears [N, 1..6].
const DRUM_ANGLES_DEG = [0, 36, 90, 144, 198, 252, 306];
const FORK_THROWS_M = {
  'SYS-D_37-03_mainshaft_fork_3_4': [0, 0, 0, -0.0052, 0.0052, 0, 0],
  'SYS-D_37-04_counter_fork_5': [0, 0.0055, 0, 0, 0, -0.0055, 0],
  'SYS-D_37-05_counter_fork_6': [0, 0, -0.0055, 0, 0, 0, 0.0055],
  // Sliding constant-mesh dog gears coupled directly to the 3 selector fork crescents:
  'SYS-D_32-04_main_gear_3': [0, 0, 0, -0.0052, 0, 0, 0],
  'SYS-D_32-05_main_gear_4': [0, 0, 0, 0, 0.0052, 0, 0],
  'SYS-D_33-06_counter_gear_5': [0, 0.0055, 0, 0, 0, -0.0055, 0],
  'SYS-D_33-03_counter_gear_6': [0, 0, -0.0055, 0, 0, 0, 0.0055],
};
const WINDSCREEN_AXIS = new THREE.Vector3(0, 0.878, -0.478).normalize();
const WINDSCREEN_MOVING = [
  'SYS-E_05-01_polycarbonate_screen', 'SYS-E_05-04_height_release_latch',
  'SYS-E_05-05_screen_allen_screw_1', 'SYS-E_05-06_screen_well_nut_1',
  'SYS-E_05-07_screen_allen_screw_2', 'SYS-E_05-08_screen_well_nut_2',
  'SYS-E_05-09_screen_allen_screw_3', 'SYS-E_05-10_screen_well_nut_3',
  'SYS-E_05-11_screen_allen_screw_4', 'SYS-E_05-12_screen_well_nut_4',
];
const SIDESTAND_AXIS = new THREE.Vector3(0.95, 0.0, -0.31).normalize();
const SIDESTAND_MOVING = [
  'SYS-F_14-01_forged_side_stand', 'SYS-F_14-05_outer_return_spring', 'SYS-F_14-06_inner_return_spring',
];
const Y_UP = new THREE.Vector3(0, 1, 0);

export class Rig {
  constructor(parts) {
    this.parts = parts;
    this.state = {
      crank: 0, rpm: 1200, gear: 0, running: false, timeScale: 0.02,
      front: 0, rear: 0, steer: 0, windscreen: 0, sideStand: 0, clutch: 0, brake: 0,
    };
    this.slewed = { drumDeg: 0, forks: {}, windscreenM: 0, standDeg: 0, clutch: 0, brake: 0 };
    this.poses = null;
    this.engine = { rpm: 0, mode: 'off', t: 0, load: 0, combustion: false, cutUntil: 0 };
    this.cooling = { temp: AMBIENT_C, fanOn: false, fanSpeed: 0, fanAngle: 0 };
    const p = (code) => parts.get(code);
    // Pivots come from metadata: node transforms also hold mesh-quantization offsets.
    const pos = (code) => new THREE.Vector3(...p(code).extras.pivot_gltf);
    // Needs a model exported with pivots in its metadata; older builds leave the rig off.
    this.ok = ['SYS-D_19_crankshaft', 'SYS-A_02_swingarm', 'SYS-B_05_lower_yoke']
      .every((c) => parts.has(c) && Array.isArray(parts.get(c).extras.pivot_gltf));
    if (!this.ok) return;
    this.pos = pos;
    const rotor = parts.get(FAN_ROTOR);
    this.fan = rotor && rotor.extras.spin_axis_gltf
      ? { axis: vec(rotor.extras.spin_axis_gltf).normalize(), centre: pos(FAN_ROTOR), rpm: rotor.extras.fan_rpm || 2400 }
      : null;
    const shroud = parts.get('SYS-D_14_radiator_fan')?.extras || {};
    this.fanOnC = shroud.switch_on_c || 95;
    this.fanOffC = shroud.switch_off_c || 91;

    // Engine geometry.
    this.crankC = pos('SYS-D_19_crankshaft');
    const piston = p('SYS-D_22_piston_right').extras;
    this.cylAxis = vec(piston.slide_axis_gltf).normalize();
    this.cylFwd = new THREE.Vector3().crossVectors(X, this.cylAxis).normalize();     // up -> forwards
    this.R = p('SYS-D_19_crankshaft').extras.stroke_mm / 2000;
    this.L = p('SYS-D_20_con_rod_right').extras.rod_length_mm / 1000;
    this.cyl = [0, 1].map((k) => {
      const side = k === 0 ? 'right' : 'left';
      const rod = p(`SYS-D_${20 + k}_con_rod_${side}`);
      const pin0 = pos(`SYS-D_${20 + k}_con_rod_${side}`);
      return {
        phase: k * 180,
        x: pin0.x - this.crankC.x,
        rod: `SYS-D_${20 + k}_con_rod_${side}`,
        piston: `SYS-D_${22 + k}_piston_${side}`,
        pin0,
        small0: blenderVec(rod.extras.small_end),
        valves: {
          intake: { code: `SYS-D_${26 + 2 * k}_valves_intake_${side}` },
          exhaust: { code: `SYS-D_${27 + 2 * k}_valves_exhaust_${side}` },
        },
      };
    });
    for (const c of this.cyl) {
      for (const v of Object.values(c.valves)) v.axis = vec(p(v.code).extras.lift_axis_gltf).normalize();
    }
    const cam = p('SYS-D_24_intake_camshaft').extras;
    this.lobeLift = (cam.lobe_lift_mm || 8.5) / 1000;
    this.peak = { intake: cam.peak_lift_crank_deg, exhaust: p('SYS-D_25_exhaust_camshaft').extras.peak_lift_crank_deg };

    // Drivetrain ratios (all official: primary 88/42, gearbox, final 46/15).
    this.primary = p('SYS-D_31_clutch').extras.primary_teeth / p('SYS-D_19_crankshaft').extras.primary_teeth;
    this.gears = Object.fromEntries(
      p('SYS-D_33_countershaft').extras.ratios.split(', ').map((s) => {
        const [g, t] = s.split(':');
        const [driven, drive] = t.split('/').map(Number);
        return [Number(g), driven / drive];
      }),
    );
    this.final = p('SYS-D_11_rear_sprocket').extras.teeth / p('SYS-D_10_front_sprocket').extras.teeth;
    this.rearR = p('SYS-C_09_rear_tyre').extras.outer_diameter_mm / 2000;
    this.frontR = p('SYS-C_02_front_tyre').extras.outer_diameter_mm / 2000;

    // Chassis geometry.
    this.steerP = pos('SYS-B_05_lower_yoke');
    this.steerAxis = pos('SYS-B_06_top_yoke').sub(this.steerP).normalize();
    this.pivot = pos('SYS-A_02_swingarm');
    this.rearAxle = pos('SYS-C_08_rear_wheel');
    this.frontAxle = pos('SYS-C_01_front_wheel');
    this.swingLen = this.rearAxle.distanceTo(this.pivot);
    this.shockUpper = pos('SYS-B_07_rear_shock');
    this.shockLower = blenderVec(p('SYS-A_02_swingarm').extras.shock_lower_mount);
    this.drumC = parts.has('SYS-D_36_shift_drum') ? pos('SYS-D_36_shift_drum') : null;
    this.oilPumpC = parts.has('SYS-D_38_oil_pump') ? pos('SYS-D_38_oil_pump') : null;
    this.sideStandC = parts.has('SYS-F_14_side_stand') ? pos('SYS-F_14_side_stand') : null;
    this.clutchLeverPiv = parts.has('SYS-F_05-09_lever_pivot_bolt') ? pos('SYS-F_05-09_lever_pivot_bolt') : null;
    this.brakeLeverPiv = parts.has('SYS-F_04-10_lever_pivot_bolt') ? pos('SYS-F_04-10_lever_pivot_bolt') : null;
    this.brakePedalPiv = parts.has('SYS-F_12_brake_pedal') ? pos('SYS-F_12_brake_pedal') : null;
    this.clutchArmPiv = parts.has('SYS-D_05-28_clutch_release_arm') ? pos('SYS-D_05-28_clutch_release_arm') : null;
    this.wheelAngle = { front: 0, rear: 0 };
    this.counterAngle = 0;
  }

  // Valve lift (m) for a cylinder at a crank angle: follows the cam lobe profile.
  lift(kind, cyl, crankDeg) {
    let d = (crankDeg - cyl.phase - this.peak[kind]) / 2;      // cam degrees from peak lift
    d = ((d + 180) % 360 + 360) % 360 - 180;
    const c = Math.cos(d * DEG);
    return c > 0 ? this.lobeLift * c ** 3 : 0;
  }

  // Piston pin distance from the crank along the cylinder axis.
  pinDist(theta) {
    return this.R * Math.cos(theta) + Math.sqrt(this.L ** 2 - (this.R * Math.sin(theta)) ** 2);
  }

  readouts() {
    const s = this.state;
    const e = this.engine;
    const engage = Math.max(0, 1 - (this.slewed?.clutch || 0) * 1.15);
    const wheelRpm = (s.gear && engage > 0.02) ? (e.rpm * engage) / this.primary / this.gears[s.gear] / this.final : 0;
    const c = this.cooling;
    return { rpm: e.rpm, gear: s.gear, kmh: wheelRpm * 2 * Math.PI * this.rearR * 60 / 1000, mode: e.mode,
      coolant: c.temp, fanOn: c.fanOn };
  }

  // Engine speed dynamics, in real time (slow motion only slows the picture). state.rpm is the
  // throttle target; engine.rpm is what the crank actually does: the starter cranks it, it
  // catches with a flare, revs up and down at finite rates (slower in gear, with the dyno
  // roller to spin up), bounces off the rev limiter and spins down when switched off.
  // The sound follows engine.rpm, engine.load and engine.combustion.
  _engineStep(dt) {
    const s = this.state;
    const e = this.engine;
    if (s.running && (e.mode === 'off' || e.mode === 'stopping')) { e.mode = 'cranking'; e.t = 0; }
    if (!s.running && (e.mode === 'cranking' || e.mode === 'running')) e.mode = 'stopping';
    e.t += dt;
    const prev = e.rpm;
    if (e.mode === 'cranking') {
      e.rpm = Math.min(STARTER_RPM, e.rpm + 2500 * dt);
      if (e.t > 0.75) { e.mode = 'running'; e.rpm = IDLE_RPM + 550; e.t = 0; }      // catches and flares
    } else if (e.mode === 'running') {
      const target = Math.max(IDLE_RPM, Math.min(s.rpm, REDLINE)) + (s.rpm <= IDLE_RPM ? 12 * Math.sin(e.t * 4.4) : 0);
      const up = 9000 / (1 + 0.5 * s.gear);
      const down = 3800 / (1 + 0.3 * s.gear);
      if (e.cutUntil > e.t) e.rpm -= (6000 / (1 + 0.5 * s.gear)) * dt;            // spark cut: engine braking
      else e.rpm += Math.max(-down * dt, Math.min(up * dt, target - e.rpm));
    } else if (e.mode === 'stopping') {
      e.rpm = Math.max(0, e.rpm * Math.exp(-dt / 0.35) - 160 * dt);
      if (e.rpm < 25) { e.rpm = 0; e.mode = 'off'; }
    }
    // Load: high while accelerating, near zero on the overrun, light when holding steady.
    const accel = dt > 0 ? (e.rpm - prev) / dt : 0;
    const steady = 0.16 + 0.45 * (e.rpm / REDLINE) * (s.gear ? 1 : 0.45);
    const want = e.mode !== 'running' ? 0 : accel > 300 ? 1 : accel < -300 ? 0.02 : steady;
    e.load += (want - e.load) * Math.min(1, dt / 0.08);
    // Rev limiter: cuts the spark in short bursts once the crank reaches the redline.
    if (e.mode === 'running' && !(e.cutUntil > e.t) && e.rpm >= REDLINE - 5) e.cutUntil = e.t + 0.035;
    e.combustion = e.mode === 'running' && !(e.cutUntil > e.t);
  }

  // Coolant temperature, in real time but about 6x faster than a real engine so the fan cuts in
  // within a minute of idling. Combustion heats the coolant (more with revs and load); below the
  // thermostat (80-88 C) little of it reaches the radiator. On the dyno the bike doesn't move, so
  // the radiator only sees air when the fan runs: on at 95 C, off at 91 C, as on the real bike.
  _coolingStep(dt) {
    const e = this.engine;
    const c = this.cooling;
    const r = e.rpm / REDLINE;
    const heat = e.combustion ? 1.0 + 2.2 * e.load * r + 0.4 * r : 0;                // C per second
    const open = Math.min(1, Math.max(0, (c.temp - 80) / 8));                         // thermostat
    const airflow = 0.05 + 0.5 * c.fanSpeed;
    const cool = (open * airflow * 0.06 + 0.004) * (c.temp - AMBIENT_C);
    c.temp = Math.min(125, Math.max(AMBIENT_C, c.temp + (heat - cool) * dt));
    if (!this.state.running) c.fanOn = false;                 // the fan only runs with the ignition on
    else if (c.temp >= this.fanOnC) c.fanOn = true;
    else if (c.temp <= this.fanOffC) c.fanOn = false;
    // The fan spins up and down over about half a second.
    c.fanSpeed += ((c.fanOn ? 1 : 0) - c.fanSpeed) * Math.min(1, dt / 0.5);
  }

  update(dt) {
    if (!this.ok) return new Map();
    const s = this.state;
    this._engineStep(dt);
    this._coolingStep(dt);
    if (this.fan) this.cooling.fanAngle += this.cooling.fanSpeed * (this.fan.rpm / 60) * 2 * Math.PI * dt * s.timeScale;
    const slewFast = Math.min(1, dt * 14);
    this.slewed.clutch += ((s.clutch || 0) - this.slewed.clutch) * slewFast;
    this.slewed.brake += ((s.brake || 0) - this.slewed.brake) * slewFast;
    const engage = Math.max(0, 1 - this.slewed.clutch * 1.15);

    if (this.engine.rpm > 0) {
      const dTheta = (this.engine.rpm / 60) * 360 * dt * s.timeScale;       // degrees
      s.crank = (s.crank + dTheta) % 7200;
      if (s.gear && engage > 0.02) {
        const counterDeg = (dTheta * engage) / this.primary / this.gears[s.gear];
        this.counterAngle += counterDeg * DEG;
        const wheelDeg = counterDeg / this.final;
        this.wheelAngle.rear += wheelDeg * DEG;
        this.wheelAngle.front += wheelDeg * DEG * (this.rearR / this.frontR);
      }
    }
    const m = new Map();
    const th = s.crank * DEG;
    const pos = this.pos;

    // Engine.
    m.set('SYS-D_19_crankshaft', rotAbout(this.crankC, X, th));
    for (const c of this.cyl) {
      const local = th - c.phase * DEG;                    // angle from this cylinder's TDC
      const pin = this.crankC.clone().add(new THREE.Vector3(c.x, 0, 0))
        .addScaledVector(this.cylAxis, this.R * Math.cos(local)).addScaledVector(this.cylFwd, this.R * Math.sin(local));
      const small = this.crankC.clone().add(new THREE.Vector3(c.x, 0, 0)).addScaledVector(this.cylAxis, this.pinDist(local));
      const small0 = c.small0;
      const ang = (a, b) => Math.atan2(b.z - a.z, b.y - a.y);
      m.set(c.piston, move(small.clone().sub(small0)));
      m.set(c.rod, move(pin.clone().sub(c.pin0)).multiply(rotAbout(c.pin0, X, ang(pin, small) - ang(c.pin0, small0))));
      for (const [kind, v] of Object.entries(c.valves)) {
        // Valves move down into the cylinder, against their stem axis.
        m.set(v.code, move(v.axis.clone().multiplyScalar(-this.lift(kind, c, s.crank))));
      }
    }
    for (const code of ['SYS-D_24_intake_camshaft', 'SYS-D_25_exhaust_camshaft']) {
      m.set(code, rotAbout(pos(code), X, th / 2));
    }
    const clutchC = pos('SYS-D_31_clutch');
    const mainAngle = -th / this.primary;
    m.set('SYS-D_31_clutch', rotAbout(clutchC, X, mainAngle));
    m.set('SYS-D_32_mainshaft', rotAbout(clutchC, X, mainAngle));
    const outC = pos('SYS-D_33_countershaft');
    m.set('SYS-D_33_countershaft', rotAbout(outC, X, this.counterAngle));
    m.set('SYS-D_10_front_sprocket', rotAbout(outC, X, this.counterAngle));
    m.set('SYS-D_34_balancer', rotAbout(pos('SYS-D_34_balancer'), X, -th));
    if (this.fan) m.set(FAN_ROTOR, rotAbout(this.fan.centre, this.fan.axis, this.cooling.fanAngle));

    // Trochoid oil pump rotor & 39T driven gear driven off the clutch primary basket.
    if (this.oilPumpC) {
      const pumpRot = rotAbout(this.oilPumpC, X, mainAngle * (88 / 39));
      m.set('SYS-D_38-02_trochoid_rotor_set', pumpRot);
      m.set('SYS-D_38-03_pump_driven_gear_39t', pumpRot);
    }

    // 6-speed shift cam drum & 3 sliding selector forks (driven live by gear buttons N, 1..6!).
    const slewK = Math.min(1, dt * 11);
    const targetDrum = DRUM_ANGLES_DEG[s.gear] ?? 0;
    this.slewed.drumDeg += (targetDrum - this.slewed.drumDeg) * slewK;
    if (this.drumC) {
      m.set('SYS-D_36_shift_drum', rotAbout(this.drumC, X, this.slewed.drumDeg * DEG));
    }
    for (const [fCode, throws] of Object.entries(FORK_THROWS_M)) {
      const wantX = throws[s.gear] ?? 0;
      const curX = (this.slewed.forks[fCode] ?? 0) + (wantX - (this.slewed.forks[fCode] ?? 0)) * slewK;
      this.slewed.forks[fCode] = curX;
      if (Math.abs(curX) > 1e-5) m.set(fCode, move(new THREE.Vector3(curX, 0, 0)));
    }

    // 4-position height-adjustable windscreen (0..3 -> 0..80 mm travel along sliding rails).
    const wantWs = (Math.max(0, Math.min(3, s.windscreen || 0)) / 3) * 0.080;
    this.slewed.windscreenM += (wantWs - this.slewed.windscreenM) * slewK;
    if (Math.abs(this.slewed.windscreenM) > 1e-5) {
      const T_ws = move(WINDSCREEN_AXIS.clone().multiplyScalar(this.slewed.windscreenM));
      for (const c of WINDSCREEN_MOVING) m.set(c, T_ws);
    }

    // Retractable / deployable forged side stand (0 = stowed, 1 = deployed onto ground).
    const wantStand = s.sideStand ? -78 : 0;
    this.slewed.standDeg += (wantStand - this.slewed.standDeg) * Math.min(1, dt * 8);
    if (this.sideStandC && Math.abs(this.slewed.standDeg) > 0.02) {
      const R_stand = rotAbout(this.sideStandC, SIDESTAND_AXIS, this.slewed.standDeg * DEG);
      for (const c of SIDESTAND_MOVING) m.set(c, R_stand);
    }

    // Clutch actuation: handlebar lever squeeze -> release arm rotation -> mushroom pull-rod & pressure-plate lift!
    if (this.slewed.clutch > 1e-3) {
      const cl = this.slewed.clutch;
      const steerPiv = pos('SYS-F_05_clutch_lever');
      if (this.clutchLeverPiv) {
        const localPiv = this.clutchLeverPiv.clone().sub(steerPiv);
        m.set('SYS-F_05-07_clutch_lever_blade', rotAbout(localPiv, Y_UP, cl * 18 * DEG));
      }
      if (this.clutchArmPiv) {
        const coverPiv = pos('SYS-D_05_clutch_cover');
        m.set('SYS-D_05-28_clutch_release_arm', rotAbout(this.clutchArmPiv.clone().sub(coverPiv), Y_UP, -cl * 24 * DEG));
      }
      const liftX = move(new THREE.Vector3(-0.0024 * cl, 0, 0));
      m.set('SYS-D_31-19_pressure_plate', liftX);
      m.set('SYS-D_31-30_release_ball_bearing', liftX);
      m.set('SYS-D_31-31_release_pull_rod', liftX);
    }

    // Front & rear brake actuation: hand lever squeeze, foot pedal depression & high-intensity LED stop lamp!
    if (this.slewed.brake > 1e-3) {
      const br = this.slewed.brake;
      const fmcPiv = pos('SYS-F_04_front_brake_master');
      if (this.brakeLeverPiv) {
        m.set('SYS-F_04-08_brake_lever_blade', rotAbout(this.brakeLeverPiv.clone().sub(fmcPiv), Y_UP, -br * 15 * DEG));
      }
      if (this.brakePedalPiv) {
        m.set('SYS-F_12-01_forged_brake_pedal', rotAbout(new THREE.Vector3(0, 0, 0), X, -br * 13 * DEG));
      }
    }
    const tailLed = this.parts.get('SYS-E_11-02_led_emitter_board')?.meshes?.[0]?.material;
    if (tailLed && tailLed.emissiveIntensity !== undefined) {
      tailLed.emissiveIntensity = s.running ? (1.4 + 2.8 * this.slewed.brake) : (2.8 * this.slewed.brake);
    }

    // Rear suspension: the swingarm turns about its pivot so the axle rises by the travel.
    const swing = Math.asin(Math.min(0.99, s.rear / this.swingLen));
    const R_swing = rotAbout(this.pivot, X, -swing * Math.sign(this.rearAxle.z - this.pivot.z || -1));
    for (const code of REAR_UNSPRUNG) {
      let mat = R_swing.clone();
      if (REAR_SPINS.includes(code)) mat.multiply(rotAbout(this.rearAxle, X, this.wheelAngle.rear));
      m.set(code, mat);
    }
    // Shock: re-aim from its fixed upper eye to the moved lower eye, and squash the spring.
    const lower = this.shockLower.clone().applyMatrix4(R_swing);
    const d0 = this.shockLower.clone().sub(this.shockUpper);
    const d1 = lower.clone().sub(this.shockUpper);
    const q = new THREE.Quaternion().setFromUnitVectors(d0.clone().normalize(), d1.clone().normalize());
    const R_shock = move(this.shockUpper).multiply(new THREE.Matrix4().makeRotationFromQuaternion(q)).multiply(move(this.shockUpper.clone().negate()));
    m.set('SYS-B_07_rear_shock', R_shock);
    // The rod and lower eye follow the lower eye: re-aimed with the body, then slid onto the eye.
    const aimedLower = this.shockLower.clone().applyMatrix4(R_shock);
    m.set('SYS-B_10_rear_shock_lower', move(lower.clone().sub(aimedLower)).multiply(R_shock));
    m.set('SYS-B_09_preload_adjuster', new THREE.Matrix4());
    const f = d1.length() / d0.length();
    const a = d0.clone().normalize();
    const S = new THREE.Matrix4().set(                  // scale by f along a, about the upper eye
      1 + (f - 1) * a.x * a.x, (f - 1) * a.x * a.y, (f - 1) * a.x * a.z, 0,
      (f - 1) * a.y * a.x, 1 + (f - 1) * a.y * a.y, (f - 1) * a.y * a.z, 0,
      (f - 1) * a.z * a.x, (f - 1) * a.z * a.y, 1 + (f - 1) * a.z * a.z, 0,
      0, 0, 0, 1);
    m.set('SYS-B_08_rear_shock_spring', R_shock.clone().multiply(move(this.shockUpper)).multiply(S).multiply(move(this.shockUpper.clone().negate())));

    // Front: steer about the steering axis; the unsprung end also slides up the fork.
    const R_steer = rotAbout(this.steerP, this.steerAxis, s.steer * DEG);
    for (const code of STEERED_SPRUNG) m.set(code, R_steer.clone());
    for (const [code, part] of this.parts) if (part.extras.steers) m.set(code, R_steer.clone());
    const T_fork = move(this.steerAxis.clone().multiplyScalar(s.front));
    const R_frontUnsprung = R_steer.clone().multiply(T_fork);
    for (const code of FRONT_UNSPRUNG) {
      const mat = R_frontUnsprung.clone();
      if (FRONT_SPINS.includes(code)) mat.multiply(rotAbout(this.frontAxle, X, this.wheelAngle.front));
      m.set(code, mat);
    }

    // Lock hydraulic brake banjos, over-fender crossover hose & lower-yoke clamp to their moving mounts.
    for (const code of ['SYS-C_14-04_master_banjo_fitting', 'SYS-C_14-07_lower_yoke_hose_clamp', 'SYS-C_14-08_hose_clamp_bolt']) {
      m.set(code, R_steer.clone());
    }
    for (const code of ['SYS-C_14-03_caliper_crossover_hose', 'SYS-C_14-05_right_caliper_banjo_fitting', 'SYS-C_14-06_left_caliper_banjo_fitting']) {
      m.set(code, R_frontUnsprung.clone());
    }
    m.set('SYS-C_15-04_rear_caliper_banjo_fitting', R_swing.clone());

    this.poses = { R_steer, R_frontUnsprung, R_swing, steer: s.steer, front: s.front, rear: s.rear };
    return m;
  }
}
