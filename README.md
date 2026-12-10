# KV650 — Kawasaki Versys 650 3D Engineering Visualizer

An interactive 3D mechanical teardown, hierarchical bill-of-materials (BOM), and kinematics analyzer for the **Kawasaki Versys 650 (KLE650)**, modelled 100% procedurally in Blender Python (`bpy`) and rendered in the browser with Three.js / WebGL.

**Live app: https://singhaditya21.github.io/KV650/**

> **Disclaimer:** This is an unofficial personal engineering project. It is not affiliated with, endorsed by, or sponsored by Kawasaki Heavy Industries or India Kawasaki Motors. Specifications, fastener sizes, and tightening torques are reference values compiled from published sources and should always be verified against an official Kawasaki service manual.

## Engineering Scope

This is a **mechanical engineering inspection tool**, not a consumer showroom configurator:

- **100× Macro Zoom & Physical Scale HUD**: Continuous optical/orbit zoom from `1×` whole-bike elevation (`~2.7 m` span) past `100×` macro magnification (`~27 mm` span — inspecting individual `M6` thread flanks, Allen sockets, cross-drilled banjo ports, circlip lugs, and ball-bearing races) with an adaptive `0.5 mm` near plane, quick-zoom presets (`1×`, `10×`, `50×`, `100×`), and a live millimetre scale bar.
- **Screw-Level Multi-Stage Exploded Views**: Assemblies (`SYS-A` through `SYS-F`) decompose down to individual ISO/JIS threaded screws, bolts, nuts, washers, dowel pins, circlips, O-rings, gaskets, oil seals, and bearings, each pulling out along its true installation axis with adaptive dashed leader lines.
- **Hierarchical BOM & Fastener Inspector**: Searchable system → assembly → component tree with instant filtering (e.g. Fasteners, Bearings & Seals), bodywork hide/ghost controls to expose the bare mechanical chassis, 360° component isolation, X-ray / Ghost / Wireframe modes, dimensions, materials, and sourced tightening torques ([web/src/data/service.json](web/src/data/service.json)).
- **Real-Time Kinematics, Cutaway & Telemetry**:
  - 649 cc 180°-crank parallel-twin internals (crankshaft, connecting rods, pistons, gear-driven balancer, DOHC camshafts, 8 valves, wet multi-plate clutch, 6-speed transmission).
  - Official primary (`88/42`), gear, and final (`46/15`) ratios driving an articulated 114-link 520 chain, radiator thermostat & electric fan (`95 °C` on / `91 °C` off), live canvas-rendered 4.3-inch TFT instrument panel, `150 mm` / `145 mm` suspension travel, `±35°` steering along the `25°` rake axis, and an `AudioWorklet` 180°-twin mechanical/exhaust synthesizer.

## Tech Stack

- **Blender 5.x (`bpy`)**: 100% scripted procedural geometry, threaded ISO/JIS hardware (`blender/scripts/kv650/hardware.py`), procedural PBR normal maps, and 16-bit quantized glTF export.
- **gltf-transform & Khronos glTF Validator**: Meshopt compression (`--quantize-position 16`) + WebP textures + automated BOM schema checks (`tools/validate-glb.mjs`).
- **Three.js + Vite + Web Audio API**: Studio lighting, ACES Filmic tone mapping, half-res GTAO, macro framing, and real-time rig kinematics.

## Commands

```bash
npm install && npm --prefix web install
npm run web:model     # build the model in Blender, optimize (16-bit Meshopt), validate, and copy to web/
npm run web:dev       # run Vite dev server at http://localhost:5173
npm run web:build     # build static production bundle in web/dist/
```

The repository includes the latest built model (`web/public/models/kv650.glb`), so `npm run web:dev` runs without Blender installed. See [blender/README.md](blender/README.md) for headless render and reference-overlay commands.

## Repository Layout

- [`PLAN.md`](PLAN.md): 100× engineering specification, hardware rules, and 36-fiche roadmap
- [`references/SPECS.md`](references/SPECS.md): consolidated, sourced KLE650 technical specifications
- [`blender/`](blender/README.md): Python modeling pipeline, threaded hardware builders, and part scripts
- [`references/`](references/README.md): dimensions, fiche manifest, and calibrated reference cameras
- `tools/validate-glb.mjs`: Khronos glTF + KV650 engineering BOM validator
- `web/`: Three.js + Vite engineering visualizer
