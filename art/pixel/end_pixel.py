"""Pixel backdrops for the end of a run (180 x 160, the top half of the end page).

    python art/pixel/end_pixel.py   -> end_victory.png, end_defeat.png

Victory: dawn over Grandmother's cottage, the door open and warm, smoke rising, the forest behind going grey-blue.
Defeat: the dark wood closing in, a red dither rising from below like the Wolf's breath (the Wolf is drawn on top
by the page, with all the eyes he grew this run).
"""
import math
import random

from pix import HERE
from title_pixel import fir
from world_pixel import RPix

W, H = 180, 160


def victory() -> RPix:
    p = RPix(W, H)
    p.dither(0, 0, W - 1, 60, "night_1", "wolf_1", lambda y: y / 60)             # dawn: night to pale blue...
    p.dither(0, 60, W - 1, 100, "wolf_1", "folk_1", lambda y: (y - 60) / 40)  # ...to gold at the horizon
    p.ell(140, 96, 16, 16, "wolf_eye_1"); p.ell(140, 96, 12, 12, "light_0")     # the sun coming up
    r = random.Random(5)
    for x in range(-4, W + 6, 6):                                               # the forest behind, going grey-blue
        fir(p, x + r.randrange(-1, 2), 112 + r.randrange(0, 4), 20 + r.randrange(12), "night_1" if (x // 6) % 2 else "wolf_0")
    p.rect(0, 112, W - 1, H - 1, "forest_1")
    p.dither(0, 112, W - 1, H - 1, "forest_1", "forest_2", lambda y: 0.3)
    cx, cy = 90, 92                                                             # Grandmother's cottage, close
    p.rect(cx - 30, cy, cx + 30, cy + 34, "folk_3"); p.rect(cx - 30, cy, cx - 27, cy + 34, "folk_2")
    for y in range(cy + 4, cy + 34, 5):
        p.line(cx - 30, y, cx + 30, y, "folk_2")
    p.tri((cx - 38, cy + 2), (cx + 38, cy + 2), (cx, cy - 26), "red_0"); p.line(cx - 38, cy + 2, cx, cy - 26, "red_1")
    p.rect(cx + 16, cy - 22, cx + 22, cy - 6, "folk_3")
    for k in range(8):
        p.set(cx + 19 + int(2 * math.sin(k)), cy - 25 - k * 3, "light_1")        # smoke
    p.rect(cx - 8, cy + 12, cx + 8, cy + 34, "night_0")                          # the open door, warm light inside
    p.rect(cx - 6, cy + 14, cx + 6, cy + 34, "wolf_eye_0"); p.rect(cx - 4, cy + 16, cx + 4, cy + 34, "wolf_eye_1")
    p.rect(cx - 24, cy + 10, cx - 14, cy + 20, "night_0"); p.rect(cx - 23, cy + 11, cx - 15, cy + 19, "wolf_eye_0")
    p.rect(cx - 19, cy + 11, cx - 19, cy + 19, "folk_3"); p.rect(cx - 23, cy + 15, cx - 15, cy + 15, "folk_3")
    for x in (cx - 40, cx + 34, cx + 44):                                       # flowers by the path
        p.set(x, 140, "red_2"); p.set(x + 3, 143, "light_0"); p.set(x - 2, 146, "wolf_eye_1")
    return p


def defeat() -> RPix:
    p = RPix(W, H)
    p.dither(0, 0, W - 1, H - 1, "night_0", "red_0", lambda y: max(0, (y - 70) / 120))   # his breath, rising red
    r = random.Random(8)
    for x in range(-4, W + 6, 5):
        fir(p, x + r.randrange(-1, 2), H + 6, 40 + r.randrange(40), "night_0" if (x // 5) % 2 else "night_1")
    for _ in range(30):
        p.set(r.randrange(W), r.randrange(60), "wolf_0")
    return p


if __name__ == "__main__":
    victory().image().save(HERE / "end_victory.png")
    defeat().image().save(HERE / "end_defeat.png")
    print("wrote end backdrops")
