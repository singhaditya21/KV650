# KV650 — Kawasaki Versys 650 3D Engineering CAD & Teardown Visualizer

An interactive 3D mechanical CAD workstation, `100×` screw-level teardown, hierarchical bill-of-materials (BOM), and real-time kinematics analyzer for the **Kawasaki Versys 650 (KLE650)**, modelled 100% procedurally in Blender Python (`bpy`) and rendered in the browser with Three.js / WebGL.

**Live app: https://singhaditya21.github.io/KV650/**

> **Disclaimer:** This is an unofficial personal engineering project. It is not affiliated with, endorsed by, or sponsored by Kawasaki Heavy Industries or India Kawasaki Motors. Specifications, fastener sizes, and tightening torques are reference values compiled from published sources and should always be verified against an official Kawasaki service manual.

## Engineering Scope (`1,242` BOM Items · `94` Assemblies)

This is a **mechanical engineering CAD & CAE inspection tool**, not a consumer showroom configurator:

- **100× Macro Zoom, Embossed Die-Cast Markings, TIG Welds, Orthographic Blueprints & Export**:
  - Continuous optical/orbit zoom from `1×` whole-bike elevation (`~2.7 m` span) past `100×` macro magnification (`~27 mm` span — inspecting individual `M6` helical male threads, **internal 60° tapped female V-threads with 45° countersinks and 118° drill-point bottoms**, **3D embossed die-cast markings (`649CM³`, `1.9L`, `USE ONLY DOT 4`)**, **stacked-dime TIG frame weld fillets**, **toroidal vulcanized `120/70ZR17` & `160/60ZR17` tyre sidewall spec bands**, broached Allen sockets, cross-drilled hydraulic banjo ports, circlip lugs, and ball-bearing races) with an adaptive `0.4 mm` near plane, quick-zoom presets (`1×`, `10×`, `50×`, `100×`), and a live millimetre scale bar.
  - One-click **Perspective (`Persp`) / Orthographic (`Ortho`)** blueprint projection (`O` key), **1-click `Share` deep-links** (preserving part, camera, zoom, section, CAE mode, explosion & workshop step), **`2200×1480` ISO Technical Blueprint Sheet (`.png`)**, and **complete `1,242`-item BOM & Torque Schedule (`.csv`)** exports.
- **Real-Time Interactive WebGL CAE Physics (`CAE Thermal °C` & `CAE Stress MPa`)**:
  - **`CAE Thermal (°C)` (`30 → 780 °C`, Ironbow colormap)**: Coupled live to engine RPM, load, coolant warm-up, `95 °C` radiator fan activation, and braking kinetic dissipation — visualizing combustion dome & exhaust port heat, 1D radial Fourier conduction across the `4.7 mm` cylinder liners into the open-deck water jackets, cross-flow radiator cooling, air-gapped muffler shield insulation, and `300 mm / 250 mm` petal rotor swept-annulus flash heating.
  - **`CAE Stress (MPa)` (`0 → 360 MPa`, ISO von Mises colormap)**: Coupled live to crank-angle-resolved `180°`-twin Wiebe cylinder firing pressure $P(\theta)$ + $\omega^2 R$ reciprocating inertia across pistons, forged I-beam con-rods, hollow crankpins & `M10` head bolts, Euler–Bernoulli fork & steering-head bending under braking, laydown shock spring Wahl torsional shear under `145 mm` rear travel, and `520` chain upper-span tractive tension. Both CAE modes slice cleanly with `Section: X / Y / Z`.
- **WebGL2 Stencil-Hatched 3D Cross-Sections & Feature-Snapping Vernier Metrology**:
  - Live **`X / Y / Z` 3D Cross-Section Plane Slicer** (`Flip` + `1 mm` precision offset readout) with **WebGL2 stencil-buffer solid section caps & anti-aliased ISO 128 45° metallic cross-hatching**, slicing straight through the `83.0 mm` cylinder liners, **open-deck figure-8 coolant water jackets**, **pent-roof combustion chamber domes**, hollow-drilled crankpins, Showa SFF fork cartridges, Bosch ABS block, and wheel hubs with section-aware raycast picking.
  - **Feature-Snapping 3D Vernier Caliper & 3-Point Protractor (`Measure` / `M` key)**: Snaps pins to fastener/bearing centerlines, reports **cylindrical bore/thread/rotor diameters (`⌀`)** on first click, measures **2-point 3D spans (`0.01 mm` resolution + `ΔX / ΔH / ΔL`)** and **3-point 3D angles (`∠` in degrees)**, and supports **multi-dimension pinning (`Pin`)** onto the 3D scene.
- **Guided Service Manual Workshop Procedures, 3-Stage Helical Teardown & 3D Callouts**:
  - **Guided Workshop Procedures (`Workshop` selector)**: Step-by-step dependency-ordered Kawasaki KLE650 procedures (*24,000 km Valve Clearance Check*, *Wet Multi-Plate Clutch Pack Overhaul*, *Front Nissin Caliper & 300 mm Rotor Service*, and *6-Speed Shift Drum & Dog-Clutch Inspection*) that remove prerequisites step-by-step, fly to active fasteners, and display wrench/feeler specs and `N·m` tightening torques.
  - **`▶ Teardown` Sequencer**: Stage 1 (`0–50%`) spins right-hand ISO/JIS threaded bolts, screws, nuts, and spark plugs counter-clockwise out of their tapped female bores; Stage 2 (`24–78%`) lifts covers, calipers, and housings off alignment dowels; Stage 3 (`48–100%`) fans out perimeter gaskets, O-rings, shims, bearings, and internal stacks.
  - **3D Floating Fiche Callout Badges (`Callouts` / `C` key)**: Projects `#MM · fastener spec · N·m` badges onto 3D component pivots with click-to-select and double-click-to-`100×`.
