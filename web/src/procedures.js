// Guided Kawasaki KLE650 Service Manual Workshop Procedures.
// Executes dependency-ordered step-by-step mechanical teardowns (unscrewing only prerequisite
// assemblies/fasteners up to the current step, flying the camera to the active assembly,
// highlighting active fasteners, and surfacing tool sizes, tightening torques & service tolerances).

export const PROCEDURES = {
  valve_check: {
    title: '24,000 km Valve Clearance Inspection',
    interval: 'Every 24,000 km (15,000 mi) · Cold engine (< 35 °C)',
    steps: [
      {
        title: 'Unlatch & lift stepped saddle',
        detail: 'Unlock rear key latch and lift the dual-density stepped saddle assembly off its front tank hook and 4 rubber frame dampers.',
        tool: 'Ignition key',
        focus: 'SYS-E_08_seat',
        remove: ['SYS-E_08_seat'],
        zoom: 2.2,
      },
      {
        title: 'Unbolt & remove 21 L fuel tank',
        detail: 'Unscrew the 2×M6×28 rear hold-down bracket bolts, disconnect quick-release fuel & breather couplings, and lift the 21 L fuel tank clear of the upper frame.',
        tool: '10 mm socket · 10 N·m',
        focus: 'SYS-E_01_fuel_tank',
        explodeAsm: ['SYS-E_01_fuel_tank'],
        remove: ['SYS-E_08_seat'],
        zoom: 3.4,
      },
      {
        title: 'Extract Denso direct stick-coils',
        detail: 'Disconnect primary 2-pin sub-harness connectors and pull both Denso 21171 pencil stick-coils & silicone water-seal boots straight up out of the 25 mm valve-cover plug wells.',
        tool: 'By hand (twist & pull axially)',
        focus: 'SYS-F_16_ignition_coils',
        explodeAsm: ['SYS-F_16_ignition_coils'],
        remove: ['SYS-E_08_seat', 'SYS-E_01_fuel_tank', 'SYS-E_02_side_panel_right', 'SYS-E_03_side_panel_left', 'SYS-D_16_airbox'],
        zoom: 7.5,
      },
      {
        title: 'Unscrew 4×M6 shouldered head-cover bolts & KCA cap',
        detail: 'Unscrew the 4×M6×1.0 shouldered valve-cover bolts (92153) with bonded rubber-steel seal washers and 2×M6 KCA reed-valve cap bolts in criss-cross pattern.',
        tool: '10 mm & 8 mm sockets · 10 N·m',
        focus: 'SYS-D_04-07_cover_bolt_1',
        selectAsm: 'SYS-D_04_head_cover',
        explodeAsm: ['SYS-D_04_head_cover'],
        stageT: 0.42,
        remove: ['SYS-E_08_seat', 'SYS-E_01_fuel_tank', 'SYS-E_02_side_panel_right', 'SYS-E_03_side_panel_left', 'SYS-D_16_airbox', 'SYS-F_16_ignition_coils'],
        zoom: 9.0,
      },
      {
        title: 'Lift die-cast valve cover & perimeter elastomer gasket',
        detail: 'Separate cylinder head cover (14091), moulded perimeter gasket (11061A), and twin spark-plug tube guide sleeves to expose the dual hollow camshafts and 34T cam sprockets.',
        tool: 'Inspect rubber gasket for nicks; apply silicone sealant at half-moons on reassembly',
        focus: 'SYS-D_04_head_cover',
        explodeAsm: ['SYS-D_04_head_cover'],
        stageT: 0.95,
        remove: ['SYS-E_08_seat', 'SYS-E_01_fuel_tank', 'SYS-E_02_side_panel_right', 'SYS-E_03_side_panel_left', 'SYS-D_16_airbox', 'SYS-F_16_ignition_coils'],
        zoom: 6.5,
      },
      {
        title: 'Measure cold DOHC 8-valve bucket-tappet clearances',
        detail: 'Turn crankshaft to #1 TDC compression and slip angled feeler blades between each cam base-circle and bucket tappet. Adjust via under-bucket shims if out of tolerance.',
        tool: 'Feeler gauge · IN: 0.15–0.21 mm · EX: 0.22–0.31 mm (Cam cap bolts: 12 N·m)',
        focus: 'SYS-D_26_valves_intake_right',
        remove: ['SYS-E_08_seat', 'SYS-E_01_fuel_tank', 'SYS-E_02_side_panel_right', 'SYS-E_03_side_panel_left', 'SYS-D_16_airbox', 'SYS-F_16_ignition_coils', 'SYS-D_04_head_cover', 'SYS-D_03_cylinder_head'],
        zoom: 16.0,
      },
    ],
  },

  clutch_pack: {
    title: 'Wet Multi-Plate Clutch Pack Overhaul',
    interval: 'Inspect friction plates (std 2.92–3.08 mm, service limit 2.80 mm) & free play (2–3 mm)',
    steps: [
      {
        title: 'Remove lower belly pan & drain SAE 10W-40 oil',
        detail: 'Unscrew 4×M6 button-Allen belly-pan shoulder bolts (8 N·m) and remove the left M12×1.5 magnetic sump drain plug & copper crush washer (1.8 L capacity with filter).',
        tool: '5 mm Allen & 17 mm socket · Drain bolt: 30 N·m',
        focus: 'SYS-D_01_crankcase',
        remove: ['SYS-E_13_lower_cowl'],
        view: 'Right side',
        zoom: 3.5,
      },
      {
        title: 'Unscrew 12×M6×28 clutch cover perimeter bolts',
        detail: 'Slack the lower clutch Bowden cable M8 jam nuts, unhook the cable from the release arm (13102), and unscrew all 12×M6×28 JIS 8 mm-head flange bolts around the starburst cover.',
        tool: '8 mm socket & 12 mm spanners · 10 N·m',
        focus: 'SYS-D_05_clutch_cover',
        explodeAsm: ['SYS-D_05_clutch_cover'],
        stageT: 0.44,
        remove: ['SYS-E_13_lower_cowl'],
        view: 'Right side',
        zoom: 7.5,
      },
      {
        title: 'Lift starburst clutch cover off 8×14 mm dowels',
        detail: 'Pull die-cast clutch cover (14032) and composite gasket (11061) off the two tubular alignment dowels (92043), keeping the mushroom pull-rod engaged cleanly.',
        tool: 'Replace 11061 perimeter gasket on reassembly',
        focus: 'SYS-D_05_clutch_cover',
        explodeAsm: ['SYS-D_05_clutch_cover'],
        stageT: 0.95,
        remove: ['SYS-E_13_lower_cowl'],
        zoom: 6.2,
      },
      {
        title: 'Unscrew 5×M6×25 clutch spring bolts & coil springs',
        detail: 'Progressively back out the 5×M6×25 flange bolts (92154) in a star sequence to unload the 5 clutch coil springs (free length limit 38.4 mm) evenly without warping the pressure plate.',
        tool: '10 mm socket · 10 N·m',
        focus: 'SYS-D_31_clutch',
        explodeAsm: ['SYS-D_31_clutch'],
        stageT: 0.45,
        remove: ['SYS-E_13_lower_cowl', 'SYS-D_05_clutch_cover'],
        zoom: 9.5,
      },
      {
        title: 'Separate pressure plate, 7 friction + 6 steel plates & M20 hub nut',
        detail: 'Withdraw pressure plate (13187) with 6902 release ball bearing & pull-rod, fan out the 13-plate wet stack, and inspect the M20×1.5 central hub locknut & 88T primary basket tangs.',
        tool: 'Clutch holder + 27 mm socket · Hub nut: 135 N·m',
        focus: 'SYS-D_31_clutch',
        explodeAsm: ['SYS-D_31_clutch'],
        stageT: 1.0,
        remove: ['SYS-E_13_lower_cowl', 'SYS-D_05_clutch_cover'],
        zoom: 8.5,
      },
    ],
  },

  front_brake: {
    title: 'Front Nissin Dual-Piston Caliper & 300 mm Rotor Service',
    interval: 'Replace pads < 1.0 mm lining · Flush DOT 4 fluid every 2 years / 24,000 km',
    steps: [
      {
        title: 'Unscrew M10×1.25 cross-drilled hydraulic banjo bolt',
        detail: 'Crack the M10×1.25 hollow banjo bolt securing the crimped stainless ABS brake-hose eye and discard both 10×15.5 mm copper crush washers (always install new copper washers).',
        tool: '14 mm socket · 25 N·m',
        focus: 'SYS-C_05_front_caliper_right',
        explodeAsm: ['SYS-C_05_front_caliper_right'],
        stageT: 0.38,
        view: 'Right side',
        zoom: 12.0,
      },
      {
        title: 'Unbolt caliper carrier & withdraw sintered brake pads',
        detail: 'Remove the 2×M10×1.25 fork-leg mounting bolts (34 N·m), pull the pad hanger pin & R-clip, and extract both sintered-metal friction pads and anti-rattle stainless spring.',
        tool: '14 mm socket & 5 mm Allen · Mount bolts: 34 N·m · Pad pin: 7.8 N·m',
        focus: 'SYS-C_05_front_caliper_right',
        explodeAsm: ['SYS-C_05_front_caliper_right'],
        stageT: 0.72,
        zoom: 10.0,
      },
      {
        title: 'Extract dual 27 mm pistons, fluid & dust seals (`100×` ready)',
        detail: 'Extract both hollow ground-steel caliper pistons, EPDM square-cut pressure seals, wiper dust seals, and hollow M7×1.0 bleed nipple + rubber cap.',
        tool: 'Bleed valve: 8 mm spanner · 7.8 N·m',
        focus: 'SYS-C_05_front_caliper_right',
        explodeAsm: ['SYS-C_05_front_caliper_right'],
        stageT: 1.0,
        zoom: 11.0,
      },
      {
        title: 'Inspect 300 mm petal rotor, 10 floating bobbins & Bosch ABS ring',
        detail: 'Unscrew the 5×M8×22 Allen rotor bolts (apply medium threadlocker) and 3×M5 button-Allen screws holding the 48-slot Bosch 9.1MB ABS encoder ring (runout limit ≤ 0.30 mm, min thickness 4.5 mm).',
        tool: '6 mm & 3 mm Allen · Rotor bolts: 27 N·m · ABS ring screws: 4.5 N·m',
        focus: 'SYS-C_03_front_disc_right',
        explodeAsm: ['SYS-C_03_front_disc_right'],
        stageT: 0.92,
        zoom: 7.5,
      },
    ],
  },

  gearbox_shift: {
    title: '6-Speed Dog-Engagement Gearbox & Shift Drum Kinematics',
    interval: 'Constant-mesh 6-speed · Primary 88/42 (2.095) · Final 46/15 (3.067)',
    steps: [
      {
        title: 'Strip outer covers to expose 6-speed constant-mesh cassette',
        detail: 'Hide outer crankcases and bodywork to expose mainshaft (13127), countershaft (13128), grooved 3-track shift cam drum (13141), and 3 selector forks on ground chrome guide shafts.',
        tool: 'Cutaway inspection mode · Neutral (0° drum index)',
        focus: 'SYS-D_36_shift_drum',
        cutaway: true,
        gear: 0,
        zoom: 7.5,
      },
      {
        title: 'Shift to 1st Gear (36° cam drum · +5.5 mm counter fork)',
        detail: 'Shift drum indexes 36° into the 1st-gear star detent valley, sliding countershaft fork 13140A +5.5 mm right-to-left so 5th/1st dog teeth lock 1st driven gear (39/14 = 2.786) to the output shaft.',
        tool: '1st gear ratio: 2.786 (39/14)',
        focus: 'SYS-D_37_shift_forks',
        cutaway: true,
        gear: 1,
        zoom: 9.5,
      },
      {
        title: 'Shift to 3rd & 4th Gear (144° / 198° drum · mainshaft dog fork)',
        detail: 'Drum cam track translates mainshaft center selector fork (13140) axially along the upper hard-chrome shaft to lock the 4-dog sliding drive gear into 3rd (32/19 = 1.684) or 4th (30/21 = 1.429).',
        tool: '3rd gear: 1.684 · 4th gear: 1.429',
        focus: 'SYS-D_32_mainshaft',
        cutaway: true,
        gear: 4,
        zoom: 9.5,
      },
      {
        title: 'Shift to 6th Overdrive (306° drum) & explode dog-clutch stack',
        detail: 'Drum reaches 306° 6th-gear detent (26/24 = 1.083 overdrive). Fan out mainshaft & countershaft gears, splined thrust washers, 23/25 mm external circlips, and 6205 bearings for 100× tooth inspection.',
        tool: '6th gear: 1.083 (26/24) · Shift star Allen bolt: 12 N·m',
        focus: 'SYS-D_33_countershaft',
        cutaway: true,
        gear: 6,
        explodeAsm: ['SYS-D_32_mainshaft', 'SYS-D_33_countershaft', 'SYS-D_36_shift_drum'],
        stageT: 0.85,
        zoom: 6.8,
      },
    ],
  },
};

