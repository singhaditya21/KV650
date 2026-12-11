# KV650 Engineering Build Plan

How the **Kawasaki Versys 650 (KLE650)** 3D mechanical engineering teardown, bill-of-materials (BOM), and kinematics analyzer is built. [README.md](README.md) covers what the application does and how to run it; this document defines the engineering standard, architecture, and fiche-by-fiche roadmap.

---

## 1. Core Engineering Mandate

1. **Pure Engineering Visualizer (Not a Consumer Configurator)**
   - No paint colourway pickers, no dealership pricing, no non-OEM options, and no generic touring luggage (`SYS-G` removed).
   - 100% of triangle, texture, and UI budget goes into mechanical fidelity, exploded teardown clarity, dimensional accuracy, fastener callouts, tightening torques, and live kinematics.
2. **100× Macro Zoom & Screw-Level Explosion Standard**
   - **`1×` baseline**: Whole-motorcycle elevation (`4.80 m` camera distance, `~2,700 mm` horizontal field of view).
   - **`100×` macro inspection**: `0.048 m` (`48 mm`) camera distance (`~27 mm` horizontal field of view — a single `M6×20` flange bolt or `6004` ball bearing fills the viewport), with zoom unlocked past `200×` (`18 mm` distance), adaptive near-clip plane down to `0.5 mm`, and a live magnification (`1×`–`100×+`) + physical millimetre scale-bar HUD.
   - **16-bit local vertex quantization** (`gltf-transform --quantize-position 16`): `<1 µm` vertex precision on fasteners so `0.8–1.5 mm` thread pitches never stair-step or deform.
   - **Every fastener is a real component**: Every screw, bolt, stud, nut, washer, dowel pin, circlip, O-ring, gasket, oil seal, and bearing shown in Kawasaki's 36 official exploded parts diagrams (`3200 × 4134` fiche diagrams in `references/photos/kaw_diagram_*.gif`) is registered as its own BOM component and explodes along its true installation/thread axis.
3. **100% Scripted Blender Python (`bpy`)**
   - Every mesh, thread, casting boss, gasket contour, and bodywork shell is generated deterministically from Python scripts in `blender/scripts/`. No bought models, scans, external CAD imports, or hand-edited `.blend` files.
4. **Full Factory Motorcycle, Mechanical-First**
   - Mechanical systems (`SYS-A` through `SYS-D`, `SYS-F`) are rebuilt to fiche-level screw accuracy first.
   - Factory bodywork and lighting (`SYS-E`) stay on the bike (and can be ghosted or hidden with one click to expose the naked chassis/engine) and are rebuilt with real shell wall thickness, mounting stays, rubber well-nuts, push-rivets, and JIS shoulder screws.

---

## 2. 100× Hardware & Component Modeling Rules

At `100×` magnification (`~27 mm` viewport span), primitive cylinders and unthreaded pegs fail immediately. Every hardware builder in `blender/scripts/kv650/hardware.py` and every assembly script must obey:

| Element | 100× Geometry Requirement |
| --- | --- |
| **Metric threads (`M4`–`M20`)** | True 60° ISO helical V-thread profile at official metric pitch (`M5×0.8`, `M6×1.0`, `M8×1.25`, `M10×1.25`, `M12×1.25`, `M14×1.5`, `M16×1.5`, `M18×1.5`, `M20×1.5`), truncated crests/roots, 45° chamfered lead-in tip, and unthreaded grip shank + runout on partial-thread bolts. |
| **JIS hex & hex-flange bolts** | 6-flat prism intersected with a 30° turned top chamfer (producing the circular washer-face ring and hyperbolic flat arcs), integral tapered flange, and under-head seating face. |
| **Allen / socket-head screws** | True 6-flat recessed internal hex broaching with chamfered socket mouth and 118° conical drill bottom (cap, button-head, and countersunk variants). |
| **JIS cross-head screws** | Pan and countersunk heads with recessed 4-wing JIS B 1012 cruciform drive slots. |
| **Hex, flange & lock nuts** | Dual-sided (or flange + top) 30° chamfered hex flats and internal helical/annular metric thread ridges. |
| **Fluid & brake hardware** | Hollow cross-drilled banjo bolts (radial fluid ports + axial bore), stepped wrench-hex bleed nipples with tapered seat and central bleed drilling, copper crush washers. |
| **Retaining hardware** | Circlips with tapered crescent section, lug ears, and pliers pinholes; split cotter pins; dowel pins with chamfered ends; radial-lip oil seals; O-rings. |
| **Rolling-element bearings** | Separate inner race, outer race, deep raceway chamfers, and visible steel balls/rollers or recessed seal shields (`6004`, `6204`, `6205`, needle bearings, steering tapered rollers). |
| **Castings & mating faces** | Counterbored/spotfaced bolt bosses around every fastener hole, machined gasket sealing lands, alignment dowel bosses, and matched perimeter gaskets. |

