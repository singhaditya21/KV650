# Reference photos

The model is checked against photos of the real bike.

**Photos stay local.** Put them in `photos/`, which Git ignores. Never commit them to this public repo, and never use them as textures.

## What's here

- [`dimensions.json`](dimensions.json): official 2026 Versys 650 specs (model code KLE650HTFNW) from Kawasaki's spec sheet. Use these to scale the model: wheelbase 1,415 mm, length 2,165 mm, 25° rake, 108 mm trail, 300 mm and 250 mm discs, and the tyre sizes.
- [`sources.json`](sources.json): every reference photo with what it shows, its source URL and its licence. This lets anyone rebuild the photo set. It holds 20 images from Kawasaki's official product page and 36 official parts diagrams (chassis: frame, frame fittings, swingarm, footrests, front fork, rear shock, handlebar; engine: crankcase, cylinder head, head cover, cylinder, engine covers, oil pan, mufflers; cooling and intake: radiator, water pipes, air cleaner, fuel injection; internals: crankshaft, camshafts, valves, clutch, transmission, balancer; bodywork and lighting: upper, centre and lower cowlings, fuel tank, seat, seat cover, side covers, front and rear fenders, headlights, taillight, turn signals) from Kawasaki's owner centre, all copyrighted and for reference only, plus 3 from Wikimedia Commons (CC BY-SA 4.0).

### Coverage

| View | Covered by |
| --- | --- |
| Right side | `kaw_side_right_studio.png` (clean studio shot, the primary reference), plus road and show-stand photos |
| Front three-quarter, right | Three studio shots (low resolution) and show-stand photos |
| Front | Riding shots only, with a rider in the way |
| Top | Rider's-eye view of the cockpit and tank |
| Details | Front fairing and screen, right side of the engine and exhaust, tail light, TFT, fuel cap, accessories |
| **Left side** | **Missing.** The chain, sprockets and clutch side need it. |
| **Rear** | **Missing,** except a tail-light close-up |
| Frame and swingarm structure | Kawasaki parts diagrams F2120 (frame) and F2141 (swingarm) |
| Fork, yokes and rear shock | Kawasaki parts diagrams F2340 (front fork), F2151 (rear shock) and F2310 (handlebar) |
| Engine exterior and exhaust | Right side in the photos; left side and hidden parts from diagrams E1411, E1111, E1112, E1120, E1431, E1434 and E1140 |
| Engine internals | Kawasaki parts diagrams E1321, E1230, E1210, E1350, E1361 and E1323 |

## Camera matches

`views.json` lists a camera for each photo. With the right camera, a render of the model lines up with the photo. Camera settings are plain numbers, so this file is committed.

```json
{
  "views": [
    {
      "name": "side_left_01",
      "photo": "photos/side_left_01.jpg",
      "location": [6.3, 0.15, 0.8],
      "target": [0.0, 0.0, 0.65],
      "lens": 85,
      "sensor_width": 36
    }
  ]
}
```

`location` and `target` use the model's Blender coordinates, in metres:
- The nose points to -Y, and the rider's left is +X.
- The ground is Z = 0.
- Y = 0 is the middle of the wheelbase.

`npm run model:render -- --compare` writes two images for each view to `build/renders/`:
- `<name>_overlay.png` shows the render blended over the photo.
- `<name>_side.png` shows the photo and the render next to each other.

Adjust the camera until the wheels and frame line up, then adjust the part scripts until everything else does.
