#!/usr/bin/env python3
"""Generate readmeimages/showcase.gif from the static screenshots in readmeimages/.

To swap or add screenshots later, replace/add the PNGs in readmeimages/,
update SLIDES below, and run:
    python3 readmeimages/build_showcase.py
"""

import os
from PIL import Image, ImageDraw, ImageFont

DIR = os.path.dirname(os.path.abspath(__file__))
OUT_GIF = os.path.join(DIR, "showcase.gif")

SLIDES = [
    {
        "file": "example1.png",
        "title": "Steam Game Detection",
        "caption": "Playing Bloons TD 6 with matched Discord game & cover art",
        "accent": (88, 101, 242),
    },
    {
        "file": "example4.png",
        "title": "RetroArch & Emulators",
        "caption": "Live RetroArch detection with automatic Libretro Thumbnails boxart",
        "accent": (102, 192, 244),
    },
    {
        "file": "example2.png",
        "title": "Store Art Fallback",
        "caption": "Niche titles fall back to Steam Store art (with real title override on pypresence 4.6+)",
        "accent": (138, 122, 255),
    },
    {
        "file": "example3.png",
        "title": "Local App Detection",
        "caption": "Tracking a locally running application outside of Steam",
        "accent": (67, 181, 129),
    },
]

W, H = 760, 355
STAGE_X1, STAGE_Y1, STAGE_X2, STAGE_Y2 = 28, 56, W - 28, H - 72
STAGE_W = STAGE_X2 - STAGE_X1
STAGE_H = STAGE_Y2 - STAGE_Y1

FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_REG_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def fit_screenshot(path, max_w, max_h):
    im = Image.open(path).convert("RGBA")
    scale = min(max_w / im.width, max_h / im.height, 1.35)
    new_w = max(1, int(im.width * scale))
    new_h = max(1, int(im.height * scale))
    im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)

    mask = Image.new("L", (new_w, new_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, new_w - 1, new_h - 1], radius=12, fill=255)
    out = Image.new("RGBA", (new_w, new_h), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def render_slide(idx, f_title, f_meta, f_cap):
    slide = SLIDES[idx]
    accent = slide["accent"]
    total = len(SLIDES)

    img = Image.new("RGBA", (W, H), (13, 17, 23, 255))
    draw = ImageDraw.Draw(img)

    # Outer card
    draw.rounded_rectangle([8, 8, W - 9, H - 9], radius=16, fill=(20, 24, 33, 255), outline=(44, 50, 66, 255), width=1)

    # Top header bar: accent dot + title + slide counter
    draw.ellipse([28, 25, 38, 35], fill=accent)
    draw.text((48, 20), slide["title"], font=f_title, fill=(242, 244, 248))

    counter = f"{idx + 1} / {total}"
    cb = draw.textbbox((0, 0), counter, font=f_meta)
    cw = cb[2] - cb[0]
    draw.text((W - 28 - cw, 22), counter, font=f_meta, fill=(140, 148, 165))

    # Inner dark stage box
    draw.rounded_rectangle(
        [STAGE_X1, STAGE_Y1, STAGE_X2, STAGE_Y2],
        radius=12,
        fill=(14, 16, 22, 255),
        outline=(38, 43, 56, 255),
        width=1,
    )

    shot = fit_screenshot(os.path.join(DIR, slide["file"]), STAGE_W - 32, STAGE_H - 24)
    sx = STAGE_X1 + (STAGE_W - shot.width) // 2
    sy = STAGE_Y1 + (STAGE_H - shot.height) // 2
    img.alpha_composite(shot, (sx, sy))

    # Caption centered below stage
    cap = slide["caption"]
    cap_b = draw.textbbox((0, 0), cap, font=f_cap)
    cap_w = cap_b[2] - cap_b[0]
    draw.text(((W - cap_w) // 2, STAGE_Y2 + 12), cap, font=f_cap, fill=(190, 198, 212))

    # Carousel indicator dots
    dot_r = 4
    dot_gap = 18
    total_dots_w = (total - 1) * dot_gap
    start_x = (W - total_dots_w) // 2
    dot_y = H - 24
    for i in range(total):
        cx = start_x + i * dot_gap
        if i == idx:
            draw.rounded_rectangle([cx - 10, dot_y - dot_r, cx + 10, dot_y + dot_r], radius=4, fill=accent)
        else:
            draw.ellipse([cx - dot_r, dot_y - dot_r, cx + dot_r, dot_y + dot_r], fill=(70, 77, 94))

    return img.convert("RGB")


def main():
    f_title = load_font(FONT_BOLD_CANDIDATES, 16)
    f_meta = load_font(FONT_BOLD_CANDIDATES, 13)
    f_cap = load_font(FONT_REG_CANDIDATES, 13)

    slide_imgs = [render_slide(i, f_title, f_meta, f_cap) for i in range(len(SLIDES))]

    frames = []
    durations = []
    for i in range(len(slide_imgs)):
        nxt = (i + 1) % len(slide_imgs)
        frames.append(slide_imgs[i])
        durations.append(2800)

        for step in range(1, 5):
            frames.append(Image.blend(slide_imgs[i], slide_imgs[nxt], step / 5.0))
            durations.append(60)

    pal_frames = [
        f.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
        for f in frames
    ]
    pal_frames[0].save(
        OUT_GIF,
        save_all=True,
        append_images=pal_frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print(f"Generated {OUT_GIF} ({len(frames)} frames, {os.path.getsize(OUT_GIF) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