---

## 3. Coordinate, BOM & Hierarchy Conventions

- **Units & Axes**: Metres (`1:1` scale). Blender space: nose `-Y`, rider's left `+X`, up `+Z`, ground `Z = 0`, centreline `X = 0`, wheelbase midpoint `Y = 0`. Exported to glTF Y-up space (nose `+Z`, left `+X`, up `+Y`).
- **Systems (`SYS-A` to `SYS-F`)**:
  - `SYS-A`: Frame, swingarm, engine mounts, and footrest brackets
  - `SYS-B`: Front and rear suspension, yokes, and steering stem
  - `SYS-C`: Wheels, tyres, discs, calipers, axles, and ABS wheel hardware
  - `SYS-D`: Engine castings, internals, valvetrain, cooling, intake, exhaust, and final drive
  - `SYS-E`: Factory bodywork, tank, seat, fenders, windscreen mechanism, and lighting (hidable/ghostable)
  - `SYS-F`: Controls, handlebars, levers, hydraulics, TFT cluster, pedals, side stand, and sensors
- **Assembly & Component Codes**:
  - Assembly empty: `SYS-X_NN_slug` (e.g. `SYS-D_05_clutch_cover`) at its true kinematic pivot.
  - Component mesh: `SYS-X_NN-MM_slug` (e.g. `SYS-D_05-08_bolt_m6x25_01`), parented to its assembly empty with `explode_dir` along its installation/thread axis and staged `explode_dist` (fasteners pull clear of bosses before covers/housings lift off gaskets and dowels).

---

## 4. Phased Engineering Roadmap (36 Kawasaki Fiche Diagrams)

### Phase 1 — Engineering Viewer, 100× Optical Zoom, Threaded ISO/JIS Hardware & Flagship Assemblies *(Complete)*
- [x] Consolidate sourced multi-market KLE650 specifications (`references/SPECS.md`, `references/dimensions.json`) and owner's-manual torques (`web/src/data/service.json`).
- [x] Strip consumer configurator (`configurator.js`, `configurator.json`, colourways, INR pricing) and generic `SYS-G` touring luggage (`accessories.py`).
- [x] Unlock `100×+` macro zoom (`minDistance = 0.015 m`, dynamic `camera.near` down to `0.4 mm`, macro `frame()`, adaptive leader-line dashes, tamed bloom, live magnification readout `1×`–`320×`, `1× / 10× / 50× / 100×` quick-zoom presets, physical `mm` scale bar, bodywork hide/ghost toggle, fastener highlight/filter, collapsible dyno telemetry).
- [x] Switch `gltf-transform` mesh quantization to 16-bit (`--quantize-position 16`) and update `tools/validate-glb.mjs`.
- [x] Build 100×-grade `kv650/hardware.py` (helical ISO metric threads, 30°-chamfered JIS hex/flange bolts & nuts, 6-flat Allen sockets, JIS cross screws, cross-drilled banjo bolts, hollow bleed nipples, lugged circlips, dowel pins, multi-race ball & needle bearings).
- [x] Upgrade all 11 front-end assemblies (`SYS-B` Showa SFF forks & yokes; `SYS-C` front wheel, 300 mm floating petal discs, Nissin 2-piston calipers) with 100× threaded fasteners, hollow bleed/banjo hardware, and multi-race `6004` bearings.
- [x] Rebuild **Engine Covers (`E1431`)** — `SYS-D_05` Clutch Cover Assembly, `SYS-D_06` Generator Cover Assembly, and `SYS-D_07` Front Sprocket & Shift Cover Assembly — complete with machined bolt bosses, perimeter gaskets (`11061`, `11061A`, `11061B`), alignment dowel pins (`92043`, `610`), needle bearings (`92046`), oil seals (`92049`), sight glass (`52005`), threaded oil filler & timing plugs with O-rings, gear sensor, brackets, and every `M6` JIS flange bolt exploding along its thread axis.

