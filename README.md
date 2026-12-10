# KV650

An interactive 3D engineering visualizer and configurator for the **Kawasaki Versys 650 (KLE650H)**, built to run in the browser with Three.js and WebGL.

> **Status: planning.** This repository has no application code yet. This README records the scope agreed so far. Development hasn't started.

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
- **India pricing**: live kerb mass from a 218.0 kg base and ex-showroom price from an INR 8,63,000 base.
- **`.glb` / `.gltf` loader**: drag and drop real high-poly meshes onto the studio stage to inspect them.

## Tech stack

- **Three.js / WebGL** for rendering, with post-processing passes from the Three.js examples
- **Web Audio API** for engine sound
- **Plain HTML, CSS and JavaScript** in one `index.html` to start, with no build step

## Does this project use Blender?

**The app itself doesn't need Blender.** It runs entirely in the browser, and the v1 and v2 geometry is generated in code.

**Blender comes in only if you want realistic models.** Photorealism needs `.glb` meshes, and Blender is the free tool for that:

- Model or clean up the motorcycle and its parts, or import CAD and convert it.
- Bake normal and ambient-occlusion maps, and author PBR textures.
- Export to `.glb` / `.gltf`, which the app's loader reads.

So Blender would be part of the asset pipeline. It wouldn't be part of the codebase or a runtime dependency.

## Repository layout

Nothing yet besides this README.
