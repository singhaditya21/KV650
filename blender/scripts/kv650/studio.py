"""Check-render setup: studio lighting, standard views and photo comparison.

These renders are for checking the model against reference photos. They are
not exported; only registered parts go into the .glb.
"""

import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from . import REFERENCES_DIR, materials

# Standard views around a bike-sized subject (about 2.2 m long, 1.4 m tall).
# Nose points to -Y, rider's left is +X.
VIEWS = {
    "side_left": dict(location=(6.5, 0.0, 0.75), target=(0.0, 0.0, 0.65), lens=85),
    "side_right": dict(location=(-6.5, 0.0, 0.75), target=(0.0, 0.0, 0.65), lens=85),
    "front": dict(location=(0.0, -7.0, 0.9), target=(0.0, 0.0, 0.7), lens=85),
    "rear": dict(location=(0.0, 7.0, 0.9), target=(0.0, 0.0, 0.7), lens=85),
    "top": dict(location=(0.0, 0.0, 9.0), target=(0.0, 0.0, 0.0), lens=70),
    "three_quarter_front_left": dict(location=(4.6, -4.6, 1.6), target=(0.0, 0.0, 0.6), lens=70),
    "three_quarter_rear_right": dict(location=(-4.6, 4.6, 1.6), target=(0.0, 0.0, 0.6), lens=70),
}

_HELPER_PREFIX = "studio_"


def setup(engine="EEVEE", samples=64, resolution=(1600, 900), floor=True):
    """Light the scene like a neutral photo studio and set render options."""
    scene = bpy.context.scene

    world = bpy.data.worlds.new(f"{_HELPER_PREFIX}world")
    scene.world = world
    if world.node_tree is None:  # Blender before 5.0 needs nodes switched on
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*materials.srgb("#c9ccd1"), 1.0)
    bg.inputs["Strength"].default_value = 0.35

    _area_light("key", (4.0, -4.0, 5.0), 1500, 3.0)
    _area_light("fill", (-4.5, -3.0, 3.0), 600, 4.0)
    _area_light("rim", (0.0, 5.0, 4.0), 900, 3.0)
    _area_light("top", (0.0, 0.0, 5.5), 700, 5.0)

    if floor:
        bpy.ops.mesh.primitive_plane_add(size=400.0, location=(0.0, 0.0, 0.0))
        plane = bpy.context.active_object
        plane.name = f"{_HELPER_PREFIX}floor"
        plane.data.materials.append(
            materials.principled(f"{_HELPER_PREFIX}floor", color=materials.srgb("#8a8d91"),
                                 roughness=0.8))

    if engine.upper() == "CYCLES":
        scene.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = True
        scene.cycles.device = "GPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    else:
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = samples
        # Ray tracing lets see-through materials (screen, lenses) refract.
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True

    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    return scene