### Phase 2 — Multi-View Reference Calibration (`references/views.json`) *(Complete)*
- Calibrate orthographic/perspective camera matches for the 2026/2027 left-side, right-side, front, rear, and 3/4 studio photos in `references/photos/` so every part is verified simultaneously across elevation, plan, and width.

### Phase 3 — Rolling Chassis Completion (`SYS-C` Rear, `SYS-B` Rear Shock, `SYS-A` Frame & Footrests) *(Complete)*
- **Wheels, Rear Brake & Axles** (`fiche 312014, 312015, 312018, 312019`): Front axle + axle bolt; rear cast 6-spoke wheel, `6204` + `6205` bearings, spacer collar, rubber cush-drive dampers, sprocket coupling + `6205` bearing + grease seal + 5 studs & locknuts, 250 mm petal disc + 5 socket bolts, Bosch ABS tone rings (front & rear) + wheel-speed sensors & M6 bolts, Nissin single-piston rear caliper assembly on sliding pin bracket, rear axle + washer + castle nut + cotter pin.
- **Rear Shock (`F2151`, `kaw_diagram_rear_shock.gif`)**: Direct-mount offset laydown damper body, chromed rod, bump stop, coil spring, spring seats, stepped/threaded preload collar, hydraulic remote preload cylinder + bracket + hose + banjo fittings + upper/lower M10 mounting bolts & nuts.
- **Frame, Swingarm & Footrests (`F2120, F2141, F2160`)**: Double-pipe diamond steel frame with welded gussets and threaded bosses, rubber engine-mount dampers + collars + M10 through-bolts/nuts (`frame_fittings.gif`), asymmetric twin-tube swingarm + `20 × 300 mm` pivot shaft + needle & ball bearings + sleeves + chain slider screws + chain adjuster blocks/bolts/locknuts, cast aluminium rider/pillion footrest & heel-guard plates (`footrests.gif`) with folding pegs, bank angle sensors, pins, torsion springs, and circlips.

### Phase 4 — Engine Castings, Internals, Cooling, Intake & Exhaust (`SYS-D`) *(Complete)*
- **Crankcase, Oil Pan, Cylinder & Head (`E1411, E1434, E1120, E1111, E1112`)**: Upper/lower crankcase halves with perimeter M6/M8 bolts, oil pan + 12 M6 flange bolts + `M12` drain plug & crush washer + spin-on oil filter + relief valve, twin-bore cylinder block + dowels + base gasket, DOHC 8-valve head + head gasket + exhaust studs + spark plugs (`NGK CR9EIA-9`) + thermostat housing, magnesium/aluminium head cover + rubber gasket + 6 shouldered cover bolts & seal washers + reed-valve suction covers & screws.
- **Rotating & Reciprocating Internals (`E1321, E1230, E1210, E1350, E1361, E1323`)**: 180° crankshaft with split con-rod big-end caps & bolts + plain bearing shells, pistons + rings + gudgeon pins + wire circlips, gear-driven balancer shaft, `34T` intake/exhaust cam sprockets (bolted to cams) + silent cam chain + hydraulic tensioner + 3 chain guides & pivot bolts, 8 valves + dual/single springs + retainers + split collets + shims + bucket tappets, wet clutch (outer housing + 88T primary gear, inner hub, 7 friction + 6 steel plates, pressure plate, 5 coil springs + 5 M6 bolts + release bearing), 6-speed mainshaft & countershaft gears + circlips + thrust washers + shift drum + shift forks & rods, 15T front sprocket (splined washer + locknut) & 46T rear sprocket + 114-link DID 520VM4 chain (pins, rollers, bushes, inner/outer plates).
- **Cooling, Intake & Exhaust (`312002, air_cleaner, fuel_injection, E1140`)**: Finned aluminium radiator + rubber grommets/collars/bolts + pressure cap, electric fan shroud + motor + 4-blade rotor + M6 bolts, water pump housing/impeller/cover/bolts, moulded hoses + spring/worm clamps, multi-piece airbox + filter element + intake ducts + tapping screws, dual 38 mm Keihin throttle bodies (main & sub-throttle shafts/butterflies/screws, TPS, fuel rail, 2 injectors, insulator clamps), one-piece 2-into-1 stainless headers + port flanges + 4 M8 flange nuts + collector pre-chamber + O2 sensor + brushed muffler heat-shield & M6 button-head screws.

