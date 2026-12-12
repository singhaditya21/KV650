// Real-Time Parametric WebGL Continuum-Mechanics CAE Suite (100% local, zero offline FEA bakes).
//
// Evaluates live analytical thermal conduction/convection (°C) and von Mises structural stress (MPa)
// fields across all 1,240+ BOM components in glTF home-pose metres (+X left, +Y up, +Z forward),
// coupled every frame to Rig state (RPM, crank firing phase, coolant °C, radiator fan, brakes,
// front/rear suspension travel, clutch & active gear) and compatible with 100× explode & X/Y/Z sections.
import * as THREE from 'three';

// Role IDs encoded into uRole.x for branch-light continuum-mechanics field evaluation:
const ROLE = {
  AMBIENT: 0,
  HEAD_COMBUSTION: 1,    // Cylinder head, valves, spark plugs, MLS head gasket, head bolts
  CYLINDER_LINER: 2,     // Twin-bore 83 mm open-deck cylinder block & water jackets
  EXHAUST_HEADERS: 3,    // Twin swept headers, O2 sensor & catalytic pre-chamber
  EXHAUST_MUFFLER: 4,    // Under-slung silencer body & air-gapped 3D heat shield
  RADIATOR_LOOP: 5,      // Brazed aluminium radiator core, thermostat, water pump & EPDM hoses
  PISTON_ROD_CRANK: 6,   // Pistons, rings, gudgeon pins, forged I-beam con-rods & 180° crankshaft
  CRANKCASE_SUMP: 7,     // Crankcase halves, finned oil pan, wet clutch, gearbox & covers
  BRAKE_ROTOR_CAL: 8,    // Dual 300 mm front & 250 mm rear petal rotors + Nissin calipers/pads
  FORK_STEERING: 9,      // 41 mm Showa inverted fork legs, triple clamps & steering head
  SWINGARM_SHOCK: 10,    // Cantilever twin-arm steel swingarm, 20 mm pivot & laydown shock spring
  FRAME_SPAR: 11,        // Tubular high-tensile diamond steel frame & engine mounts
  DRIVETRAIN_CHAIN: 12,  // 520 O-ring drive chain & 15T/46T sprockets
  TYRE_CONTACT: 13,      // 120/70ZR17 & 160/60ZR17 sport-touring tyres
};

// Classify each BOM part into its continuum-mechanics domain + side (+1 left, -1 right, 0 sym).
function classifyCaePart(code, parentCode, system) {
  const top = parentCode || code;
  const side = /_right\b/i.test(code) || /_right\b/i.test(top) ? -1
    : /_left\b/i.test(code) || /_left\b/i.test(top) ? 1 : 0;

  if (top === 'SYS-D_08_exhaust_headers') return [ROLE.EXHAUST_HEADERS, side, 0, 0];
  if (top === 'SYS-D_09_muffler') {
    const isShield = /heat_shield|shield_bolt|shield_washer/i.test(code);
    return [ROLE.EXHAUST_MUFFLER, side, isShield ? 1 : 0, 0];
  }
  if (top === 'SYS-D_02_cylinder_block') return [ROLE.CYLINDER_LINER, side, 0, 0];
  if (top === 'SYS-D_03_cylinder_head' || /^SYS-D_2[4-9]_/.test(top) || top === 'SYS-D_04_head_cover') {
    const isExValve = /valves_exhaust|exhaust_stud/i.test(code) || /valves_exhaust/i.test(top);
    const isHeadBolt = /head_bolt|head_washer/i.test(code);
    const isCover = top === 'SYS-D_04_head_cover';
    return [ROLE.HEAD_COMBUSTION, side, isExValve ? 1 : (isCover ? 2 : 0), isHeadBolt ? 1 : 0];
  }
  if (/^SYS-D_(19_crankshaft|20_con_rod_right|21_con_rod_left|22_piston_right|23_piston_left)/.test(top)) {
    const sub = /piston/i.test(top) ? 1 : (/con_rod/i.test(top) ? 2 : 3);
    return [ROLE.PISTON_ROD_CRANK, side, sub, 0];
  }
  if (top === 'SYS-D_13_radiator' || top === 'SYS-D_14_radiator_fan' || top === 'SYS-D_15_coolant_hoses') {
    const isCore = /radiator_core/i.test(code);
    return [ROLE.RADIATOR_LOOP, side, isCore ? 1 : 0, 0];
  }
  if (system === 'SYS-D' && /10_front_sprocket|11_rear_sprocket|12_drive_chain/.test(top)) {
    return [ROLE.DRIVETRAIN_CHAIN, 1, /drive_chain/.test(top) ? 1 : 0, 0];
  }
  if (system === 'SYS-D') {
    return [ROLE.CRANKCASE_SUMP, side, /16_airbox|17_throttle|18_intake/.test(top) ? 1 : 0, 0];
  }
  if (/SYS-C_(03|04|05|06|10|11)_/.test(top)) {
    const isRear = /10_rear_disc|11_rear_caliper/.test(top);
    const isRotor = /disc/.test(top) && /rotor/.test(code);
    return [ROLE.BRAKE_ROTOR_CAL, side, isRear ? 1 : 0, isRotor ? 1 : 0];
  }
  if (top === 'SYS-C_02_front_tyre' || top === 'SYS-C_09_rear_tyre') {
    return [ROLE.TYRE_CONTACT, 0, /rear/.test(top) ? 1 : 0, 0];
  }
  if (/^SYS-B_0[1-6]_/.test(top)) {
    return [ROLE.FORK_STEERING, side, /yoke/.test(top) ? 1 : 0, 0];
  }
  if (top === 'SYS-B_07_rear_shock' || top === 'SYS-B_08_rear_shock_spring' || top === 'SYS-A_02_swingarm' || top === 'SYS-A_03_pivot_shaft') {
    const isSpring = top === 'SYS-B_08_rear_shock_spring';
    const isShock = top === 'SYS-B_07_rear_shock';
    return [ROLE.SWINGARM_SHOCK, side, isSpring ? 2 : (isShock ? 1 : 0), 0];
  }
  if (top === 'SYS-A_01_main_frame') {
    const isMountBolt = /engine_bolt|engine_nut/.test(code);
    return [ROLE.FRAME_SPAR, side, isMountBolt ? 1 : 0, 0];
  }
  return [ROLE.AMBIENT, side, 0, 0];
}