export class ProcedureRunner {
  constructor(viewer) {
    this.viewer = viewer;
    this.activeId = null;
    this.stepIndex = 0;
    this.onChange = null;
  }

  start(id) {
    if (!PROCEDURES[id]) {
      this.stop();
      return;
    }
    this.activeId = id;
    this.stepIndex = 0;
    this._applyStep();
  }

  next() {
    const proc = PROCEDURES[this.activeId];
    if (!proc) return;
    if (this.stepIndex < proc.steps.length - 1) {
      this.stepIndex++;
      this._applyStep();
    }
  }

  prev() {
    if (!this.activeId) return;
    if (this.stepIndex > 0) {
      this.stepIndex--;
      this._applyStep();
    }
  }

  stop() {
    this.activeId = null;
    this.stepIndex = 0;
    this.viewer.setProcedureOverrides(null);
    this.onChange?.(null);
  }

  _applyStep() {
    const proc = PROCEDURES[this.activeId];
    if (!proc) return;
    const step = proc.steps[this.stepIndex];
    const v = this.viewer;
    v.teardownPlaying = false;

    if (step.view) v.view(step.view);
    if (typeof step.cutaway === 'boolean') v.setCutaway(step.cutaway);
    else v.setCutaway(false);

    if (typeof step.gear === 'number' && v.rig) {
      v.rig.state.gear = step.gear;
    }

    v.setProcedureOverrides({
      hiddenTop: new Set(step.remove || []),
      explodeAssemblies: new Set(step.explodeAsm || []),
      stageT: step.stageT ?? (step.explodeAsm?.length ? 0.88 : 0),
    });

    const targetCode = step.focus;
    if (targetCode && v.parts.has(targetCode)) {
      v.select(targetCode, { frame: false });
      setTimeout(() => {
        if (step.zoom) v.zoomTo(step.zoom);
        else v.frame(v.parts.get(targetCode).object);
      }, step.view ? 320 : 20);
    }

    this.onChange?.({
      id: this.activeId,
      proc,
      step,
      stepIndex: this.stepIndex,
      totalSteps: proc.steps.length,
    });
  }
}