### Phase 5 — Controls, Cockpit & Electrics (`SYS-F`) *(Complete)*
- **Handlebar & Hand Controls (`F2310`, `kaw_diagram_handlebar.gif`)**: Corrected handlebar width & bend, 2-piece riser clamps + 4 M8 socket bolts & caps, bar-end weights + M8 countersunk bolts, front brake master cylinder + reservoir cap screws + clamp bolts + pivot bolt/locknut + brake light switch, cable clutch perch + adjuster + pivot bolt, left/right switchgear clamshells + clamping screws, corrected lower mirrors + adapter bolts/locknuts, throttle grip sleeve & cable housing.
- **Foot Controls, TFT, ABS & Side Stand**: 4.3-inch TFT instrument housing + rear screws + rubber mounts + sub-stay, Bosch 9.1MB ABS hydraulic modulator + bracket + steel/rubber brake lines, gear-shift pedal + tie-rod + LH/RH M6 heim/jam nuts + pinch bolt, rear brake pedal + return spring + rear master cylinder + clevis pin + reservoir & hose, forged side stand + pivot bolt/locknut + dual concentric return springs + rotary safety switch & M6 bolt.

### Phase 6 — Factory Bodywork, Stays & Fasteners (`SYS-E`, Ghostable / Hidable) *(Complete)*
- **Front End (`cowling_upper, headlight, windscreen, front_fender`)**: Multi-view calibrated Spark Black upper nose cowl + chin beak (`2.5 mm` wall thickness, inner mounting tabs), twin-chamber recessed LED reflector headlight unit + clear polycarbonate lens + aiming screw + mounting screws, 4-position (`80 mm` range) windscreen (with drilled M5 mounting holes & live 4-position height control) + sliding rail carrier + release button mechanism + 4 M5 well-nut screws, 2-piece front fender + fork bracket screws + brake-hose guide.
- **Tank, Shrouds, Seat & Tail (`fuel_tank, cowling_center, cowling_lowers, side_covers, seat, tail, taillight, rear_fender, turn_signals`)**: Sculpted 21 L steel fuel tank (two-tone geometry/material split, front/rear rubber damper mounts, M6 rear mounting bolts, 7-bolt counterbored aircraft-style fuel cap ring, underside fuel pump flange bolts), radiator side shrouds & inner ducts + rubber grommets + push-rivets + M5 JIS shoulder screws, multi-vented 2-piece lower engine belly cowl + chin cross-bridge + tapped steel brackets, stepped seat + latch striker & base dampers, rear grab-rail/tail cowls, LED taillight, rear fender/licence stay + 4 LED turn signals & internal nuts.

