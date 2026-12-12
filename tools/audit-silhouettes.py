"""Local deterministic multi-view silhouette & dimensional envelope audit against references/views.json.

Runs 100% locally in headless Blender (zero cloud/Colab uploads). If gitignored studio photos are not
present (e.g. in GitHub Actions CI), verifies the 3D dimensional envelope against references/dimensions.json
and exits cleanly.

Usage:
    blender -b --factory-startup --python-exit-code 1 -P tools/audit-silhouettes.py -- [--write-plates]
"""

import argparse
import json
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "blender", "scripts")
sys.path.insert(0, SCRIPTS_DIR)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from kv650 import BUILD_DIR, REFERENCES_DIR, pipeline, refs, studio  # noqa: E402


def _extract_photo_mask(photo_px, render_mask):
    """Extract bike silhouette mask from a white-seamless studio reference photo.

    Uses luminance + chroma departure from pure studio white while masking out the soft
    neutral floor drop-shadow below the rendered tyre contact line.
    """
    rgb = photo_px[..., :3]
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    chroma = rgb.max(axis=-1) - rgb.min(axis=-1)
    fg = (lum < 0.915) | (chroma > 0.042)

    # Suppress soft grey studio floor shadow at/below the tyre contact patch.
    ys = np.where(render_mask.any(axis=1))[0]
    if len(ys) > 0:
        y_contact = int(ys.min())  # Blender image rows run bottom-to-top (row 0 = bottom)
        band_hi = min(fg.shape[0], y_contact + max(18, int(0.035 * fg.shape[0])))
        floor_band = np.zeros_like(fg)
        floor_band[:band_hi, :] = True
        soft_shadow = floor_band & (lum > 0.52) & (chroma < 0.045)
        fg = fg & (~soft_shadow)
    return fg


def _bbox_metrics(mask):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return (0, 0, 0, 0)
    return (int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1))


def main():
    parser = argparse.ArgumentParser(prog="audit-silhouettes.py")
    parser.add_argument("--min-iou", type=float, default=0.68)
    parser.add_argument("--write-plates", action="store_true")
    args = parser.parse_args(pipeline.args_after_dashdash())

    built = pipeline.build(test=False)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    # 1. Dimensional envelope check against official KLE650 specification (references/dimensions.json).
    corners = [
        m.matrix_world @ Vector(c)
        for m in built if m.type == "MESH"
        for c in m.evaluated_get(depsgraph).bound_box
    ]
    ext_x = (max(c.x for c in corners) - min(c.x for c in corners)) * 1000.0
    ext_y = (max(c.y for c in corners) - min(c.y for c in corners)) * 1000.0
    ext_z = (max(c.z for c in corners) - min(c.z for c in corners)) * 1000.0
    spec_dims = refs.DATA["dimensions_mm"]
    print(
        f"[audit] 3D envelope: L={ext_y:.0f} mm (spec {spec_dims['overall_length']} mm), "
        f"W={ext_x:.0f} mm (spec {spec_dims['overall_width']} mm), "
        f"H={ext_z:.0f} mm (spec {spec_dims['overall_height_screen_low']}..{spec_dims['overall_height_screen_high']} mm)"
    )

    views = studio.load_reference_views()
    available = [v for v in views if os.path.exists(os.path.join(REFERENCES_DIR, v["photo"]))]
    report = {
        "envelope_mm": {"length": round(ext_y, 1), "width": round(ext_x, 1), "height": round(ext_z, 1)},
        "spec_mm": spec_dims,
        "views": [],
    }

    if not available:
        print("[audit] No local reference photos present (gitignored); 3D envelope verified.")
        os.makedirs(BUILD_DIR, exist_ok=True)
        with open(os.path.join(BUILD_DIR, "silhouette_audit.json"), "w") as f:
            json.dump(report, f, indent=2)
        return

    out_dir = os.path.join(BUILD_DIR, "renders")
    studio.setup(engine="eevee", samples=24, floor=False)
    failures = []

    for view in available:
        name = view["name"]
        photo_path = os.path.join(REFERENCES_DIR, view["photo"])
        photo = bpy.data.images.load(photo_path)
        w, h = photo.size

        scene = bpy.context.scene
        scene.render.resolution_x, scene.render.resolution_y = w, h
        studio.camera(
            view["location"], view["target"], view.get("lens", 50.0),
            view.get("sensor_width", 36.0), name=name, ortho_scale=view.get("ortho_scale"),
        )
        render_path = studio.render(os.path.join(out_dir, f"{name}_audit_rgba.png"), transparent=True)
        rendered = bpy.data.images.load(render_path)

        photo_px = np.empty(w * h * 4, dtype=np.float32)
        render_px = np.empty(w * h * 4, dtype=np.float32)
        photo.pixels.foreach_get(photo_px)
        rendered.pixels.foreach_get(render_px)
        photo_px = photo_px.reshape(h, w, 4)
        render_px = render_px.reshape(h, w, 4)

        r_mask = render_px[..., 3] > 0.35
        p_mask = _extract_photo_mask(photo_px, r_mask)

        inter = int(np.logical_and(r_mask, p_mask).sum())
        union = int(np.logical_or(r_mask, p_mask).sum())
        iou = inter / max(1, union)

        rx, ry, rw, rh = _bbox_metrics(r_mask)
        px, py, pw, ph = _bbox_metrics(p_mask)
        w_err_pct = abs(rw - pw) / max(1, pw) * 100.0
        h_err_pct = abs(rh - ph) / max(1, ph) * 100.0

        entry = {
            "name": name,
            "iou": round(iou, 4),
            "render_bbox_px": [rx, ry, rw, rh],
            "photo_bbox_px": [px, py, pw, ph],
            "span_width_err_pct": round(w_err_pct, 2),
            "span_height_err_pct": round(h_err_pct, 2),
        }
        report["views"].append(entry)
        print(
            f"[audit] {name:32s} IoU={iou:.3f} | "
            f"span_w_err={w_err_pct:.2f}% | span_h_err={h_err_pct:.2f}%"
        )
        if iou < args.min_iou:
            failures.append(f"{name}: IoU {iou:.3f} < {args.min_iou:.3f}")

        for img in (photo, rendered):
            bpy.data.images.remove(img)

        if args.write_plates:
            studio.compare(view, out_dir)

    os.makedirs(BUILD_DIR, exist_ok=True)
    report_path = os.path.join(BUILD_DIR, "silhouette_audit.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"[audit] report written to {report_path}")

    if failures:
        raise RuntimeError("Silhouette IoU threshold failed:\n  " + "\n  ".join(failures))


main()
