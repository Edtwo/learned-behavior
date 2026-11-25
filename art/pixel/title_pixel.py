"""The title scene in pixel art (2026-11-25): 180 x 320 pixels, one per page unit (the phone page).

    python art/pixel/title_pixel.py   -> title_bg.png, title_wolf.png, title_fg.png, title_preview.png

Red, seen from behind, sits on a rock ledge looking down a moonlit valley; the path winds to Grandmother's cottage,
one window lit. On the far side the forest rises into Greymaw's head, as big as a hill. Layers, so the web page can
move them a little (parallax) and open the Wolf's eyes: bg (sky, moon, valley, cottage), wolf (the head in the trees,
eyes drawn live in JS), fg (the ledge, Red, the near branches). Original art, from the shared palette.
"""
from __future__ import annotations

import math
import random

from PIL import Image

from pix import HERE, PAL
from world_pixel import RPix

W, H = 180, 320


def background() -> RPix:
    p = RPix(W, H)
    p.dither(0, 0, W - 1, 230, "night_0", "night_1", lambda y: min(1, y / 210))
    r = random.Random(3)
    for _ in range(110):                                                        # stars (a few twinkle in JS)
        x, y = r.randrange(W), r.randrange(190)
        p.set(x, y, "light_1" if r.random() < 0.8 else "light_0")
    mx, my, mr = 90, 128, 46                                                    # the big moon, behind his head
    p.ell(mx, my, mr + 4, mr + 4, "night_1")
    p.ell(mx, my, mr, mr, lambda x, y, nx, ny: "light_1" if nx + ny > 0.95 else ("wolf_2" if (int(x) * 7 + int(y) * 3) % 23 == 0 else "light_0"))
    for (cx, cy, cr) in ((-20, -24, 7), (18, -30, 5), (-30, 4, 4), (26, 14, 6)):
        p.ell(mx + cx, my + cy, cr, cr, "light_1")
    for x in range(W):                                                          # far hills
        h1 = 206 + int(6 * math.sin(x / 19) + 4 * math.sin(x / 7 + 1))
        p.rect(x, h1, x, 240, "night_1")
        h2 = 222 + int(5 * math.sin(x / 13 + 2) + 2 * math.sin(x / 5))
        p.rect(x, h2, x, H - 1, "forest_0")
    for x in range(-4, W + 6, 6):
        fir(p, x + r.randrange(-1, 2), 232 + r.randrange(0, 4), 12 + r.randrange(7), "forest_0" if (x // 6) % 2 else "night_1")
    p.dither(0, 226, W - 1, 240, "forest_0", "night_1", lambda y: 1 - (y - 226) / 14)   # mist
    pts = [(70, 262), (92, 254), (112, 248), (126, 243), (134, 240)]             # the path to the cottage
    for (a_, b_) in zip(pts, pts[1:]):
        p.line(*a_, *b_, "folk_3", 2)
    cx, cy = 140, 230                                                           # Grandmother's cottage
    p.rect(cx - 7, cy, cx + 7, cy + 8, "folk_3"); p.tri((cx - 10, cy), (cx + 10, cy), (cx, cy - 8), "red_0")
    p.rect(cx - 4, cy + 3, cx - 2, cy + 5, "wolf_eye_0"); p.set(cx - 4, cy + 3, "wolf_eye_1")
    p.rect(cx + 2, cy + 4, cx + 4, cy + 8, "night_0")
    p.rect(cx + 4, cy - 9, cx + 6, cy - 4, "folk_3")
    return p


def fir(p: RPix, x, base, h, col):
    """A fir silhouette with no trunk (pix-art treeline)."""
    for y in range(base - h, base + 1):
        w = (y - (base - h)) * 0.42
        if (y - (base - h)) % 5 == 4:
            w -= 1.5                                                            # the tiers of branches
        p.rect(int(x - w), y, int(x + w), y, col)


def wolf() -> RPix:
    """Greymaw's head, black against the moon, rising out of the far forest. Eyes are drawn by the page."""
    p = RPix(W, H)
    cx, cy, col = 90, 150, "night_0"
    p.tri((cx - 30, cy - 6), (cx - 10, cy - 18), (cx - 28, cy - 46), col)      # ears
    p.tri((cx + 30, cy - 6), (cx + 10, cy - 18), (cx + 28, cy - 46), col)
    p.ell(cx, cy, 30, 24, col)                                                  # skull
    for s_ in (-1, 1):                                                          # cheek ruffs, pointing out and down
        for k in range(4):
            y0 = cy + 2 + k * 6
            p.tri((cx + s_ * 22, y0 - 5), (cx + s_ * 22, y0 + 5), (cx + s_ * (40 - k * 3), y0 + 4), col)
    p.rect(cx - 13, cy + 8, cx + 13, cy + 30, col)                              # the long muzzle
    p.ell(cx, cy + 30, 13, 6, col)
    p.ell(cx, cy + 33, 5, 3, "wolf_0")                                          # nose, catching the light
    p.path([(cx - 12, cy - 8), (cx - 4, cy - 2), (cx, cy - 4), (cx + 4, cy - 2), (cx + 12, cy - 8)], "wolf_0")   # the brow
    for (x, y), c in list(p.px.items()):                                        # moonlight rims his outline
        if c == col and ((x, y - 1) not in p.px or (x - 1, y) not in p.px):
            p.px[(x, y)] = "wolf_1"
    r = random.Random(9)
    for x in range(-4, W + 6, 6):                                               # the far forest hides his neck
        fir(p, x + r.randrange(-1, 2), 206 + r.randrange(0, 5), 24 + r.randrange(14) + (10 if abs(x - cx) < 40 else 0), "night_1" if (x // 6) % 2 else "night_0")
    return p


def foreground() -> RPix:
    p = RPix(W, H)
    for x in range(W):                                                          # the rock ledge at the bottom
        top = 236 + int(6 * math.sin(x / 21)) + (abs(x - 90) // 9)
        for y in range(top, H):
            p.set(x, y, "wolf_1" if y < top + 2 else ("wolf_0" if y < top + 6 or (x * 3 + y) % 13 == 0 else ("night_1" if y < 292 or (x + y) % 2 else "night_0")))
    for x in range(4, W, 13):
        p.line(x, 262 + (x % 7), x + 5, 270 + (x % 5), "night_1")             # cracks
    rx, ry = 90, 202                                                            # Red, from behind, looking at him
    p.ell(rx, ry + 24, 12, 13, "red_0")
    p.ell(rx - 1, ry + 22, 10, 12, "red_1")
    p.tri((rx - 12, ry + 35), (rx + 12, ry + 35), (rx, ry + 10), "red_1")
    p.ell(rx, ry + 8, 8, 8, "red_1")
    p.ell(rx - 2, ry + 6, 5, 5, "red_2")                                        # moonlight on her hood
    p.tri((rx - 2, ry - 1), (rx + 3, ry - 1), (rx + 5, ry - 6), "red_1")
    p.line(rx - 8, ry + 13, rx - 11, ry + 22, "red_0"); p.line(rx + 7, ry + 15, rx + 10, ry + 24, "red_0")
    bx, by = rx + 20, ry + 29                                                   # her basket
    p.ell(bx, by + 4, 7, 4, "folk_2"); p.rect(bx - 7, by, bx + 7, by + 4, "folk_2")
    for x in range(bx - 6, bx + 7, 3):
        p.line(x, by, x, by + 6, "folk_3")
    p.path([(bx - 6, by), (bx - 4, by - 6), (bx, by - 8), (bx + 4, by - 6), (bx + 6, by)], "folk_3")
    p.rect(bx - 5, by - 2, bx + 5, by, "light_0")
    p.path([(0, 6), (24, 12), (50, 10), (70, 18)], "night_0", 2)                # branches in the top corners
    p.path([(179, 30), (160, 34), (140, 30)], "night_0", 2)
    r = random.Random(4)
    for _ in range(40):
        x, y = r.randrange(0, 74), r.randrange(0, 24)
        p.ell(x, y, 3, 2, "forest_0" if r.random() < 0.6 else "night_1")
    for _ in range(18):
        x, y = r.randrange(134, 180), r.randrange(22, 40)
        p.ell(x, y, 3, 2, "forest_0" if r.random() < 0.6 else "night_1")
    return p


def main():
    layers = {"title_bg": background(), "title_wolf": wolf(), "title_fg": foreground()}
    for name, p in layers.items():
        p.image().save(HERE / f"{name}.png")
    comp = Image.new("RGBA", (W, H), PAL["night_0"])
    for name in layers:
        im = Image.open(HERE / f"{name}.png")
        comp.paste(im, (0, 0), im)
    comp.resize((W * 3, H * 3), Image.NEAREST).save(HERE / "title_preview.png")
    print("wrote title layers")


if __name__ == "__main__":
    main()
