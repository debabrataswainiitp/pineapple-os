"""Generate crisp PNG icons and wallpapers for Pineapple OS using Pillow."""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
BRANDING_DIR = ROOT / "assets" / "branding"
WALLPAPER_DIR = ROOT / "assets" / "wallpapers"

NVIDIA_GREEN = (118, 185, 0)      # #76B900
NVIDIA_LIGHT = (166, 240, 34)     # #A6F022
NVIDIA_DARK = (68, 114, 0)        # #447200


def draw_pineapple_logo(size: int = 512) -> Image.Image:
    """Render an anti-aliased NVIDIA-green Pineapple OS logo."""
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    cx = s // 2

    def pt(nx: float, ny: float) -> tuple[float, float]:
        return (nx / 512.0 * s, ny / 512.0 * s)

    # Crown leaves (geometric macOS-clean style)
    leaves = [
        # Center leaf
        [pt(256, 42), pt(274, 108), pt(256, 168), pt(238, 108)],
        # Left inner leaf
        [pt(186, 70), pt(226, 112), pt(244, 170), pt(200, 136)],
        # Right inner leaf
        [pt(326, 70), pt(312, 136), pt(268, 170), pt(286, 112)],
        # Left outer leaf
        [pt(140, 122), pt(194, 138), pt(232, 178), pt(174, 168)],
        # Right outer leaf
        [pt(372, 122), pt(338, 168), pt(280, 178), pt(318, 138)],
    ]
    for leaf in leaves:
        draw.polygon(leaf, fill=(*NVIDIA_LIGHT, 255))

    # Body rounded oval via vertical gradient mask
    body_mask = Image.new("L", (s, s), 0)
    mask_draw = ImageDraw.Draw(body_mask)
    bbox = [pt(132, 178)[0], pt(178, 178)[1], pt(380, 468)[0], pt(380, 468)[1]]
    mask_draw.rounded_rectangle(bbox, radius=int(124 / 512.0 * s), fill=255)

    grad = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(grad)
    y0, y1 = int(bbox[1]), int(bbox[3])
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(1, (y1 - y0))
        r = int(NVIDIA_LIGHT[0] * (1 - t) + NVIDIA_DARK[0] * t)
        g = int(NVIDIA_LIGHT[1] * (1 - t) + NVIDIA_DARK[1] * t)
        b = int(NVIDIA_LIGHT[2] * (1 - t) + NVIDIA_DARK[2] * t)
        g_draw.line([(0, y), (s, y)], fill=(r, g, b, 255))

    body = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    body.paste(grad, (0, 0), body_mask)

    # Subtle diagonal diamond facet lines inside body
    facets = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(facets)
    stroke_w = max(2, int(5.5 / 512.0 * s))
    lines = [
        (pt(172, 224), pt(340, 392)),
        (pt(212, 188), pt(372, 348)),
        (pt(142, 280), pt(296, 434)),
        (pt(340, 224), pt(172, 392)),
        (pt(300, 188), pt(140, 348)),
        (pt(370, 280), pt(216, 434)),
    ]
    for p1, p2 in lines:
        f_draw.line([p1, p2], fill=(14, 22, 12, 72), width=stroke_w)

    facets_clipped = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    facets_clipped.paste(facets, (0, 0), body_mask)

    img = Image.alpha_composite(img, body)
    img = Image.alpha_composite(img, facets_clipped)

    # Soft specular highlight on top-left curve
    hl = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    hl_draw = ImageDraw.Draw(hl)
    hl_draw.arc(
        [pt(158, 194)[0], pt(194, 194)[1], pt(354, 410)[0], pt(354, 410)[1]],
        start=185,
        end=260,
        fill=(220, 255, 145, 115),
        width=max(2, int(8 / 512.0 * s)),
    )
    img = Image.alpha_composite(img, hl)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_wallpaper(width: int, height: int, dark: bool = True) -> Image.Image:
    """Generate a sleek macOS-inspired abstract gradient wallpaper with NVIDIA green glow."""
    # Build at half-res and upscale smoothly for fast, silky gradients
    w, h = width // 2, height // 2
    img = Image.new("RGB", (w, h), (10, 14, 11) if dark else (238, 244, 236))
    draw = ImageDraw.Draw(img)

    # Vertical base gradient
    for y in range(h):
        t = y / max(1, h - 1)
        if dark:
            r = int(8 + 10 * t)
            g = int(14 + 22 * math.sin(t * math.pi * 0.7))
            b = int(10 + 14 * (1 - t))
        else:
            r = int(236 - 18 * t)
            g = int(246 - 10 * t)
            b = int(234 - 22 * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Glowing organic ribbons (macOS Sonoma/Sequoia feel in NVIDIA Green)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    if dark:
        od.ellipse([int(w * 0.12), int(h * 0.15), int(w * 0.65), int(h * 0.85)], fill=(118, 185, 0, 95))
        od.ellipse([int(w * 0.35), int(h * 0.08), int(w * 0.88), int(h * 0.78)], fill=(38, 120, 48, 85))
        od.ellipse([int(w * 0.25), int(h * 0.32), int(w * 0.78), int(h * 0.96)], fill=(166, 240, 34, 55))
    else:
        od.ellipse([int(w * 0.15), int(h * 0.12), int(w * 0.68), int(h * 0.88)], fill=(118, 185, 0, 65))
        od.ellipse([int(w * 0.38), int(h * 0.15), int(w * 0.90), int(h * 0.82)], fill=(166, 240, 34, 55))

    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=110))
    composed = Image.alpha_composite(img.convert("RGBA"), overlay)

    # Subtle centered watermark logo
    logo = draw_pineapple_logo(220)
    r, g, b, a = logo.split()
    a = a.point(lambda p: int(p * (0.14 if dark else 0.18)))
    logo_subtle = Image.merge("RGBA", (r, g, b, a))
    composed.paste(logo_subtle, ((w - 220) // 2, (h - 220) // 2), logo_subtle)

    return composed.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)


def main() -> None:
    BRANDING_DIR.mkdir(parents=True, exist_ok=True)
    WALLPAPER_DIR.mkdir(parents=True, exist_ok=True)

    master = draw_pineapple_logo(512)
    for sz in (512, 256, 128, 64, 32, 16):
        out = master.resize((sz, sz), Image.Resampling.LANCZOS)
        out.save(BRANDING_DIR / f"pineapple-logo-{sz}.png")
    master.save(BRANDING_DIR / "pineapple-logo.png")

    generate_wallpaper(2560, 1440, dark=True).save(WALLPAPER_DIR / "pineapple-dark.png", optimize=True)
    generate_wallpaper(2560, 1440, dark=False).save(WALLPAPER_DIR / "pineapple-light.png", optimize=True)

    # Generate distinct icon for Windows App Runner (.exe / .msi)
    exe_icon = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    ed = ImageDraw.Draw(exe_icon)
    # Dark rounded macOS-style squircle app tile
    ed.rounded_rectangle([16, 16, 240, 240], radius=54, fill=(18, 28, 22, 255), outline=(118, 185, 0, 220), width=5)
    # Four Windows-style panes in NVIDIA green / sky tint
    pane_coords = [
        (58, 58, 120, 120, (118, 185, 0, 255)),
        (134, 58, 198, 120, (166, 240, 34, 255)),
        (58, 134, 120, 198, (92, 160, 255, 255)),
        (134, 134, 198, 198, (118, 185, 0, 255)),
    ]
    for x0, y0, x1, y1, col in pane_coords:
        ed.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=col)
    # Small Pineapple badge overlay at bottom-right
    mini = master.resize((84, 84), Image.Resampling.LANCZOS)
    exe_icon.paste(mini, (158, 158), mini)
    exe_icon.save(BRANDING_DIR / "pineapple-exe-icon.png")

    print("Generated Pineapple OS logos, EXE runner icon, and wallpapers.")


if __name__ == "__main__":
    main()
