# KV650 build plan

How the photorealistic Versys 650 visualizer will be built. [README.md](README.md) describes what the app will do; this file covers how to get there.

> **Status: every phase has a first pass, and the app is live at https://singhaditya21.github.io/KV650/** (deployed by `.github/workflows/deploy-pages.yml` on each push to master that changes `web/`). Remaining work is the refinements listed below. The history: the pipeline (phase 1) and most references (phase 0) are done; left-side, rear and internal references are still missing. Modelled so far, matched to the studio side photo: wheels and brakes (SYS-C, 12 parts), frame and swingarm (SYS-A, 5 parts), and suspension and steering (SYS-B, 9 parts), all first pass. That completes the rolling chassis. Engine exterior, exhaust and final drive (SYS-D, 12 parts), cooling and intake (6 more SYS-D parts), a first pass of bodywork and lighting (SYS-E, 14 parts), and controls (SYS-F, 14 parts) are done too: 72 parts, the whole bike. The bodywork has had one refinement pass, and the engine internals for the cutaway are modelled (16 more SYS-D parts, 88 in all). Phase 3 has a first pass: eight procedural normal maps (tyre tread, disc turning marks, radiator fins, cast grain, plastic stipple, seat vinyl, paint flake, brushed steel) generated in code, UV-mapped onto the parts and exported as WebP; the whole model is 3.3 MB. Phase 4 has a first pass: a Vite + Three.js viewer (`web/`) with studio environment reflections, ACES Filmic tone mapping, soft shadows, GTAO ambient occlusion and bloom on the LEDs, plus camera presets, part picking with an info card from the model's metadata, a searchable parts list, an explode slider and a cutaway toggle. Phase 7 has a first pass too: the viewer animates the crank, rods, pistons, valves, cams, clutch, gearbox, balancer, sprockets and wheels from the model's metadata (official primary, gear and final ratios; valve timing matched to the phased cam lobes), plus front and rear suspension travel (the shock telescopes between its eyes) and steering, driven by a dyno panel with RPM, gear, slow motion and road speed. Checked numerically in the browser: the rods stay on the piston pins over a full 720 degree cycle, the stroke is 60.00 mm, and the shock's lower eye tracks the swingarm exactly. Phase 6 has a first pass: part cards list each part's materials and overall size (exported from Blender), with Frame and Isolate 360° actions; view modes are Solid, X-ray (cases and bodywork see-through), Ghost (everything but the selection see-through) and Wireframe; explode works across all systems or only the selected part's system, with dashed leader lines back to each part's home position; keyboard shortcuts are Esc, F and I. Phase 5 has a first pass: a Configure tab picks one of four two-tone colourways (bodywork paint, accent paint and the luggage lids recolour live), black or gold fork tubes, and four touring accessories modelled as a new SYS-G system (28 L panniers on rails, a 47 L top case on a carrier, engine guards, LED fog lamps that need the guards), with a live ex-showroom price from INR 8,63,000 and kerb mass from 218.0 kg, read from `web/src/data/configurator.json`. The choice is kept in the URL hash, so a configuration can be shared as a link. Accessory clearances were measured in the viewer: fog lamps stay 73 mm from the front tyre at full lock and full compression, panniers 96 mm from the rear tyre at full compression. Phase 8 has a first pass: engine sound synthesised in an AudioWorklet (`web/src/audio/`). Exhaust pulses fire at the real exhaust-valve openings (140 and 320 crank degrees, the 180/540 beat of a 180 degree twin), ring through a header waveguide and a muffler model, with intake roar, valve ticks, cam-chain whir, primary-gear whine, the starter motor and dyno roller noise on top. The rig now models engine speed in real time (starter cranking, catch and flare, finite rev rates that are slower in gear, overrun, a bouncing rev limiter and spin-down), so the picture, readouts and sound share one rpm. Checked by rendering offline: the firing-cycle harmonics at k = 2 and 6 are suppressed, as two pulses a quarter-cycle apart require, and nothing clips. Phase 9 has a first pass: GitHub Pages hosting, with the model URL versioned by its content hash. Budgets are met with room to spare: 362k triangles (budget 1-2 M), about 4.4 MB first load (budget 25 MB), and smooth frame rates on desktop. Next: the refinements below.

### Front-end rebuild (in progress)