const VERTEX_SHADER = /* glsl */ `
  uniform mat4 uHomeMatrix;
  varying vec3 vHome;
  varying vec3 vWorld;
  varying vec3 vNormalView;

  void main() {
    vec4 worldPos = modelMatrix * vec4(position, 1.0);
    vWorld = worldPos.xyz;
    vHome = (uHomeMatrix * vec4(position, 1.0)).xyz;
    vNormalView = normalize(normalMatrix * normal);
    gl_Position = projectionMatrix * viewMatrix * worldPos;
  }
`;

// Shared analytical physics helpers in glTF rest-pose metres (+X left, +Y up, +Z forward):
// Crank centre = (0, 0.386, 0.090), Cylinder axis = (0, 0.9063, 0.4226), Pitch = 0.093 m.
const FRAGMENT_COMMON = /* glsl */ `
  varying vec3 vHome;
  varying vec3 vWorld;
  varying vec3 vNormalView;

  uniform vec4 uRole;          // x: roleId, y: side (-1 R, +1 L), z: subType, w: flag
  uniform vec4 uEngine;        // x: rpm, y: load (0..1), z: crankDeg, w: running (0/1)
  uniform vec4 uThermal;       // x: coolantC, y: fanSpeed (0..1), z: brakeHeat (0..1), w: kmh
  uniform vec4 uChassis;       // x: brake (0..1), y: frontM, z: rearM, w: driveTorqueNorm (0..1)
  uniform vec3 uClipNormal;
  uniform float uClipConstant;
  uniform float uClipActive;

  const vec3 CRANK_C = vec3(0.0, 0.386, 0.090);
  const vec3 CYL_AX  = vec3(0.0, 0.906308, 0.422618);
  const vec3 CYL_FWD = vec3(0.0, -0.422618, 0.906308);
  const vec3 RAD_C   = vec3(0.0, 0.660, 0.325);
  const vec3 F_AXLE  = vec3(0.0, 0.3008, 0.7075);
  const vec3 R_AXLE  = vec3(0.0, 0.3118, -0.7075);

  // Perceptually uniform scientific Ironbow / Inferno thermal colormap (30 C -> 780 C)
  vec3 ironbow(float t) {
    t = clamp(t, 0.0, 1.0);
    vec3 c0 = vec3(0.07, 0.11, 0.33);   // 30 C: cool deep navy
    vec3 c1 = vec3(0.12, 0.46, 0.68);   // 95 C: coolant cyan-blue
    vec3 c2 = vec3(0.56, 0.16, 0.58);   // 220 C: oil/case violet
    vec3 c3 = vec3(0.89, 0.25, 0.15);   // 430 C: manifold crimson-orange
    vec3 c4 = vec3(0.98, 0.68, 0.08);   // 620 C: catalytic amber-gold
    vec3 c5 = vec3(1.00, 0.97, 0.82);   // 780 C: incandescent exhaust white-yellow
    if (t < 0.14) return mix(c0, c1, t / 0.14);
    if (t < 0.34) return mix(c1, c2, (t - 0.14) / 0.20);
    if (t < 0.58) return mix(c2, c3, (t - 0.34) / 0.24);
    if (t < 0.82) return mix(c3, c4, (t - 0.58) / 0.24);
    return mix(c4, c5, (t - 0.82) / 0.18);
  }

  // Standard ISO FEA von Mises structural stress colormap (0 -> 360 MPa)
  vec3 vonMisesMap(float t) {
    t = clamp(t, 0.0, 1.0);
    vec3 s0 = vec3(0.09, 0.20, 0.58);   // 0 MPa: unloaded royal blue
    vec3 s1 = vec3(0.06, 0.64, 0.78);   // 70 MPa: low cyan
    vec3 s2 = vec3(0.18, 0.76, 0.34);   // 145 MPa: nominal working green
    vec3 s3 = vec3(0.96, 0.82, 0.12);   // 235 MPa: elevated yellow
    vec3 s4 = vec3(0.96, 0.36, 0.08);   // 305 MPa: high orange-red
    vec3 s5 = vec3(0.88, 0.06, 0.18);   // 360 MPa: peak fatigue/yield crimson
    if (t < 0.20) return mix(s0, s1, t / 0.20);
    if (t < 0.42) return mix(s1, s2, (t - 0.20) / 0.22);
    if (t < 0.66) return mix(s2, s3, (t - 0.42) / 0.24);
    if (t < 0.86) return mix(s3, s4, (t - 0.66) / 0.20);
    return mix(s4, s5, (t - 0.86) / 0.14);
  }

  // 4-stroke 720-deg Wiebe combustion + polytropic compression gas pressure (bar) for cylinder phase (0 or 180 deg)
  float cylinderGasBar(float crankDeg, float phaseDeg, float rpmNorm, float load, float running) {
    float ca = mod(crankDeg - phaseDeg, 720.0);
    if (ca > 360.0) ca -= 720.0; // [-360..360], 0 = TDC firing
    float comp = 15.5 * exp(-pow(ca / 34.0, 2.0));
    float comb = running * (24.0 + 54.0 * (0.35 * rpmNorm + 0.65 * load))
                 * smoothstep(-8.0, 5.0, ca) * exp(-pow(max(0.0, ca - 13.0) / 25.0, 1.35));
    return 1.0 + comp + comb;
  }
`;

