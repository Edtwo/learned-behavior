"""The pixel page every menu screen sits on (180 x 320, one pixel per page unit).

    python art/pixel/page_pixel.py   -> page_bg.png

A night sky fading down to the forest, a few stars, a treeline along the bottom, and a thin frame with amber studs
in the corners (like the title page's lettering). Drawn from the shared palette.
"""
import random

from pix import HERE
from title_pixel import fir
from world_pixel import RPix

W, H = 180, 320


def page() -> RPix:
    p = RPix(W, H)
    p.dither(0, 0, W - 1, H - 1, "night_0", "night_1", lambda y: 0.35 + 0.5 * y / H)
    r = random.Random(11)
    for _ in range(40):
        p.set(r.randrange(4, W - 4), r.randrange(4, 200), "wolf_0" if r.random() < 0.7 else "wolf_1")
    for x in range(-4, W + 6, 6):                                               # the treeline along the bottom
        fir(p, x + r.randrange(-1, 2), H - 2, 18 + r.randrange(16), "night_1" if (x // 6) % 2 else "night_0")
    for x in range(-4, W + 6, 9):
        fir(p, x + r.randrange(-2, 3), H + 4, 12 + r.randrange(8), "night_0")
    for x in range(W):                                                          # the frame
        p.set(x, 0, "night_0"); p.set(x, H - 1, "night_0"); p.set(x, 2, "wolf_0"); p.set(x, H - 3, "wolf_0")
    for y in range(H):
        p.set(0, y, "night_0"); p.set(W - 1, y, "night_0"); p.set(2, y, "wolf_0"); p.set(W - 3, y, "wolf_0")
    for (x, y) in ((2, 2), (W - 3, 2), (2, H - 3), (W - 3, H - 3)):
        p.rect(x - 1, y - 1, x + 1, y + 1, "wolf_eye_0"); p.set(x - 1, y - 1, "wolf_eye_1")
    return p


if __name__ == "__main__":
    page().image().save(HERE / "page_bg.png")
    print("wrote page_bg.png")
