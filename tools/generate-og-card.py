"""Generate the 1200x630 OpenGraph / Social technical preview card (web/public/og-preview.png).

Composites the transparent-background Blender 3D render of KV650 onto a high-contrast ISO drafting
sheet with millimetre blueprint grid, dimension callout lines, and engineering capability badges.
"""

import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDER_RGBA = os.path.join(ROOT, "build", "renders", "three_quarter_front_right_2027_audit_rgba.png")
OUT_PATH = os.path.join(ROOT, "web", "public", "og-preview.png")

W, H = 1200, 630


def load_font(size, bold=False, mono=False):
    candidates = []
    if mono:
        candidates = [
            "/System/Library/Fonts/SFNSMono.ttf",
            "/System/Library/Fonts/Menlo.ttc",
            "/Library/Fonts/Courier New Bold.ttf" if bold else "/Library/Fonts/Courier New.ttf",
        ]
    elif bold:
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/SFNS.ttf",
        ]
    else:
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/SFNS.ttf",
        ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def main():
    canvas = Image.new("RGBA", (W, H), (17, 21, 26, 255))
    draw = ImageDraw.Draw(canvas)

    # Subtle radial glow behind right-side 3D model stage
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    for r in range(380, 20, -12):
        alpha = int(34 * (1 - r / 380) ** 1.6)
        gdraw.ellipse((835 - r, 325 - r, 835 + r, 325 + r), fill=(63, 191, 111, alpha))
    canvas = Image.alpha_composite(canvas, glow)
    draw = ImageDraw.Draw(canvas)

    # Technical ISO blueprint grid (minor 24 px, major 120 px)
    for x in range(0, W, 24):
        col = (44, 54, 66, 95) if x % 120 == 0 else (31, 38, 46, 70)
        draw.line([(x, 0), (x, H)], fill=col, width=1)
    for y in range(0, H, 24):
        col = (44, 54, 66, 95) if y % 120 == 0 else (31, 38, 46, 70)
        draw.line([(0, y), (W, y)], fill=col, width=1)

    # Outer ISO drawing border & corner registration ticks
    border_c = (72, 168, 108, 185)
    draw.rectangle((18, 18, W - 19, H - 19), outline=(56, 68, 82, 220), width=2)
    for cx, cy, sx, sy in ((18, 18, 1, 1), (W - 19, 18, -1, 1), (18, H - 19, 1, -1), (W - 19, H - 19, -1, -1)):
        draw.line([(cx, cy), (cx + sx * 26, cy)], fill=border_c, width=3)
        draw.line([(cx, cy), (cx, cy + sy * 26)], fill=border_c, width=3)

    # Composite transparent 3D KV650 render on the right half
    if os.path.exists(RENDER_RGBA):
        bike = Image.open(RENDER_RGBA).convert("RGBA")
        alpha = bike.getchannel("A")
        bbox = alpha.point(lambda p: 255 if p > 12 else 0).getbbox()
        if bbox:
            bike = bike.crop(bbox)
        target_h = 520
        scale = target_h / bike.height
        target_w = int(bike.width * scale)
        if target_w > 640:
            target_w = 640
            target_h = int(bike.height * (640 / bike.width))
        bike = bike.resize((target_w, target_h), Image.Resampling.LANCZOS)
        bx = W - target_w - 42
        by = (H - target_h) // 2 + 6

        # Dimension wheelbase bar under the tyres
        y_dim = by + target_h + 12
        if y_dim < H - 36:
            x0, x1 = bx + int(target_w * 0.13), bx + int(target_w * 0.88)
            draw.line([(x0, y_dim - 7), (x0, y_dim + 7)], fill=border_c, width=2)
            draw.line([(x1, y_dim - 7), (x1, y_dim + 7)], fill=border_c, width=2)
            draw.line([(x0, y_dim), (x1, y_dim)], fill=border_c, width=1)
            f_dim = load_font(13, mono=True)
            lbl = "WB 1415.0 mm · 83.0 × 60.0 mm DOHC · 100× ISO METRIC"
            tw = draw.textlength(lbl, font=f_dim)
            mx = (x0 + x1) / 2
            draw.rectangle((mx - tw / 2 - 8, y_dim - 9, mx + tw / 2 + 8, y_dim + 9), fill=(17, 21, 26, 255))
            draw.text((mx - tw / 2, y_dim - 7), lbl, font=f_dim, fill=(138, 224, 168, 255))

        canvas.alpha_composite(bike, (bx, by))
        draw = ImageDraw.Draw(canvas)

    # Left technical title block & specification stack
    f_kicker = load_font(14, bold=True, mono=True)
    f_h1 = load_font(66, bold=True)
    f_sub = load_font(23, bold=True)
    f_body = load_font(17, bold=False)
    f_pill = load_font(14, bold=True, mono=True)
    f_foot = load_font(13, mono=True)

    lx = 52
    draw.rounded_rectangle((lx, 54, lx + 306, 84), radius=6, fill=(31, 61, 44, 240), outline=(76, 186, 118, 220))
    draw.text((lx + 14, 61), "OPEN-SOURCE 3D CAD & CAE · v1.0", font=f_kicker, fill=(132, 232, 166, 255))

    draw.text((lx, 102), "KV650", font=f_h1, fill=(244, 247, 250, 255))
    draw.text((lx, 182), "100× Screw-Level 3D Mechanical CAD", font=f_sub, fill=(95, 207, 136, 255))
    draw.text((lx, 213), "KLE650 649 cc Parallel-Twin Workstation", font=f_sub, fill=(216, 223, 230, 255))

    bullets = [
        "• 1,242 BOM items · 94 assemblies · 535+ helical fasteners",
        "• WebGL2 ISO 128 stencil cross-sections & tapped V-threads",
        "• Live WebGL CAE Thermal (°C) & von Mises Stress (MPa)",
        "• Feature-snapping Vernier caliper, procedures & blueprints",
    ]
    by_txt = 266
    for line in bullets:
        draw.text((lx, by_txt), line, font=f_body, fill=(172, 182, 194, 255))
        by_txt += 31

    # Metric pills
    pills = [
        ("1,242 PARTS", "0 glTF ERRORS"),
        ("1× → 100×", "FOV 2750 → 27 mm"),
        ("30 → 780 °C", "0 → 360 MPa CAE"),
    ]
    px = lx
    py = 418
    for top_t, bot_t in pills:
        pw = 166
        draw.rounded_rectangle((px, py, px + pw, py + 66), radius=8, fill=(24, 30, 37, 245), outline=(62, 75, 90, 230))
        draw.text((px + 13, py + 12), top_t, font=f_pill, fill=(95, 207, 136, 255))
        draw.text((px + 13, py + 37), bot_t, font=f_foot, fill=(164, 174, 186, 255))
        px += pw + 12

    # Footer URL & ISO title bar
    draw.line([(lx, 546), (575, 546)], fill=(54, 66, 80, 220), width=1)
    draw.text((lx, 562), "singhaditya21.github.io/KV650  ·  Blender bpy + Three.js WebGL2", font=f_foot, fill=(142, 154, 168, 255))

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    out_rgb = canvas.convert("RGB")
    out_rgb.save(OUT_PATH, format="PNG", optimize=True)
    print(f"[og-card] wrote {OUT_PATH} ({out_rgb.size[0]}x{out_rgb.size[1]}, {os.path.getsize(OUT_PATH) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
