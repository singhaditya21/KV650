# Reference photos

The model is checked against photos of the real bike.

**Photos stay local.** Put them in `photos/`, which Git ignores. Never commit them to this public repo, and never use them as textures.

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
