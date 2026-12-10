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

def _tread():
    """Tyre tread: swept grooves alternating left and right of the centre.

    u runs round the tyre (24 pitches), v across it (0 and 1 at the beads).
    The crown centre stays unbroken; shoulders and sidewalls stay smooth.
    """
    w, h = 2048, 512
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    U, V = np.meshgrid(u, v)
    pitches = 24
    height = np.ones((h, w))
    p = U * pitches
    for side, v0, v1, phase in ((1, 0.53, 0.84, 0.0), (-1, 0.16, 0.47, 0.5)):
        t = (V - v0) / (v1 - v0) if side > 0 else (v1 - V) / (v1 - v0)
        inside = (t >= 0) & (t <= 1)
        centre = phase + 0.30 * t + 0.18 * t ** 2           # groove sweeps round as it runs outwards
        du = ((p - centre) + 0.5) % 1.0 - 0.5
        width = 0.045 * (1 - 0.6 * t)                        # tapers towards the shoulder
        taper = np.clip(np.minimum(t, 1 - t) / 0.12, 0, 1)
        groove = np.clip((width - np.abs(du)) / 0.012, 0, 1) * taper * inside
        height -= groove
    height = _blur(np.clip(height, 0, 1), 1.2)
    # Fine moulding texture on the sidewalls.
    side = (V < 0.10) | (V > 0.90)
    height += side * noise(h, w, 1.5, 11) * 0.15
    return normal_from_height(height, 6.0)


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
    "tread": _tread, "turned": _turned, "fins": _fins, "cast": _cast,
    "plastic": _plastic, "vinyl": _vinyl, "flake": _flake, "brushed": _brushed,
}