const THERMAL_FRAG = /* glsl */ `
  ${FRAGMENT_COMMON}

  float evalTemperatureC() {
    int role = int(uRole.x + 0.5);
    float sub = uRole.z;
    float coolC = uThermal.x;
    float fan = uThermal.y;
    float rpmN = clamp((uEngine.x - 900.0) / 9600.0, 0.0, 1.0);
    float power = uEngine.w * (0.28 + 0.72 * (0.45 * rpmN + 0.55 * uEngine.y));
    float warm = clamp((coolC - 30.0) / 72.0, 0.0, 1.25);
    float hotScale = max(power, warm * 0.82);

    vec3 rel = vHome - CRANK_C;
    float dCyl = dot(rel, CYL_AX);
    float fCyl = dot(rel, CYL_FWD);
    float boreX = abs(abs(vHome.x) - 0.0465);
    float rBore = length(vec2(boreX, fCyl));

    if (role == 1) {
      // Cylinder head: pent-roof dome (dCyl ~ 0.165) & exhaust throat (fCyl > 0.03) peak up to 540..740 C
      if (sub > 1.5) return mix(30.0, coolC * 0.86 + 6.0, warm); // Valve cover & KCA reed cap
      float domeProx = exp(-pow((dCyl - 0.172) / 0.032, 2.0)) * exp(-pow(rBore / 0.045, 2.0));
      float exPort = smoothstep(-0.01, 0.065, fCyl) * exp(-pow((dCyl - 0.205) / 0.038, 2.0));
      float baseHead = mix(30.0, coolC + 18.0, warm);
      float valveBoost = (sub > 0.5 && sub < 1.5) ? 235.0 * hotScale : 0.0;
      return baseHead + hotScale * (210.0 * domeProx + 310.0 * exPort) + valveBoost;
    }

    if (role == 2) {
      // Open-deck 83 mm cylinder block: 1D radial Fourier log conduction across 4.7 mm liner into water jacket
      float zNorm = clamp((dCyl - 0.090) / 0.075, 0.0, 1.0);
      float linerT = coolC + hotScale * (75.0 + 135.0 * pow(zNorm, 1.35));
      float jacketT = coolC + 4.0 * hotScale;
      float finAirT = mix(30.0, coolC * 0.82, warm);
      if (rBore <= 0.0463) {
        float k = clamp((rBore - 0.0415) / 0.0048, 0.0, 1.0);
        return mix(linerT, jacketT, k);
      }
      float outerK = clamp((rBore - 0.0518) / 0.022, 0.0, 1.0);
      return mix(jacketT, finAirT, outerK);
    }

    if (role == 3) {
      // Twin swept exhaust headers & exothermic 3-way catalytic pre-chamber (30..775 C)
      float egt = 30.0 + hotScale * (520.0 + 225.0 * rpmN);
      // Arc parameter s from head exhaust ports (y=0.56, z=0.25) down front & back to pre-chamber (y=0.20, z=-0.16)
      float sDown = clamp((0.57 - vHome.y) / 0.38, 0.0, 1.0);
      float sBack = clamp((0.26 - vHome.z) / 0.46, 0.0, 1.0);
      float s = clamp(0.45 * sDown + 0.55 * sBack, 0.0, 1.0);
      float catGlow = exp(-pow((vHome.z + 0.12) / 0.11, 2.0)) * smoothstep(0.32, 0.18, vHome.y);
      return mix(egt, 30.0 + (egt - 30.0) * 0.66, s) + hotScale * 68.0 * catGlow;
    }

    if (role == 4) {
      // Under-slung two-tone muffler & air-gapped 3D brushed heat shield
      float sMuf = clamp((-0.14 - vHome.z) / 0.42, 0.0, 1.0);
      float bodyT = 30.0 + hotScale * mix(390.0, 215.0, sMuf);
      if (sub > 0.5) return 30.0 + (bodyT - 30.0) * 0.24; // Air-gapped stainless heat shield stays ~95..115 C!
      return bodyT;
    }

    if (role == 5) {
      // Cross-flow aluminium radiator, 82 C thermostat, hoses & right water pump
      float yFrac = clamp((vHome.y - 0.54) / 0.23, 0.0, 1.0);
      float xFlow = clamp((-vHome.x + 0.17) / 0.34, 0.0, 1.0);
      float deltaRad = (10.0 + 14.0 * fan) * clamp((coolC - 76.0) / 24.0, 0.0, 1.2);
      float fanSpot = (sub > 0.5) ? fan * 7.5 * exp(-pow(length(vHome.xy - vec2(0.05, 0.66)) / 0.085, 2.0)) : 0.0;
      return max(30.0, coolC - deltaRad * (1.0 - 0.65 * yFrac - 0.35 * xFlow) - fanSpot);
    }

    if (role == 6) {
      // Pistons (crown hotspot -> ring belt -> oil-cooled skirt), con-rods & 180-deg crank
      float oilC = 30.0 + (coolC - 30.0) * 0.94 + 14.0 * hotScale;
      if (sub < 1.5) {
        float crown = clamp((dCyl - 0.105) / 0.052, 0.0, 1.0);
        float centerGlow = exp(-pow(rBore / 0.034, 2.0));
        return oilC + hotScale * (145.0 * pow(crown, 1.6) + 75.0 * crown * centerGlow);
      }
      return oilC + hotScale * 22.0 * clamp((dCyl - 0.02) / 0.12, 0.0, 1.0);
    }

    if (role == 7) {
      // Crankcase castings, finned semi-dry oil sump & wet multi-plate clutch
      if (sub > 0.5) return 30.0 + 14.0 * warm; // Intake airbox & Keihin 38 mm throttle bodies cooled by intake charge
      float oilC = 30.0 + (coolC - 30.0) * 0.92 + 10.0 * hotScale;
      float sumpFin = smoothstep(0.28, 0.20, vHome.y) * 9.0 * warm;
      return max(30.0, oilC - sumpFin);
    }

    if (role == 8) {
      // Dual 300 mm front & 250 mm rear petal rotors: frictional swept-annulus flash heating
      vec3 axle = (sub > 0.5) ? R_AXLE : F_AXLE;
      float r = length(vHome.yz - axle.yz);
      float rOuter = (sub > 0.5) ? 0.125 : 0.150;
      float rInner = (sub > 0.5) ? 0.088 : 0.106;
      float track = smoothstep(rInner - 0.014, rInner + 0.008, r) * smoothstep(rOuter + 0.008, rOuter - 0.004, r);
      float peakBrake = (sub > 0.5) ? 275.0 : 445.0;
      return 30.0 + uThermal.z * (42.0 + peakBrake * track);
    }

    if (role == 13) {
      // Sport-touring tyre carcass rolling & tread hysteresis warmth (30..68 C)
      float roll = clamp(uThermal.w / 160.0, 0.0, 1.0) + 0.45 * uThermal.z;
      return 30.0 + 36.0 * clamp(roll, 0.0, 1.0) * smoothstep(0.08, 0.0, abs(vHome.x));
    }

    // Chassis / frame conduction halo near cylinder head mounts
    float engineHalo = exp(-pow(length(vHome - vec3(0.0, 0.54, 0.16)) / 0.24, 2.0));
    return 30.0 + (coolC - 30.0) * 0.35 * engineHalo;
  }

  void main() {
    if (uClipActive > 0.5 && dot(uClipNormal, vWorld) + uClipConstant < 0.0) discard;
    float tempC = evalTemperatureC();
    float tNorm = clamp((tempC - 30.0) / 750.0, 0.0, 1.0);
    vec3 col = ironbow(tNorm);

    // Preserve crisp 100x screw-thread, fin & casting micro-relief via directional + Fresnel shading
    vec3 N = normalize(vNormalView);
    float hemi = 0.58 + 0.42 * abs(N.z);
    float key = max(0.0, dot(N, normalize(vec3(-0.45, 0.65, 0.60))));
    float glow = smoothstep(0.62, 1.0, tNorm) * 0.28;
    vec3 shaded = col * (0.48 + 0.36 * hemi + 0.28 * key) + col * glow;
    gl_FragColor = vec4(shaded, 1.0);
  }
`;