### Phase 7 — Complete Fluid/Electrical Subsystems, Female Bores, CAD Workstation Metrology & Shared Mesh Deduplication *(Complete)*
- [x] **Fluid, Shift, Lubrication & Electrical Subsystems (`SYS-C_13..15`, `SYS-D_36..38`, `SYS-F_16..19`)**: Bosch 9.1MB 2-channel ABS modulator + 4×M10×1.0 flare nuts, front & rear braided hydraulic brake lines + crimped stainless M10 banjo eyes + live-flexing hose/cable deformation (`web/src/cables.js`), 3-track 6-speed shift cam drum + 7-point detent star + 3 sliding selector forks & chrome guide rods (driven live by gear buttons `N, 1..6`), trochoid oil pump + `39T` driven gear + 520 kPa relief valve, Denso `21171` pencil stick coils, 18-pole copper-wound 3-phase generator stator + crank pickup sensor + 12V starter motor, YTX12-BS AGM battery, Denso 32-bit ECU, finned MOSFET regulator/rectifier, left-frame disc horn, and PTFE-lined clutch + dual pull/return throttle Bowden cables.
- [x] **100× Female Mating Bores & Exterior Form Refinements**: Drilled/tapped female fastener bores and 25 mm spark-plug wells in cylinder block, head, cam caps, valve cover, fuel-cap ring, polycarbonate windscreen, lower cowl & stays, and handlebar risers; ribbed I-beam hollow-section cast wheel spokes; 3D sculpted staggered sport-touring chevron tyre tread grooves; compound-curved 3D stamped stainless muffler heat-shield; and seamless nose-to-shroud cheek continuity.
- [x] **WebGL CAD Workstation Tools (`web/src/cad.js`, `web/src/viewer.js`)**: Draggable `X / Y / Z` 3D Cross-Section Clipping Plane Slicer with double-sided interior walls & section-aware raycasting; `Persp` / `Ortho` true-scale blueprint camera projection; 3D Point-to-Point Vernier Caliper (`0.01 mm` resolution); sequenced 3-stage counter-clockwise helical-unscrewing teardown (`▶ Teardown`); 3D floating `#MM · spec · N·m` fiche callout badges; live 4-position (`0..80 mm`) windscreen & deployable side-stand controls; and expanded KLE650 tightening torques (`web/src/data/service.json`).
- [x] **Rigid-Transform Shared Fastener Mesh Deduplication (`tools/dedup-meshes.mjs`)**: Reuses canonical glTF meshes across rigidly-transformed hardware nodes, delivering **`1,239` BOM items (`94` assemblies, `1,138` sub-components)** in **`1,536,428` stored triangles** and **`12.93 MB`** (`0 errors, 0 warnings`).

### Phase 8 — 2027 Enclosed Tail/Cat-Eye Sculpting, Internal Tapped V-Threads & Water Jackets, Stencil-Hatched CAD Caps, Guided Workshop Procedures & Blueprint Export *(Complete)*
- [x] **2027 Form & Casting Realism**: Enclosed under-seat & lower-tail bodywork (`SYS-E_09..12`), sculpted trussed rear fender blades & inner wheel-arch shield, slanted cat-eye LED headlight bezels & central V-brow, fork-leg amber reflectors, two-tone rear petal rotor, unified satin-black crankcase with forged clutch release arm, hydroformed exhaust pre-chamber, two-tone muffler, and bloom-tamed chrome stanchions.
- [x] **100× Female Tapped V-Threads & Internal Engine Passages**: `hardware.tapped_bore_cutter()` cutting 45° countersinks, 60° internal ISO V-threads, and 118° drill-point bottoms into key bores; open-deck siamesed cylinder coolant water jackets; pent-roof combustion chamber domes; and hollow-drilled crankpins.
- [x] **Stencil-Hatched Cross-Sections, Snap Metrology, Guided Procedures, Blueprint Export & Idle-0% GPU**: WebGL2 `SectionStencilPass` with anti-aliased ISO 128 45° metallic cross-hatching; axis/bore-snapping Vernier caliper (`⌀` diameter, `2-Pt` span, `3-Pt ∠` angle protractor, persistent `Pin` dimensions); 4 dependency-ordered workshop procedures (`web/src/procedures.js`); sliding dog-clutch gear engagement & live clutch/brake actuation; `2200×1480` ISO Blueprint PNG & `.csv` BOM exporters (`web/src/export.js`); and demand-driven idle-0% GPU rendering.

---

## 5. Budgets & Quality Gates

- **Validation (`npm run model:validate`)**: Zero Khronos glTF Validator errors or warnings; every node carries valid `SYS-[A-F]_NN(-MM)_slug` BOM metadata, explicit `pivot_gltf`, and normalized `explode_dir`.
- **Precision**: 16-bit Meshopt position quantization (`--quantize-position 16`) so `100×` zoom reveals clean metric threads and socket flats.
- **Performance**: Target `< 1.8 M` stored triangles across the full screw-complete motorcycle (`1.49 M` achieved), `< 20 MB` compressed `.glb` (`12.6 MB` achieved), and 60 fps on desktop WebGL with half-resolution GTAO.