Goal: showroom realism matched to Kawasaki's 2027 studio photos, and a parts-diagram explode down to
individual components. Parts can now be assemblies (an empty grouping component meshes; codes like
`SYS-B_01-03_cap` for component 3 of `SYS-B_01`). The viewer animates assemblies, and explode depth
can stop at systems, go down to every component, or drill into the selected assembly; the parts list
is a tree. Done: fork legs (Showa separate-function layout from the spec research: spring and preload
left, damping and rebound right; caps, adjusters, rods, seal stacks, bushes, spring and collar,
cartridge, bolts, gasket) and both yokes (pinch bolts, stem nut and washer, bearings, adjusting nut,
dust seal); front wheel (casting, 6004 bearings, distance collar, grease seals, axle collars, valve);
both 300 mm discs (rotor, carrier, 10 floating buttons, 5 bolts each); both Nissin calipers (body,
pistons and seals, pads, pad pin and spring, bleed valve and cap, holder, slide pins and boots, banjo
bolt and copper washers, mounting bolts): 11 assemblies, 135 components. Next: the cowl, headlight,
screen, mirrors, handlebar and fender, matched to the new studio photos. Known
fixes for that pass: handlebar ends 25 mm too wide each side, mirrors about 50 mm too high, cam
sprockets 36T instead of 34T, a four-position screen with 80 mm travel.

### Refinements noted for audio

- The sound is synthesised, not sampled: its character (pipe length, muffler resonance, level balance) is tuned by ear and analysis, not matched to a recording of the bike.
- Sound plays at real engine speed; slow motion slows only the picture.
- No doppler, distance or camera-position effects.

### Refinements noted for the configurator

- Accessory prices and masses are estimates: Kawasaki India doesn't publish them. Confirm with a dealer.
- Colourway hex values are by eye; India's colour list changes by model year.
- Accessory shapes are generic (no reference photos), and the gold fork finish is not a Kawasaki option.
- gltf-transform's dedup merges materials with identical values, so recolourable materials are kept slightly different and the validator checks they survive.
- Production needs a versioned model URL when deployed (dev already skips the cache).

### Refinements noted for drill-down

- Torques and service notes cover 20 parts (`web/src/data/service.json`). Kawasaki's owner's manuals give only a few torques (rear axle nut, oil drain bolt, oil filter); front axle, caliper, sprocket and steering-stem torques are in the service manual, which isn't public, so they're left out. Intervals come from a third-party schedule that cites the 2021 manual, and are tagged as such on the cards.
- The camera does not pull back as the bike explodes, so the top of a full explode can leave the frame.
- The view and explode dropdowns are not deep-linkable (no URL state).

### Refinements noted for animation

- The chain keeps its 114 links while the path length changes with suspension travel, so the links are spread a
  little tighter than the true 15.875 mm pitch (15.70-15.75 mm); there is no slack or sag. Rollers aren't phased
  to the sprocket teeth.
- Coolant warm-up runs about 6x faster than a real engine (the fan first cuts in after about 70 s of idling), and
  the dyno gives the radiator no ram air, so the fan does all the cooling.
- Valve timing (exhaust 140-380, intake 340-580 crank degrees) and 8.5 mm lift are estimates.
- The TFT dashboard is an original layout, not Kawasaki's. Its odometer starts at an arbitrary 4,862 km and the fuel at 86 percent; trip and fuel run in real time from the dyno roller and the engine.

### Refinements noted for materials