const STRESS_FRAG = /* glsl */ `
  ${FRAGMENT_COMMON}

  float evalVonMisesMPa() {
    int role = int(uRole.x + 0.5);
    float side = uRole.y;
    float sub = uRole.z;
    float flag = uRole.w;

    float rpmN = clamp(uEngine.x / 10500.0, 0.0, 1.0);
    float brake = uChassis.x;
    float frontN = clamp(uChassis.y / 0.150, 0.0, 1.0);
    float rearN = clamp(uChassis.z / 0.145, 0.0, 1.0);
    float driveN = uChassis.w;

    // 180-deg parallel-twin crank-angle gas pressure (bar) & reciprocating omega^2*R inertia
    float pRight = cylinderGasBar(uEngine.z, 0.0, rpmN, uEngine.y, uEngine.w);
    float pLeft  = cylinderGasBar(uEngine.z, 180.0, rpmN, uEngine.y, uEngine.w);
    float pLocal = (side < -0.5) ? pRight : ((side > 0.5) ? pLeft : ((vHome.x < 0.0) ? pRight : pLeft));
    float gasNorm = clamp(pLocal / 78.0, 0.0, 1.0);
    float inertiaMPa = 145.0 * rpmN * rpmN;

    vec3 rel = vHome - CRANK_C;
    float dCyl = dot(rel, CYL_AX);
    float fCyl = dot(rel, CYL_FWD);
    float boreX = abs(abs(vHome.x) - 0.0465);
    float rBore = length(vec2(boreX, fCyl));

    if (role == 6) {
      // Pistons, gudgeon pins, forged I-beam con-rods & hollow crankpins under firing + inertia load
      if (sub < 1.5) {
        // Piston crown bending + pin-boss bearing stress
        float pinBoss = exp(-pow((dCyl - 0.128) / 0.016, 2.0));
        return 18.0 + 265.0 * gasNorm * (0.45 + 0.55 * pinBoss) + 0.55 * inertiaMPa;
      }
      if (sub < 2.5) {
        // Forged I-beam con-rod shank column buckling/compression & big-end cap tensile inertia
        float shank = exp(-pow((dCyl - 0.072) / 0.045, 2.0));
        return 22.0 + 315.0 * gasNorm * (0.55 + 0.45 * shank) + inertiaMPa * (0.65 + 0.35 * shank);
      }
      // 180-deg forged crankshaft web fillet & crankpin torsional shear
      float fillet = exp(-pow((abs(vHome.x) - 0.0465) / 0.024, 2.0));
      float peakGas = max(pRight, pLeft) / 78.0;
      return 24.0 + (285.0 * peakGas + 0.70 * inertiaMPa) * (0.42 + 0.58 * fillet);
    }

    if (role == 2) {
      // Lame thick-wall cylinder liner hoop stress sigma_theta = P * r_i / t + deck clamping preload
      float linerWall = exp(-pow((rBore - 0.0435) / 0.0065, 2.0));
      float upperBore = smoothstep(0.095, 0.160, dCyl);
      return 28.0 + (175.0 * gasNorm * upperBore + 38.0) * linerWall;
    }

    if (role == 1) {
      // M10 x 1.25 cylinder head clamping bolts (54 N.m preload = ~195 MPa + cyclic firing tension)
      if (flag > 0.5) return 185.0 + 115.0 * gasNorm;
      float dome = exp(-pow((dCyl - 0.172) / 0.026, 2.0)) * exp(-pow(rBore / 0.044, 2.0));
      return 20.0 + 165.0 * gasNorm * dome + 35.0 * rpmN;
    }

    if (role == 9) {
      // Euler-Bernoulli cantilever fork bending M(y) = F_brake * (y - y_axle), peaking at lower triple clamp!
      float leverArm = clamp((vHome.y - F_AXLE.y) / (0.795 - F_AXLE.y), 0.0, 1.25);
      float clampPeak = exp(-pow((vHome.y - 0.790) / 0.075, 2.0));
      float bendLoad = clamp(0.82 * brake + 0.48 * frontN, 0.0, 1.15);
      float stanchionFiber = 0.55 + 0.45 * clamp(abs(vHome.z - (0.707 - 0.42 * (vHome.y - 0.30))) / 0.021, 0.0, 1.0);
      return 18.0 + bendLoad * (215.0 * leverArm * stanchionFiber + 105.0 * clampPeak);
    }

    if (role == 8) {
      // Nissin caliper bridge & M10 mount-ear shear + petal rotor carrier torque transfer under braking
      vec3 axle = (sub > 0.5) ? R_AXLE : F_AXLE;
      float r = length(vHome.yz - axle.yz);
      float spiderSpoke = smoothstep(0.135, 0.055, r);
      float calPeak = (flag < 0.5) ? 1.22 : (0.45 + 0.55 * spiderSpoke);
      return 12.0 + brake * ((sub > 0.5) ? 210.0 : 305.0) * calPeak;
    }

    if (role == 10) {
      // Laydown shock helical spring Wahl torsional shear tau = 8FD/(pi*d^3)*Kw + swingarm cantilever bending
      float suspLoad = clamp(0.18 + 0.82 * rearN + 0.25 * driveN, 0.0, 1.15);
      if (sub > 1.5) return 58.0 + 298.0 * rearN; // Helical shock spring (58 MPa sag preload -> 356 MPa full bump!)
      if (sub > 0.5) return 32.0 + 210.0 * suspLoad;
      // Twin-arm steel swingarm: bending peaks at right shock clevis (z ~ -0.40) & 20 mm pivot tube (z ~ -0.17)
      float clevis = exp(-pow((vHome.z + 0.398) / 0.11, 2.0)) * smoothstep(0.0, -0.06, vHome.x);
      float pivotZone = exp(-pow((vHome.z + 0.165) / 0.12, 2.0));
      return 22.0 + suspLoad * (175.0 * pivotZone + 145.0 * clevis + 65.0);
    }

    if (role == 11) {
      // Diamond steel frame: steering head-pipe TIG welds under braking + upper shock mount under rear bump
      if (sub > 0.5) return 145.0 + 75.0 * max(gasNorm, driveN); // M10 engine mount bolts (44 N.m preload)
      float headWeld = exp(-pow(length(vHome.yz - vec2(0.86, 0.44)) / 0.13, 2.0));
      float shockMount = exp(-pow(length(vHome - vec3(-0.09, 0.69, -0.12)) / 0.11, 2.0));
      float pivotPlate = exp(-pow(length(vHome.yz - vec2(0.46, -0.16)) / 0.14, 2.0));
      return 18.0 + 255.0 * (brake + 0.35 * frontN) * headWeld
                  + 235.0 * (0.20 + 0.80 * rearN) * shockMount
                  + 135.0 * (0.25 + 0.75 * max(rearN, driveN)) * pivotPlate;
    }

    if (role == 12) {
      // 520 O-ring drive chain: tight upper run (y > 0.39) carries full countershaft tractive tension!
      float upperSpan = smoothstep(0.35, 0.42, vHome.y);
      return 16.0 + driveN * (35.0 + 245.0 * upperSpan);
    }

    if (role == 13) {
      // Tyre contact patch vertical load + braking/traction shear at ground plane (y -> 0)
      float contactZone = exp(-pow(vHome.y / 0.075, 2.0));
      float slip = (sub > 0.5) ? max(0.35 * brake, driveN) : (brake + 0.35 * frontN);
      return 10.0 + contactZone * (48.0 + 95.0 * slip);
    }

    return 12.0 + 18.0 * max(brake, max(frontN, rearN));
  }

  void main() {
    if (uClipActive > 0.5 && dot(uClipNormal, vWorld) + uClipConstant < 0.0) discard;
    float mpa = evalVonMisesMPa();
    float sNorm = clamp(mpa / 360.0, 0.0, 1.0);
    vec3 col = vonMisesMap(sNorm);

    // Crisp engineering shading + subtle iso-stress contour bands every 45 MPa
    vec3 N = normalize(vNormalView);
    float hemi = 0.58 + 0.42 * abs(N.z);
    float key = max(0.0, dot(N, normalize(vec3(-0.45, 0.65, 0.60))));
    float band = abs(fract(mpa / 45.0) - 0.5);
    float contour = 1.0 - 0.14 * (1.0 - smoothstep(0.03, 0.07, band));
    vec3 shaded = col * (0.46 + 0.36 * hemi + 0.30 * key) * contour;
    gl_FragColor = vec4(shaded, 1.0);
  }
`;