- **Complete Functional Subsystems & Live Kinematics (Idle-0% GPU)**:
  - **649 cc 180°-crank parallel-twin internals**: crankshaft, split con-rods & plain shells, pistons & 3-ring packs, gear-driven balancer, DOHC camshafts & bolted `34T` sprockets, 8 valves/springs/shims/tappets, 13-plate wet clutch (with **live handlebar clutch lever → release arm → pull-rod & pressure-plate lift + countershaft declutching**), trochoid oil pump & `39T` gear, and 6-speed constant-mesh dog gearbox with **live 3-track shift cam drum (`SYS-D_36`), 3 selector forks (`SYS-D_37`) & sliding dog gears** driven by gear buttons `N, 1..6`.
  - **Hydraulics, Controls & Electrics**: Bosch 9.1MB 2-channel ABS modulator (`SYS-C_13`), braided front & rear brake lines + crimped M10 banjo eyes (`SYS-C_14..15`), **live front brake lever, rear brake pedal & high-intensity LED stop lamp actuation**, live-flexing clutch & dual pull/return throttle Bowden cables (`SYS-F_19`), Denso direct stick coils (`SYS-F_16`), 18-pole copper-wound 3-phase stator & 12V starter motor (`SYS-F_17`), YTX12-BS battery, Denso ECU, finned MOSFET regulator/rectifier & left-frame disc horn (`SYS-F_18`), **4-position (`80 mm`) adjustable windscreen**, and **deployable forged side stand**.
  - **Demand-Driven Idle-0% GPU Rendering**: Automatically sleeps `EffectComposer` post-processing and scene matrix traversal once camera damping and slewed animations settle, dropping idle laptop GPU power draw to `0%`.
  - Official primary (`88/42`), gear, and final (`46/15`) ratios driving an instanced 114-link 520 O-ring chain, thermostat & radiator fan (`95 °C` on / `91 °C` off), canvas-rendered 4.3-inch TFT cluster, `150 mm` / `145 mm` suspension travel, `±35°` steering, and an `AudioWorklet` 180°-twin mechanical/exhaust synthesizer.

## Tech Stack

- **Blender 5.x (`bpy`)**: 100% scripted procedural geometry, threaded ISO/JIS hardware (`blender/scripts/kv650/hardware.py`), drilled female mating bores, 3D sculpted tyre tread sipes, procedural PBR normal maps, and glTF 2.0 export.
- **Rigid-Transform Hardware Deduplicator (`tools/dedup-meshes.mjs`), gltf-transform & Khronos glTF Validator**: Deduplicates identical rigidly-placed fasteners onto shared canonical glTF meshes (`1,140 → 959` unique meshes), applies 16-bit per-mesh quantization (`--quantize-position 16`) + Meshopt compression + WebP textures, and validates `0 errors, 0 warnings` (`tools/validate-glb.mjs`).
- **Three.js + Vite + Web Audio API**: Studio lighting, ACES Filmic tone mapping, half-res GTAO, local clipping planes, dual `PerspectiveCamera` / `OrthographicCamera` optics, and real-time rig & cable kinematics.

## Commands

```bash
npm install && npm --prefix web install
npm run web:model     # build in Blender, deduplicate hardware meshes, optimize (16-bit Meshopt), validate & copy
npm run model:test    # run fast Blender + validator smoke test
npm run model:audit   # run local 3D envelope & multi-view studio silhouette IoU audit (0.79-0.81 IoU)
npm run web:dev       # run Vite dev server at http://localhost:5173
npm run web:build     # build static production bundle in web/dist/
```

The repository includes the latest built model (`web/public/models/kv650.glb`), so `npm run web:dev` runs without Blender installed. See [blender/README.md](blender/README.md) for headless render and reference-overlay commands.

## Repository Layout

- [`PLAN.md`](PLAN.md): 100× engineering specification, hardware rules, CAD workstation architecture, and 36-fiche roadmap
- [`references/SPECS.md`](references/SPECS.md): consolidated, sourced KLE650 technical specifications
- [`blender/`](blender/README.md): Python modeling pipeline, threaded hardware builders, and part scripts
- [`references/`](references/README.md): dimensions, fiche manifest, and calibrated reference cameras
- `tools/dedup-meshes.mjs`: Euclidean rigid-transform shared fastener mesh deduplicator
- `tools/validate-glb.mjs`: Khronos glTF + KV650 engineering BOM validator (enforced in GitHub Actions CI)
- `tools/audit-silhouettes.py`: local deterministic 3D envelope & multi-view studio silhouette IoU auditor
- `web/`: Three.js + Vite engineering CAD & CAE workstation (`viewer.js`, `cad.js`, `cae.js`, `procedures.js`, `export.js`, `rig.js`, `cables.js`, `chain.js`, `dashboard.js`)
- [`LICENSE`](LICENSE): MIT License with non-affiliation & workshop manual verification notice