def _area_light(name, location, power, size):
    light = bpy.data.lights.new(f"{_HELPER_PREFIX}{name}", "AREA")
    light.energy = power
    light.size = size
    obj = bpy.data.objects.new(f"{_HELPER_PREFIX}{name}", light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    _aim(obj, (0.0, 0.0, 0.5))
    return obj


def _aim(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def camera(location, target, lens=50.0, sensor_width=36.0, name="check", ortho_scale=None):
    """Create (or move) the check camera and make it the scene camera.

    ortho_scale: if given, use an orthographic camera this many metres wide.
    Suits studio photos shot from far away, which are nearly true elevations.
    """
    cam_name = f"{_HELPER_PREFIX}camera_{name}"
    obj = bpy.data.objects.get(cam_name)
    if obj is None:
        data = bpy.data.cameras.new(cam_name)
        obj = bpy.data.objects.new(cam_name, data)
        bpy.context.scene.collection.objects.link(obj)
    if ortho_scale:
        obj.data.type = "ORTHO"
        obj.data.ortho_scale = ortho_scale
    else:
        obj.data.type = "PERSP"
    obj.data.lens = lens
    obj.data.sensor_width = sensor_width
    obj.data.sensor_fit = "HORIZONTAL"
    obj.data.clip_end = 200.0
    obj.location = location
    _aim(obj, target)
    bpy.context.scene.camera = obj
    return obj


def render(path, transparent=False):
    scene = bpy.context.scene
    scene.render.film_transparent = transparent
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def render_view(name, out_dir):
    view = VIEWS[name]
    camera(view["location"], view["target"], view["lens"], name=name)
    return render(os.path.join(out_dir, f"{name}.png"))


def render_focus(obj_names, out_path, direction=(-0.75, -0.55, 0.35), lens=85.0, margin=0.85):
    """Frame one or more parts (or assemblies) and render them close up.

    direction: from the parts towards the camera. The default looks from the
    front right and a little above.
    """
    from mathutils import Vector as V
    keep = set()
    corners = []
    for name in obj_names:
        obj = bpy.data.objects[name]
        meshes = [obj] if obj.type == "MESH" else [c for c in obj.children_recursive if c.type == "MESH"]
        for m in meshes:
            keep.add(m.name)
            corners += [m.matrix_world @ V(c) for c in m.bound_box]
    centre = sum(corners, V()) / len(corners)
    radius = max((c - centre).length for c in corners)
    scene = bpy.context.scene
    aspect = scene.render.resolution_x / scene.render.resolution_y
    half_fov = math.atan(18.0 / lens)                     # 36 mm sensor, fitted horizontally
    half_fov_v = math.atan(math.tan(half_fov) / aspect)
    distance = max(0.012, radius * margin / math.sin(min(half_fov, half_fov_v)))
    location = centre + V(direction).normalized() * distance
    cam = camera(tuple(location), tuple(centre), lens, name="focus")
    cam.data.clip_start = max(0.0005, min(0.05, distance * 0.02))
    # Isolate: hide every other part for this render.
    hidden = [o for o in scene.objects
              if o.type == "MESH" and "bom_code" in o and o.name not in keep]
    for o in hidden:
        o.hide_render = True
    try:
        return render(out_path)
    finally:
        for o in hidden:
            o.hide_render = False


def load_reference_views():
    """Read references/views.json: camera matches for local reference photos."""
    path = os.path.join(REFERENCES_DIR, "views.json")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return json.load(f).get("views", [])


def compare(view, out_dir, opacity=0.5):
    """Render a reference view over its photo.

    Writes <name>_overlay.png (render blended over the photo),
    <name>_tint.png (the model as a magenta silhouette over the photo) and
    <name>_side.png (photo and render next to each other).
    """
    photo_path = os.path.join(REFERENCES_DIR, view["photo"])
    if not os.path.exists(photo_path):
        raise FileNotFoundError(f"Reference photo not found: {photo_path}")
    photo = bpy.data.images.load(photo_path)
    width, height = photo.size

    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = width, height
    camera(view["location"], view["target"], view.get("lens", 50.0),
           view.get("sensor_width", 36.0), name=view["name"],
           ortho_scale=view.get("ortho_scale"))
    # Only the model goes over the photo: hide the studio floor for this render.
    floor = bpy.data.objects.get(f"{_HELPER_PREFIX}floor")
    if floor is not None:
        floor.hide_render = True
    try:
        render_path = render(os.path.join(out_dir, f"{view['name']}_render.png"),
                             transparent=True)
    finally:
        if floor is not None:
            floor.hide_render = False
    rendered = bpy.data.images.load(render_path)

    photo_px = _pixels(photo)
    render_px = _pixels(rendered)
    alpha = render_px[..., 3:4] * opacity
    overlay = photo_px.copy()
    overlay[..., :3] = photo_px[..., :3] * (1.0 - alpha) + render_px[..., :3] * alpha
    overlay[..., 3] = 1.0
    _save(overlay, os.path.join(out_dir, f"{view['name']}_overlay.png"))

    # Silhouette: the model as a magenta wash over the photo, easy to read even
    # where black parts sit over dark parts of the photo.
    tint = photo_px.copy()
    a = render_px[..., 3:4] * 0.55
    tint[..., :3] = photo_px[..., :3] * (1.0 - a) + np.array([1.0, 0.0, 0.85]) * a
    tint[..., 3] = 1.0
    _save(tint, os.path.join(out_dir, f"{view['name']}_tint.png"))

    solid = render_px.copy()
    solid[..., :3] = render_px[..., :3] * render_px[..., 3:4] + (1.0 - render_px[..., 3:4])
    solid[..., 3] = 1.0
    side = np.concatenate([photo_px, solid], axis=1)
    _save(side, os.path.join(out_dir, f"{view['name']}_side.png"))

    for img in (photo, rendered):
        bpy.data.images.remove(img)


def _pixels(image):
    width, height = image.size
    px = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(px)
    return px.reshape(height, width, 4)


def _save(pixels, path):
    height, width = pixels.shape[:2]
    image = bpy.data.images.new(os.path.basename(path), width, height, alpha=True)
    image.pixels.foreach_set(np.ascontiguousarray(pixels, dtype=np.float32).ravel())
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)
    return path
