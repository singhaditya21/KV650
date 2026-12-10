# KV650

An interactive 3D engineering visualizer and configurator for the **Kawasaki Versys 650 (KLE650H)**, built to run in the browser with Three.js and WebGL.

**Live app: https://singhaditya21.github.io/KV650/**

> **Status: early development.** All 96 parts (89 for the bike and 7 touring accessories) are modelled in Blender with procedural textures. The web app has a first pass of the configurator, the drill-down views, the engine, suspension and steering animation, and synthesised engine sound. This README records the scope agreed so far, and [PLAN.md](PLAN.md) covers how it will be built.

> **Disclaimer:** This is an unofficial personal project. It isn't affiliated with, endorsed by, or sponsored by Kawasaki Heavy Industries or India Kawasaki Motors. Specifications, prices and part data are reference values to be checked against official sources.

## What it will be

A single-page web app with two layers:

1. **Configurator**: choose factory colorways and genuine touring accessories, with a live kerb mass and an ex-showroom India price.
2. **Engineering visualizer**: a 48-part bill of materials you can drill into down to individual components, with exploded views, X-ray modes and a working engine cutaway.

## Planned features

### 1. Base configurator (v1 prototype)

A procedural Three.js showcase in one `index.html`, with no external assets:

- Adventure-touring silhouette: dual-LED nose fairing, adjustable windscreen, 21 L fuel tank, trellis frame, 649 cc parallel-twin engine, USD forks, petal brake discs, offset rear monoshock.
- Options: paint colorways, fork finish, touring luggage (28 L side panniers, 47 L top case), crash guards and auxiliary fog lamps.
- Camera presets and synthesized engine audio.

### 2. Rendering quality

The v1 blockout looks far from realistic. These are the five gaps to close:

| Gap | Blockout | Target |
| --- | --- | --- |
| Geometry | Primitive meshes (`BoxGeometry`, `CylinderGeometry`, `TubeGeometry`) | High-poly `.glb` meshes with baked normal maps |
| Reflections | Point lights in empty space | HDRI studio environment maps via `PMREMGenerator` |
| Surface detail | Flat roughness and metalness values | PBR textures: brushed rotors, tyre tread, heat-blued headers, sand-cast covers, metallic paint flake |
| Post-processing | Raw WebGL output | Contact shadows, ambient occlusion, ACES Filmic tone mapping, selective bloom on LEDs |
| Audio | Oscillator synthesis | Multi-harmonic or sampled 180° crank exhaust loops |

### 3. Engineering visualizer (v2)

- **Lighting and materials**: three procedural studio environments (Dark Studio, Mountain Tarmac Sunset, White CAD Cleanroom), ACES Filmic tone mapping, tyre contact shadows, `UnrealBloomPass`, and procedural PBR maps.
- **48-part hierarchical BOM**: six collapsible systems (`SYS-A` to `SYS-F`) with live search.
- **Component drill-down**: clicking a part in the viewport or the tree frames it with the camera and opens a spec card with part code, material, dimensions, fastener torque (Nm) and service notes.
- **View modes**: 360° part isolation, system and full exploded views with dashed leader lines, internal X-ray, ghost chassis, and CAD wireframe.
- **649 cc engine cutaway**: animated 180°-phase pistons, connecting rods, crankshaft, DOHC camshafts, 8 valves, throttle butterflies and wet multi-plate clutch.
- **Dyno and telemetry**: a 6-speed gearbox driving the 15T/46T sprockets, 520 O-ring chain and rear wheel. It also drives the radiator fan (on at 95 °C and above), a live 4.3-inch TFT instrument cluster, suspension compression (150 mm front, 145 mm rear travel) and ±35° steering along a 25° rake axis.
- **India pricing**: live kerb mass from a 220 kg base (Kawasaki India's figure) and ex-showroom price from an INR 8,63,000 base.
- **`.glb` / `.gltf` loader**: drag and drop real high-poly meshes onto the studio stage to inspect them.

## Tech stack

- **Blender**, driven by Python scripts, for every 3D model. All parts are modelled from scratch.
- **Three.js / WebGL**, built with Vite, to render the exported `.glb` models
- **Web Audio API** for engine sound

## How the models are made

The target is photorealism. Every part is modelled from scratch in Blender by Python scripts in this repo, using detailed photos as reference. The scripts export an optimized `.glb` that the web app loads. Blender is only needed to build the models; the app doesn't depend on it.

See [PLAN.md](PLAN.md) for the full build plan.

## Running the viewer

```bash
npm install && npm --prefix web install
npm run web:model     # build the model in Blender and copy it into the viewer
npm run web:dev       # open http://localhost:5173
```

The repo already includes a built model (`web/public/models/kv650.glb`), so `npm run web:dev` works without Blender. `npm run web:build` writes a static site to `web/dist/` that can be hosted anywhere. Pushes to `master` that change `web/` deploy it to GitHub Pages automatically.

## Repository layout

- [`blender/`](blender/README.md): the scripts that build the 3D model, and how to run them
- [`references/`](references/README.md): camera matches for checking the model against photos
- `web/`: the Vite + Three.js viewer
- `tools/`: validation for the exported `.glb`
- [PLAN.md](PLAN.md): the build plan
- [references/SPECS.md](references/SPECS.md): the consolidated, sourced specifications
