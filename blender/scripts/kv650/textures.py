"""Procedural textures generated with numpy and saved as images.

glTF only carries image textures, so surface detail is computed here as
height fields and converted to tangent-space normal maps (OpenGL convention,
as glTF and Blender expect). Everything is seeded, so builds are repeatable,
and every texture tiles.
"""

import os

import bpy
import numpy as np

from . import BUILD_DIR

TEX_DIR = os.path.join(BUILD_DIR, "textures")
_cache = {}


def _blur(a, sx, sy=None):
    """Tileable Gaussian blur via FFT (sigmas in pixels)."""
    sy = sx if sy is None else sy
    h, w = a.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    kernel = np.exp(-2 * (np.pi ** 2) * ((fx * sx) ** 2 + (fy * sy) ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * kernel))


def _norm01(a):
    a = a - a.min()
    return a / (a.max() + 1e-9)


def noise(h, w, sigma, seed, sy=None):
    rng = np.random.default_rng(seed)
    return _norm01(_blur(rng.standard_normal((h, w)), sigma, sy))


def normal_from_height(height, strength):
    """Height field (rows = v upwards) -> RGB normal map in 0-1, tileable."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    n = np.dstack([-gx * strength, -gy * strength, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def _save(name, rgb):
    """Write an RGB array (rows from the bottom) as a PNG and return the Blender image."""
    os.makedirs(TEX_DIR, exist_ok=True)
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = rgb
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(TEX_DIR, f"{name}.png")
    img.file_format = "PNG"
    img.save()
    img.colorspace_settings.name = "Non-Color"
    return img


def lcd_grid():
    """Display panel: a 4 x 4 pixel cell with a darker gap row and column, tiled across the
    screen so it reads as an LCD's pixel grid up close. Also gives the panel a real texture,
    so the optimiser keeps the UVs the web app draws its dashboard with."""
    if "lcd_grid" not in _cache:
        cell = np.full((4, 4, 3), np.array([6, 8, 10]) / 255.0)
        cell[0, :, :] = np.array([2, 3, 4]) / 255.0
        cell[:, 0, :] = np.array([2, 3, 4]) / 255.0
        img = _save("kv650_lcd_grid", cell)
        img.colorspace_settings.name = "sRGB"
        _cache["lcd_grid"] = img
    return _cache["lcd_grid"]


def image(name):
    """Return (building once) the named normal map."""
    if name not in _cache:
        builder = _BUILDERS[name]
        _cache[name] = _save(f"kv650_{name}_normal", builder())
    return _cache[name]


# ---------------------------------------------------------------- builders

_SIDEWALL_GLYPHS = {
    "0": [((0.15, 0.08), (0.85, 0.08)), ((0.85, 0.08), (0.85, 0.92)),
          ((0.85, 0.92), (0.15, 0.92)), ((0.15, 0.92), (0.15, 0.08))],
    "1": [((0.28, 0.76), (0.55, 0.94)), ((0.55, 0.94), (0.55, 0.06)), ((0.25, 0.06), (0.82, 0.06))],
    "2": [((0.15, 0.78), (0.35, 0.94)), ((0.35, 0.94), (0.78, 0.94)), ((0.78, 0.94), (0.86, 0.72)),
          ((0.86, 0.72), (0.14, 0.08)), ((0.14, 0.08), (0.88, 0.08))],
    "5": [((0.84, 0.92), (0.18, 0.92)), ((0.18, 0.92), (0.16, 0.54)), ((0.16, 0.54), (0.82, 0.50)),
          ((0.82, 0.50), (0.82, 0.10)), ((0.82, 0.10), (0.16, 0.08))],
    "6": [((0.78, 0.92), (0.22, 0.92)), ((0.22, 0.92), (0.14, 0.10)), ((0.14, 0.10), (0.84, 0.10)),
          ((0.84, 0.10), (0.84, 0.50)), ((0.84, 0.50), (0.16, 0.50))],
    "7": [((0.14, 0.92), (0.86, 0.92)), ((0.86, 0.92), (0.38, 0.06))],
    "8": [((0.18, 0.52), (0.18, 0.92)), ((0.18, 0.92), (0.82, 0.92)), ((0.82, 0.92), (0.82, 0.52)),
          ((0.18, 0.52), (0.82, 0.52)), ((0.14, 0.52), (0.14, 0.08)), ((0.14, 0.08), (0.86, 0.08)),
          ((0.86, 0.08), (0.86, 0.52))],
    "9": [((0.84, 0.50), (0.16, 0.50)), ((0.16, 0.50), (0.16, 0.92)), ((0.16, 0.92), (0.84, 0.92)),
          ((0.84, 0.92), (0.84, 0.08)), ((0.84, 0.08), (0.22, 0.08))],
    "A": [((0.12, 0.06), (0.50, 0.94)), ((0.50, 0.94), (0.88, 0.06)), ((0.26, 0.38), (0.74, 0.38))],
    "B": [((0.16, 0.08), (0.16, 0.92)), ((0.16, 0.92), (0.76, 0.92)), ((0.76, 0.92), (0.76, 0.52)),
          ((0.76, 0.52), (0.16, 0.52)), ((0.76, 0.52), (0.84, 0.46)), ((0.84, 0.46), (0.84, 0.08)),
          ((0.84, 0.08), (0.16, 0.08))],
    "C": [((0.84, 0.84), (0.22, 0.92)), ((0.22, 0.92), (0.14, 0.50)), ((0.14, 0.50), (0.22, 0.08)),
          ((0.22, 0.08), (0.84, 0.16))],
    "D": [((0.16, 0.08), (0.16, 0.92)), ((0.16, 0.92), (0.68, 0.92)), ((0.68, 0.92), (0.86, 0.68)),
          ((0.86, 0.68), (0.86, 0.32)), ((0.86, 0.32), (0.68, 0.08)), ((0.68, 0.08), (0.16, 0.08))],
    "E": [((0.84, 0.92), (0.16, 0.92)), ((0.16, 0.92), (0.16, 0.08)), ((0.16, 0.08), (0.84, 0.08)),
          ((0.16, 0.52), (0.72, 0.52))],
    "I": [((0.50, 0.08), (0.50, 0.92)), ((0.26, 0.92), (0.74, 0.92)), ((0.26, 0.08), (0.74, 0.08))],
    "L": [((0.18, 0.92), (0.18, 0.08)), ((0.18, 0.08), (0.84, 0.08))],
    "M": [((0.12, 0.06), (0.12, 0.94)), ((0.12, 0.94), (0.50, 0.38)), ((0.50, 0.38), (0.88, 0.94)),
          ((0.88, 0.94), (0.88, 0.06))],
    "O": [((0.16, 0.10), (0.84, 0.10)), ((0.84, 0.10), (0.84, 0.90)), ((0.84, 0.90), (0.16, 0.90)),
          ((0.16, 0.90), (0.16, 0.10))],
    "P": [((0.16, 0.06), (0.16, 0.92)), ((0.16, 0.92), (0.82, 0.92)), ((0.82, 0.92), (0.82, 0.52)),
          ((0.82, 0.52), (0.16, 0.52))],
    "R": [((0.16, 0.06), (0.16, 0.92)), ((0.16, 0.92), (0.80, 0.92)), ((0.80, 0.92), (0.80, 0.54)),
          ((0.80, 0.54), (0.16, 0.54)), ((0.52, 0.54), (0.86, 0.06))],
    "S": [((0.82, 0.88), (0.20, 0.92)), ((0.20, 0.92), (0.16, 0.54)), ((0.16, 0.54), (0.84, 0.46)),
          ((0.84, 0.46), (0.80, 0.08)), ((0.80, 0.08), (0.16, 0.12))],
    "T": [((0.10, 0.92), (0.90, 0.92)), ((0.50, 0.92), (0.50, 0.06))],
    "U": [((0.16, 0.94), (0.16, 0.10)), ((0.16, 0.10), (0.84, 0.10)), ((0.84, 0.10), (0.84, 0.94))],
    "W": [((0.10, 0.94), (0.28, 0.06)), ((0.28, 0.06), (0.50, 0.56)), ((0.50, 0.56), (0.72, 0.06)),
          ((0.72, 0.06), (0.90, 0.94))],
    "X": [((0.14, 0.06), (0.86, 0.94)), ((0.14, 0.94), (0.86, 0.06))],
    "Z": [((0.14, 0.92), (0.86, 0.92)), ((0.86, 0.92), (0.14, 0.08)), ((0.14, 0.08), (0.86, 0.08))],
    "/": [((0.18, 0.06), (0.82, 0.94))],
    "(": [((0.68, 0.94), (0.34, 0.66)), ((0.34, 0.66), (0.34, 0.34)), ((0.34, 0.34), (0.68, 0.06))],
    ")": [((0.32, 0.94), (0.66, 0.66)), ((0.66, 0.66), (0.66, 0.34)), ((0.66, 0.34), (0.32, 0.06))],
    "-": [((0.20, 0.50), (0.80, 0.50))],
}


def _stamp_sidewall_text(mask, text, u_center, v_center, char_u, char_v, stroke_px=1.6,
                         flip_u=False, flip_v=False):
    """Rasterize crisp vulcanized stroke text onto a (h, w) height mask around (u_center, v_center)."""
    h, w = mask.shape
    adv = char_u * 1.24
    span_u = len(text) * adv
    su = -1.0 if flip_u else 1.0
    sv = -1.0 if flip_v else 1.0
    u_start = u_center - 0.5 * su * span_u

    for idx, ch in enumerate(text):
        strokes = _SIDEWALL_GLYPHS.get(ch)
        if not strokes:
            continue
        cu0 = u_start + su * idx * adv
        cv0 = v_center - 0.5 * sv * char_v
        for (gx0, gy0), (gx1, gy1) in strokes:
            px0 = ((cu0 + su * gx0 * char_u) % 1.0) * w
            px1 = ((cu0 + su * gx1 * char_u) % 1.0) * w
            if abs(px1 - px0) > 0.5 * w:
                continue
            py0 = (cv0 + sv * gy0 * char_v) * h
            py1 = (cv0 + sv * gy1 * char_v) * h
            x_lo = max(0, int(min(px0, px1) - stroke_px - 2))
            x_hi = min(w - 1, int(max(px0, px1) + stroke_px + 2))
            y_lo = max(0, int(min(py0, py1) - stroke_px - 2))
            y_hi = min(h - 1, int(max(py0, py1) + stroke_px + 2))
            if x_hi <= x_lo or y_hi <= y_lo:
                continue
            yy, xx = np.mgrid[y_lo:y_hi + 1, x_lo:x_hi + 1]
            dx, dy = px1 - px0, py1 - py0
            l2 = dx * dx + dy * dy + 1e-9
            t = np.clip(((xx - px0) * dx + (yy - py0) * dy) / l2, 0.0, 1.0)
            dist = np.hypot(xx - (px0 + t * dx), yy - (py0 + t * dy))
            val = np.clip(1.25 - dist / stroke_px, 0.0, 1.0)
            sub = mask[y_lo:y_hi + 1, x_lo:x_hi + 1]
            np.maximum(sub, val, out=sub)


def _tread_with_spec(spec_str):
    """Tyre tread + vulcanized 100x sidewall specification bands (toroidal UV layout)."""
    w, h = 2048, 512
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    pitches = 24
    height = np.ones((h, w))
    p = U * pitches
    for side, v0, v1, phase in ((1, 0.53, 0.74, 0.0), (-1, 0.26, 0.47, 0.5)):
        t = (V - v0) / (v1 - v0) if side > 0 else (v1 - V) / (v1 - v0)
        inside = (t >= 0) & (t <= 1)
        centre = phase + 0.30 * t + 0.18 * t ** 2
        du = ((p - centre) + 0.5) % 1.0 - 0.5
        width = 0.045 * (1 - 0.6 * t)
        taper = np.clip(np.minimum(t, 1 - t) / 0.12, 0, 1)
        groove = np.clip((width - np.abs(du)) / 0.012, 0, 1) * taper * inside
        height -= groove
    height = _blur(np.clip(height, 0, 1), 1.2)

    # Vulcanized raised sidewall spec ridges & stamped markings on both right (v~0.185) & left (v~0.815) sidewalls.
    letters = np.zeros((h, w))
    for v_band, flip in ((0.185, False), (0.815, True)):
        # Subtle twin circumferential mold-parting ribs framing the sidewall lettering band.
        for v_rib in (v_band - 0.038, v_band + 0.038):
            height += 0.10 * np.exp(-((V - v_rib) / 0.0028) ** 2)
        _stamp_sidewall_text(letters, spec_str, 0.25, v_band, 0.0082, 0.046,
                             stroke_px=1.65, flip_u=flip, flip_v=flip)
        _stamp_sidewall_text(letters, "SPORTMAX ROADSMART", 0.75, v_band, 0.0078, 0.042,
                             stroke_px=1.55, flip_u=flip, flip_v=flip)
        _stamp_sidewall_text(letters, "TUBELESS RADIAL", 0.50, v_band, 0.0068, 0.036,
                             stroke_px=1.40, flip_u=flip, flip_v=flip)
        _stamp_sidewall_text(letters, "DOT K650", 0.04, v_band, 0.0068, 0.036,
                             stroke_px=1.40, flip_u=flip, flip_v=flip)
    height += _blur(letters, 0.45) * 0.28

    side = ((V > 0.10) & (V < 0.24)) | ((V > 0.76) & (V < 0.90))
    height += side * noise(h, w, 1.5, 11) * 0.07
    return normal_from_height(height, 6.0)


def _tread():
    return _tread_with_spec("120/70ZR17 M/C (58W)")


def _tread_rear():
    return _tread_with_spec("160/60ZR17 M/C (69W)")


def _turned():
    """Brake disc: concentric turning marks plus faint random scratches (planar UV)."""
    n = 1024
    c = (np.arange(n) + 0.5) / n - 0.5
    X, Y = np.meshgrid(c, c)
    r = np.sqrt(X ** 2 + Y ** 2)
    height = 0.5 + 0.5 * np.sin(r * 2 * np.pi * 260) * 0.35
    height += noise(n, n, 0.8, 21) * 0.25
    return normal_from_height(height, 1.6)


def _fins():
    """Radiator: fine horizontal fins (64 per tile)."""
    n = 512
    v = (np.arange(n) + 0.5) / n
    height = np.tile((0.5 + 0.5 * np.cos(2 * np.pi * v * 64))[:, None], (1, n))
    height += noise(n, n, 1.0, 31) * 0.1
    return normal_from_height(height, 4.0)


def _cast():
    """Sand-cast engine covers: soft, uneven grain."""
    n = 1024
    height = noise(n, n, 2.5, 41) * 0.7 + noise(n, n, 0.8, 42) * 0.3
    return normal_from_height(height, 5.0)


def _plastic():
    """Textured black plastic: fine stipple."""
    n = 512
    height = noise(n, n, 1.0, 51)
    return normal_from_height(height, 4.0)


def _vinyl():
    """Seat vinyl: leather-like grain of soft cells."""
    n = 1024
    cells = noise(n, n, 4.0, 61)
    height = np.abs(cells - 0.5) * 2
    height = 1 - height ** 0.5 + noise(n, n, 1.0, 62) * 0.2
    return normal_from_height(height, 3.0)


def _flake():
    """Metallic paint flake under the clear coat: sparse, sharp micro facets."""
    n = 512
    rng = np.random.default_rng(71)
    height = rng.random((n, n))
    height = _blur(height, 0.6)
    return normal_from_height(height, 9.0)


def _brushed():
    """Brushed steel: long scratches along u."""
    w, h = 1024, 512
    height = noise(h, w, 30.0, 81, sy=0.7) * 0.7 + noise(h, w, 6.0, 82, sy=0.5) * 0.3
    return normal_from_height(height, 3.0)


_BUILDERS = {
    "tread": _tread, "tread_rear": _tread_rear, "turned": _turned, "fins": _fins, "cast": _cast,
    "plastic": _plastic, "vinyl": _vinyl, "flake": _flake, "brushed": _brushed,
}