- No baked ambient occlusion yet (planned with the viewer's post-processing instead: SSAO/GTAO).
- Tyre sidewall lettering and decals are intentionally left off.
- Colours are tuned by eye against the studio photos under the check-render lighting; recheck under the viewer's HDRI.

### Refinements noted for the engine internals

- Rod length (105 mm), compression height, valve sizes and angles, cam lobe profiles, clutch plate count and gear widths are estimates; bore, stroke, tooth counts and the primary ratio are official.
- The output shaft moved to Y 0.072, Z 0.440 so the 39T first-gear wheel fits inside the crankcase and the chain's top run clears the swingarm pivot; the chain is now 114 links (derived, not checked against a parts list).
- The cam chain is a plain band; its guides and tensioner are not modelled.
- Internals are posed at crank angle 0 (right cylinder at top dead centre, valves closed); the web app animates them from the metadata.

### Refinements noted for controls

- Bar bend between the traced clamp and bar end, lever shapes and the mirror heads are approximate.
- The instrument cluster's exact position and tilt are hidden in side views; it is placed from the rider's-view photo.
- Rider footrest brackets and the pedals follow the footrest diagram loosely; the left side (gear lever, side stand) has no photo yet.
- Battery, wiring, horn and ECU are not modelled (hidden).

### Refinements noted for bodywork

Done in the refinement pass: the nose is lofted through a creased section (flat flanks, shoulder crease, centre ridge); the side panels have the traced character crease, a black accent band and a black vent insert, and the lower wing wraps in around the radiator; the grey paint is darker and less metallic.

Still open:
- The windscreen is wider and flatter than the real one.
- All widths are estimates; a straight-on front or top photo would pin them down.
- The tank's black and grey paint split, and the tail's silver accents, are not modelled.
- No decals or badges (intentionally; see the branding decision in phase 0).

### Refinements noted for cooling and intake

- Radiator, fan, airbox and throttle body positions are solved for clearance (fork compression and steering lock, head cover, frame pipes), not measured; the photos only show the radiator core through the side shroud.
- Hose routing, the thermostat and the water pump position are approximate.

### Refinements noted for the engine and drivetrain

- Engine blocks are simple extrusions and slabs; the real castings have far more surface detail (ribs, bosses, cast lettering).
- Cylinder tilt (25°), deck and head heights, and cylinder pitch are estimates that fit the exhaust port position in the photo.
- The left side (generator cover, sprocket cover, output shaft and chain line) has no photo yet; the 112-link chain count follows from the estimated output shaft position.
- Header colour (thin-film bronze) is a little bright against the photo; tune in the materials pass.
- The black lower engine cowl seen in the photos is bodywork, to model with SYS-E.

### Refinements noted for the suspension

- The fork follows the official 25° rake; the photo suggests a slightly steeper visible leg, probably because only part of the upper tube shows.
- Yoke plan shapes, their heights on the steering axis, and the fork top height are estimates (hidden by bodywork).
- Fork leg spacing (205 mm between centres) and the outer tube diameter are assumed.
- Shock spring coil count and wire size are estimates.

### Refinements noted for the frame and swingarm

- Pipes hidden by bodywork (main pipe path, head pipe height, cross members) are estimates from the parts diagram's layout, not measurements.
- The swingarm arms are flat-sided extrusions of the traced right-arm profile; the left arm copies the right because there's no left-side photo yet.
- Rider and passenger footrest brackets are not modelled yet (parts diagram F2160 is in the references).

### Refinements noted for wheels and brakes

- Tyre tread pattern and sidewall lettering (normal map, phase 3).
- Front calipers are simplified curved blocks; the real castings are boxier, with visible bolts.
- Rear disc has no ABS tone ring yet.
- Rear caliper bracket shape is a placeholder; check it once the swingarm is modelled.
- Rim widths (MT3.50 and MT4.50), hub sizes and disc hole patterns are assumed, not measured.

## Decisions

| Decision | Choice |
| --- | --- |
| Realism target | Photorealistic |
| Where the geometry comes from | Modelled from scratch in Blender. No bought models, scans or CAD. |
| Who models | Claude, by writing Blender Python (`bpy`) scripts. That includes the bodywork. |
| Reference | Detailed photos from the internet, scaled from published dimensions |
| Timeline | Whatever it takes. Quality comes first. |

## How scripted modelling works

Every part is generated by a Python script kept in this repo. Re-running the scripts rebuilds the whole bike, so fixing a part means changing code.

For each part, the loop is:

1. Write or adjust the script that builds the part.
2. Render it headless from the same angle as a reference photo.
3. Compare the render with the photo, then go back to step 1 until they match.

**What to expect from each kind of part:**

| Part type | Examples | Expected accuracy |
| --- | --- | --- |
| Precise mechanical parts | Wheels, tyres and tread, brake discs, calipers, sprockets, chain, springs, fasteners, radiator core, frame and swingarm tubes, exhaust pipes, engine internals | Very high. These are defined by dimensions. |
| Cast or machined housings | Engine cases, covers, fork legs, shock body, brackets | High, after several compare rounds |
| Smooth, flowing bodywork | Fuel tank, front fairing, headlight cowl, side panels, seat, mudguards, screen | Close to the real bike, but not exact. This is the known weak spot of scripted modelling. |

## Conventions

- **Units and axes:** metres at 1:1 scale, exported with glTF's Y-up axis.
- **Naming:** every mesh is named after its BOM code, for example `SYS-B_07_rear_shock`. The BOM, explode views and animations all find parts by these names.
- **Pivots:** each part's origin sits on its real rotation axis (wheel axles, fork tubes, steering head, crank, cams). Animation then needs no offsets.
- **Explode data:** explode directions and distances are stored as custom properties on each mesh.
- **Variants:** screen heights, panniers, top case, crash guards and fog lamps are separate meshes the app can toggle.
- **Reference photos:** they stay on the local machine. They are never committed to this public repo and never used as textures.

## Phases

### 0. Reference and dimensions

- Collect photos of the bike from the side, front, rear, top and three-quarter angles, plus close-ups of each system.
- Record the published dimensions (wheelbase, overall length, width and height, seat height, 17-inch wheels) and use them to scale the photos.
- Use the service manual, if available, for internals, part codes and fastener torques.
- Decide on branding. The repo is public, so Kawasaki logos and livery need care; plain colorways avoid the issue.

### 1. Blender pipeline

- Install Blender. Ask before downloading it (about 400 MB from blender.org).
- Set up headless scripting: `blender -b -P script.py`.
- Write shared helpers for naming, pivots, explode data and materials.
- Write a reference-camera setup that renders each part at the same angle as its photo.
- Write a one-command export from Blender to an optimized `.glb`.

### 2. Modelling, from most exact to hardest

1. Wheels, tyres and brakes
2. Frame and swingarm
3. Front and rear suspension
4. Engine exterior (cases, covers, cylinder block, head)
5. Exhaust system
6. Cooling (radiator, fan, hoses)
7. Controls and cockpit (bars, levers, TFT housing, mirrors)
8. Lighting (headlamps, tail lamp, indicators)
9. Bodywork (tank, fairing, side panels, seat, mudguards, screen)
10. Accessories (panniers, top case, crash guards, fog lamps)
11. Engine internals for the cutaway (pistons, rods, crank, cams, valves, throttle bodies, clutch, gearbox)

Mechanical parts come first so the bike's proportions are fixed before the bodywork is fitted around them.

### 3. Materials and textures

- Bake normal and ambient-occlusion maps in Cycles. The M1 Pro's GPU handles this.
- Generate PBR textures procedurally: brushed rotors, tyre tread, heat-blued headers, sand-cast covers.
- Use glTF material extensions that Three.js supports:
  - clearcoat for paint
  - transmission for the screen and lenses
  - emissive strength for the LEDs
- Add metallic paint flake with a small custom shader in Three.js.

### 4. Web viewer foundation

- Use Vite and Three.js. The build step makes the Draco/Meshopt and KTX2 loaders easy.
- Light the scene with real HDRI environments (Poly Haven, CC0).
- Post-processing: ACES Filmic tone mapping, contact shadows, ambient occlusion (SSAO/GTAO) and selective bloom.

### 5. Configurator

- Swap colorways by changing materials.
- Toggle accessories, with kerb mass and INR price read from a data file.

### 6. BOM and drill-down

- Keep the BOM as JSON keyed to mesh names.
- Build:
  - click-to-frame camera and spec cards
  - part isolation
  - explode views with leader lines
  - X-ray, ghost and wireframe modes

### 7. Engine cutaway and dyno

- Animate the internals in code from the crank angle (180° phase).
- Drive these from the dyno state: gearbox, sprockets, chain, rear wheel, fan, TFT, suspension and steering.

### 8. Audio

- Crossfade sampled exhaust loops by RPM. Use licensed samples or a recording of a real bike.

### 9. Optimize, test and deploy

- Compress with gltf-transform (Meshopt or Draco for meshes, KTX2 for textures) and check files with the glTF Validator.
- Budgets:
  - about 1–2 M triangles
  - mostly 2K textures, 4K for paint
  - first load under about 25 MB
  - 60 fps on desktop
- Host on GitHub Pages or Vercel.

## Storing large files

- Commit the Python scripts and the optimized `.glb` files the app loads.
- Keep `.blend` files, raw textures and renders out of normal Git. GitHub rejects files over 100 MB, so use Git LFS or separate storage if they need keeping. They can be regenerated from the scripts anyway.

## Planned layout

```
blender/
  scripts/
    kv650/      # shared helpers, including export
    parts/      # one module per system or part group
references/     # camera matches (photos stay local)
tools/          # .glb validation
web/            # Vite + Three.js app
  public/models/  # optimized .glb files
  src/data/       # BOM, colorways, accessories, prices
```

## Risks

- **Bodywork accuracy:** scripted surfaces won't match the real curves exactly. More compare rounds help, but there's a ceiling.
- **Reference gaps:** internals and hidden brackets may be poorly photographed. The service manual or a simplified design fills the gaps.
- **Performance:** a fully detailed bike with internals can exceed web budgets. Level-of-detail meshes and loading internals only when needed keep it in check.