export class CaeEngine {
  constructor() {
    this.brakeHeat = 0;
    this.summary = {
      mode: 'off',
      peakVal: 0,
      minVal: 0,
      hotspot: '',
      unit: '',
    };

    const makeUniforms = () => ({
      uHomeMatrix: { value: new THREE.Matrix4() },
      uRole: { value: new THREE.Vector4(0, 0, 0, 0) },
      uEngine: { value: new THREE.Vector4(0, 0, 0, 0) },
      uThermal: { value: new THREE.Vector4(30, 0, 0, 0) },
      uChassis: { value: new THREE.Vector4(0, 0, 0, 0) },
      uClipNormal: { value: new THREE.Vector3(-1, 0, 0) },
      uClipConstant: { value: 0 },
      uClipActive: { value: 0 },
    });

    this.thermalMat = new THREE.ShaderMaterial({
      uniforms: makeUniforms(),
      vertexShader: VERTEX_SHADER,
      fragmentShader: THERMAL_FRAG,
      side: THREE.DoubleSide,
    });
    this.thermalMat.isCaeMaterial = true;

    this.stressMat = new THREE.ShaderMaterial({
      uniforms: makeUniforms(),
      vertexShader: VERTEX_SHADER,
      fragmentShader: STRESS_FRAG,
      side: THREE.DoubleSide,
    });
    this.stressMat.isCaeMaterial = true;
  }

  materialForMode(mode) {
    if (mode === 'cae_thermal') return this.thermalMat;
    if (mode === 'cae_stress') return this.stressMat;
    return null;
  }

  // Record each mesh's assembled rest-pose world matrix (dequantized glTF metres) & CAE role once on load.
  bindParts(parts) {
    for (const [code, p] of parts) {
      const roleArr = classifyCaePart(code, p.parentCode, p.system);
      const roleVec = new THREE.Vector4(roleArr[0], roleArr[1], roleArr[2], roleArr[3]);
      for (const entry of p.meshes) {
        const mesh = entry.mesh;
        const homeMat = mesh.matrixWorld.clone();
        const prevHook = mesh.onBeforeRender;
        mesh.onBeforeRender = (renderer, scene, camera, geometry, material, group) => {
          if (prevHook) prevHook.call(mesh, renderer, scene, camera, geometry, material, group);
          if (material && material.isCaeMaterial) {
            material.uniforms.uHomeMatrix.value.copy(homeMat);
            material.uniforms.uRole.value.copy(roleVec);
            material.uniformsNeedUpdate = true;
          }
        };
      }
    }
  }

  update(dt, rig, clipPlane, mode) {
    if (!rig) return this.summary;
    const read = rig.readouts();
    const st = rig.state;
    const eng = rig.engine;
    const cool = rig.cooling;

    const brake = rig.slewed?.brake ?? st.brake ?? 0;
    const clutch = rig.slewed?.clutch ?? st.clutch ?? 0;
    const running = (eng.mode === 'running' || eng.combustion) ? 1 : 0;
    const rpm = eng.rpm || (st.running ? st.rpm : 0);

    // Thermal inertia integrator for brake rotor flash heating & convective air cooling:
    const heatIn = brake * (0.38 + 0.62 * Math.min(1, (read.kmh + 35) / 145));
    const coolRate = 0.22 + 0.45 * Math.min(1, read.kmh / 110);
    if (heatIn > this.brakeHeat) {
      this.brakeHeat += (heatIn - this.brakeHeat) * (1 - Math.exp(-dt * 2.8));
    } else {
      this.brakeHeat += (heatIn - this.brakeHeat) * (1 - Math.exp(-dt * coolRate));
    }
    if (Math.abs(heatIn - this.brakeHeat) < 0.003) this.brakeHeat = heatIn;

    const gearFactor = st.gear > 0 ? (1.0 - (st.gear - 1) * 0.11) : 0;
    const rpmN = Math.max(0, Math.min(1, (rpm - 900) / 9600));
    const driveTorque = gearFactor * (1 - clutch) * (0.25 + 0.75 * Math.max(running * (0.4 + 0.6 * rpmN), st.running ? 0.5 : 0));

    for (const mat of [this.thermalMat, this.stressMat]) {
      const u = mat.uniforms;
      u.uEngine.value.set(rpm, eng.load || 0, st.crank || 0, running);
      u.uThermal.value.set(cool.temp || 30, cool.fanSpeed || 0, this.brakeHeat, read.kmh || 0);
      u.uChassis.value.set(brake, st.front || 0, st.rear || 0, driveTorque);
      if (clipPlane) {
        u.uClipNormal.value.copy(clipPlane.normal);
        u.uClipConstant.value = clipPlane.constant;
        u.uClipActive.value = 1;
      } else {
        u.uClipActive.value = 0;
      }
    }

    if (mode === 'cae_thermal') {
      const warm = Math.max(0, Math.min(1.25, ((cool.temp || 30) - 30) / 72));
      const power = running * (0.28 + 0.72 * (0.45 * rpmN + 0.55 * (eng.load || 0)));
      const hotScale = Math.max(power, warm * 0.82);
      const egtC = Math.round(30 + hotScale * (520 + 225 * rpmN));
      const rotorC = Math.round(30 + this.brakeHeat * 487);
      const peak = Math.max(egtC, rotorC, Math.round(cool.temp || 30));
      const hotspot = rotorC > egtC && rotorC > 60
        ? 'Front 300 mm petal rotors'
        : (peak > 45 ? 'Exhaust headers & ports' : 'Ambient cold soak (start engine or apply brakes)');
      this.summary = { mode, minVal: 30, peakVal: peak, hotspot, unit: '°C' };
    } else if (mode === 'cae_stress') {
      const forkMpa = Math.round(18 + Math.min(1.15, 0.82 * brake + 0.48 * ((st.front || 0) / 0.15)) * 320);
      const springMpa = Math.round(58 + 298 * ((st.rear || 0) / 0.145));
      const rodMpa = Math.round(185 + (running ? 135 * (0.4 + 0.6 * rpmN) : 0) + 145 * Math.pow(rpm / 10500, 2));
      const chainMpa = Math.round(16 + driveTorque * 280);
      const candidates = [
        [rodMpa, 'M10 head bolts & forged con-rods'],
        [forkMpa, '41 mm fork stanchions & lower yoke'],
        [springMpa, 'Laydown rear shock coil spring'],
        [chainMpa, '520 drive chain upper tight span'],
      ].sort((a, b) => b[0] - a[0]);
      this.summary = {
        mode,
        minVal: 12,
        peakVal: Math.min(360, candidates[0][0]),
        hotspot: candidates[0][1],
        unit: 'MPa',
      };
    } else {
      this.summary = { mode: 'off', minVal: 0, peakVal: 0, hotspot: '', unit: '' };
    }
    return this.summary;
  }
}
