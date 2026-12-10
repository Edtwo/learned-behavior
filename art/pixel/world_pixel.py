"""Pixel art for the world (A-051): the forest backgrounds of each stage of the night, and card pictures.

    python art/pixel/world_pixel.py      -> forest_sheet.png (5 frames, 120x86) and cards_sheet.png/.json (32x24 frames)

Everything is drawn in code from the shared palette (art/palette.json), like red_pixel.py, wolf_pixel.py and
creatures_pixel.py. The web game draws them with smoothing off: the forest at 1.5x (180x129, the top of a fight),
card pictures in the card's picture window. Set PIXEL_WORLD = false in web/src/pixelworld.js to go back to the
paper art.
"""
from __future__ import annotations

import json
import math
import random

from PIL import Image

from pix import HERE, PAL, Pix


class RPix(Pix):
    """A rectangular canvas (Pix is square)."""
    def __init__(self, w: int, h: int):
        super().__init__(max(w, h))
        self.w, self.h = w, h

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(int(x), int(y))] = c

    def image(self) -> Image.Image:
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        for (x, y), c in self.px.items():
            h = PAL[c].lstrip("#")
            img.putpixel((x, y), (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255))
        return img

    def dither(self, x0, y0, x1, y1, a, b, t):
        """Fill with colour a, sprinkling b on a checker pattern where the row's share t(y) says so."""
        for y in range(y0, y1 + 1):
            k = t(y)
            for x in range(x0, x1 + 1):
                on = ((x + y) % 2 == 0 and k > 0.25) or ((x % 2 == 0 and y % 2 == 0) and k > 0.0) or k > 0.75
                self.set(x, y, b if on else a)


# ------------------------------------------------------------------------------------------- the forest, 5 stages
FW, FH = 120, 86
SKIES = [   # (top, bottom, moon) per stage: dusk, night, deep night, witching hour, Grandmother's cottage
    ("night_1", "forest_1", "light_0"),
    ("night_0", "night_1", "light_0"),
    ("night_0", "night_1", "light_1"),
    ("night_0", "night_0", "wolf_eye_1"),
    ("night_0", "night_1", "light_0"),
]


def pine(p: RPix, x, base, h, col, dark):
    """A fir tree: stacked triangles, darker on the right."""
    for k in range(3):
        top = base - h + k * h // 4
        wdt = (h // 3) + k * 3
        p.tri((x - wdt, top + h // 3), (x + wdt, top + h // 3), (x, top), col)
        p.tri((x, top), (x + wdt, top + h // 3), (x + 1, top + h // 3), dark)
    p.rect(x - 1, base - 3, x + 1, base, "folk_3")


def forest(stage: int) -> RPix:
    rng = random.Random(100 + stage)
    top, bottom, moon = SKIES[stage]
    p = RPix(FW, FH)
    p.dither(0, 0, FW - 1, 56, top, bottom, lambda y: min(1, y / 50))         # the sky fades toward the treeline
    mx, my, mr = (92, 14, 7) if stage != 3 else (60, 16, 9)
    p.ell(mx, my, mr, mr, moon)                                                 # the moon
    if stage in (1, 2, 4):
        p.ell(mx + 2, my - 1, mr - 1, mr - 1, top)                              # a crescent
    for _ in range(26 if stage else 10):                                        # stars
        p.set(rng.randrange(FW), rng.randrange(36), "light_1")
    for x in range(-6, FW + 8, 9):                                              # far treeline
        pine(p, x + rng.randrange(-2, 3), 56, 22 + rng.randrange(8), "night_1" if stage else "forest_0", "night_0")
    p.rect(0, 54, FW - 1, FH - 1, "forest_0")                                   # the ground
    p.dither(0, 54, FW - 1, 62, "forest_0", "night_1", lambda y: 1 - (y - 54) / 8)   # mist at the tree feet
    for x in (8, 30, 86, 108):                                                  # near trees, big and dark
        pine(p, x + rng.randrange(-3, 4), 76, 46 + rng.randrange(8), "forest_0" if stage < 3 else "night_1", "night_0")
    for y in range(64, FH):                                                     # the path, winding toward you
        w = 4 + (y - 64) * 0.7
        cx = 60 + int(4 * (1 if (y // 6) % 2 else -1))
        p.rect(int(cx - w), y, int(cx + w), y, "folk_3")
        if y % 3 == 0:
            p.set(int(cx - w) + rng.randrange(int(2 * w) + 1), y, "folk_2")
    if stage >= 2:                                                              # eyes in the dark trees
        for _ in range(2 + 2 * (stage - 1)):
            x, y = rng.randrange(6, FW - 8), rng.randrange(46, 66)
            p.set(x, y, "wolf_eye_0"); p.set(x + 3, y, "wolf_eye_0")
    if stage == 4:                                                              # Grandmother's cottage, far away
        p.rect(52, 44, 66, 54, "folk_3"); p.tri((50, 44), (68, 44), (59, 36), "red_0")
        p.rect(55, 47, 58, 50, "wolf_eye_0"); p.rect(61, 49, 63, 54, "night_0")
        p.line(63, 38, 63, 34, "light_1")                                       # chimney smoke
    if stage == 3:                                                              # the witching hour: a red-violet glow
        for x in range(0, FW, 2):
            p.set(x, 52, "pounce")
    return p


# ------------------------------------------------------------------------------------------- the forest floor, 5 stages
# Under Red and the hand: the path from the forest above keeps coming toward you, ferns and toadstools at its sides.
# 120 x 128, drawn at 1.5x (180 x 192) from y = 128 of a fight.
GW, GH = 120, 128


def floor(stage: int) -> RPix:
    rng = random.Random(200 + stage)
    p = RPix(GW, GH)
    ground = "forest_0" if stage < 3 else "night_1"
    p.dither(0, 0, GW - 1, GH - 1, ground, "night_0", lambda y: 0.15 + 0.5 * y / GH)
    for y in range(GH):                                                         # the path, widening toward you
        w = 19 + y * 0.18
        cx = 60
        p.rect(int(cx - w), y, int(cx + w), y, "folk_3")
        if y % 2 == 0:
            for _ in range(2):
                p.set(int(cx - w) + rng.randrange(int(2 * w) + 1), y, "folk_2")
        p.set(int(cx - w), y, "night_1"); p.set(int(cx + w), y, "night_1")     # its edges
    for _ in range(18):                                                         # pebbles on the path
        y = rng.randrange(GH); x = 60 + rng.randrange(-16, 17)
        p.set(x, y, "wolf_1"); p.set(x + 1, y, "wolf_0")
    for side in (-1, 1):                                                        # ferns along both sides
        for k in range(7):
            bx = 60 + side * (40 + rng.randrange(0, 16)); by = 10 + k * 17 + rng.randrange(-3, 4)
            for j in range(-3, 4):
                p.line(bx, by, bx + j * 3, by - 7 + abs(j), "forest_1" if stage < 3 else "forest_0")
            p.set(bx, by - 7, "forest_2")
    for _ in range(6):                                                          # toadstools
        x = rng.choice([rng.randrange(2, 16), rng.randrange(104, 118)]); y = rng.randrange(8, GH - 6)
        p.rect(x, y, x, y + 2, "light_1"); p.ell(x, y, 2.5, 1.5, "red_1"); p.set(x - 1, y - 1, "light_0")
    if stage >= 2:                                                              # eyes low in the undergrowth
        for _ in range(stage):
            x = rng.choice([rng.randrange(4, 14), rng.randrange(106, 116)]); y = rng.randrange(20, 100)
            p.set(x, y, "wolf_eye_0"); p.set(x + 2, y, "wolf_eye_0")
    return p


# ------------------------------------------------------------------------------------------- card pictures, 32x24
CW, CH = 32, 24


def card_bg(p: RPix, col="night_1"):
    p.dither(0, 0, CW - 1, CH - 1, col, "night_0", lambda y: y / CH)


def art_attack(p):        # a hazel switch / woodsman's axe swinging
    card_bg(p, "forest_0")
    p.line(6, 21, 20, 5, "folk_2", 2)
    p.tri((17, 3), (27, 6), (21, 12), "light_1"); p.line(18, 4, 26, 7, "light_0")
    for k in range(3):
        p.line(8 + k * 5, 4 + k, 4 + k * 5, 10 + k, "light_1")                  # swoosh lines


def art_defend(p):        # Red's hood pulled tight like a shield
    card_bg(p, "night_1")
    p.ell(16, 13, 9, 10, "red_0"); p.ell(15, 12, 8, 9, "red_1"); p.ell(13, 9, 3, 3, "red_2")
    p.ell(16, 15, 4, 4, "folk_0"); p.rect(14, 14, 15, 14, "night_0"); p.rect(17, 14, 18, 14, "night_0")
    for x in (5, 27):
        p.line(x, 6, x, 20, "block")


def art_heal(p):          # a honey cake on a cloth
    card_bg(p, "forest_0")
    p.ell(16, 18, 12, 3, "light_1")
    p.ell(16, 14, 9, 5, "wolf_eye_0"); p.ell(16, 12, 8, 3, "wolf_eye_1")
    p.line(10, 12, 22, 12, "folk_2"); p.set(16, 9, "heal"); p.set(17, 8, "heal"); p.set(15, 8, "heal")


def art_setup(p):         # a little bottle and a watching eye
    card_bg(p, "night_1")
    p.rect(9, 9, 15, 20, "poison"); p.rect(10, 6, 14, 8, "folk_2"); p.set(10, 11, "light_0")
    p.ell(23, 12, 5, 3, "light_1"); p.ell(23, 12, 2, 2, "wolf_eye_0"); p.set(23, 12, "night_0")


def art_ritual(p):        # three candles in a chalk circle
    card_bg(p, "night_0")
    for x in range(4, 29):
        p.set(x, 19 + (1 if x % 7 == 0 else 0), "light_1")
    for x in (9, 16, 23):
        p.rect(x - 1, 11, x + 1, 18, "light_0"); p.set(x, 9, "wolf_eye_1"); p.set(x, 10, "wolf_eye_0")
    p.ell(16, 5, 3, 2, "pounce")


def art_curse(p):         # black thorns and a single eye
    card_bg(p, "night_0")
    for (a, b) in (((2, 22), (14, 4)), ((30, 22), (18, 4)), ((6, 2), (26, 20))):
        p.line(*a, *b, "wolf_0", 2)
        for k in range(1, 5):
            x, y = a[0] + (b[0] - a[0]) * k // 5, a[1] + (b[1] - a[1]) * k // 5
            p.set(x + 1, y - 1, "poison")
    p.ell(16, 12, 4, 2, "light_1"); p.set(16, 12, "red_0")


def art_pebble(p):
    card_bg(p, "forest_0")
    for (x, y, r) in ((10, 14, 4), (20, 16, 3), (16, 10, 2)):
        p.ell(x, y, r, r - 1, "wolf_2"); p.set(x - 1, y - 1, "light_1")


def art_splinter(p):
    card_bg(p, "forest_0")
    for k, (x, y) in enumerate(((6, 18), (12, 20), (20, 17))):
        p.line(x, y, x + 8, y - 12 + k * 2, "folk_1", 2); p.set(x + 8, y - 12 + k * 2, "light_0")


def art_poison_vial(p):
    card_bg(p, "night_1")
    p.ell(16, 16, 6, 6, "poison"); p.rect(14, 5, 18, 10, "light_1"); p.rect(14, 3, 18, 4, "folk_2")
    p.set(13, 14, "light_0"); p.ell(16, 18, 4, 2, "forest_2")


# A-054 classes v2: one picture per class mechanic
def art_shot(p):          # the Huntsman's bow, drawn, an arrow on the string
    card_bg(p, "forest_0")
    for y in range(3, 22):                                    # the bow's curve
        x = 9 + round(((y - 12) / 9) ** 2 * 5)
        p.set(x, y, "folk_2"); p.set(x + 1, y, "folk_1")
    p.line(14, 3, 14, 21, "light_1")                          # the string, pulled back
    p.line(14, 12, 29, 12, "folk_1"); p.tri((27, 10), (31, 12), (27, 14), "light_0")
    p.set(15, 11, "red_1"); p.set(15, 13, "red_1"); p.set(16, 11, "red_1"); p.set(16, 13, "red_1")


def art_brew(p):          # the Witch's cauldron, bubbling green
    card_bg(p, "night_1")
    p.ell(16, 17, 10, 6, "wolf_0"); p.ell(16, 16, 9, 5, "night_0"); p.ell(16, 12, 9, 2, "poison")
    p.ell(16, 12, 7, 1, "forest_2")
    for (x, y, r) in ((12, 8, 1), (18, 6, 2), (22, 9, 1), (15, 3, 1)):
        p.ell(x, y, r, r, "poison"); p.set(x, y - r, "light_0")
    p.rect(6, 21, 8, 23, "wolf_0"); p.rect(24, 21, 26, 23, "wolf_0")
    p.line(5, 23, 27, 23, "red_0")                            # a little fire under it


def art_grit(p):          # the Woodcutter's axe, glowing red with Grit
    card_bg(p, "forest_0")
    p.line(8, 22, 21, 6, "folk_2", 2)
    p.tri((18, 3), (28, 5), (22, 13), "light_1"); p.line(19, 4, 27, 6, "light_0")
    for (x, y) in ((6, 6), (10, 3), (26, 17), (29, 13), (4, 12)):
        p.set(x, y, "damage"); p.set(x + 1, y, "red_1")


def art_aim(p):           # a target ring and a steady eye
    card_bg(p, "night_1")
    p.ell(16, 12, 9, 9, "red_1"); p.ell(16, 12, 7, 7, "folk_0"); p.ell(16, 12, 5, 5, "red_1")
    p.ell(16, 12, 3, 3, "folk_0"); p.ell(16, 12, 1, 1, "wolf_eye_1")
    p.line(2, 12, 7, 12, "light_1"); p.line(25, 12, 30, 12, "light_1")


def art_fletch(p):        # a bundle of fresh arrows and a feather
    card_bg(p, "forest_0")
    for k in range(4):
        p.line(6 + k * 3, 22, 14 + k * 3, 3, "folk_1")
        p.set(14 + k * 3, 3, "light_0"); p.set(6 + k * 3, 21, "red_1"); p.set(7 + k * 3, 21, "red_1")
    p.line(24, 20, 29, 6, "light_1", 2); p.line(25, 19, 28, 8, "folk_0")


CARD_ART = {"attack": art_attack, "defend": art_defend, "heal": art_heal, "setup": art_setup, "ritual": art_ritual,
            "curse": art_curse, "pebble": art_pebble, "splinter": art_splinter, "poison_vial": art_poison_vial,
            "shot": art_shot, "brew": art_brew, "grit": art_grit, "aim": art_aim, "fletch": art_fletch}


def main():
    sheet = Image.new("RGBA", (FW, FH * len(SKIES)), (0, 0, 0, 0))
    for i in range(len(SKIES)):
        sheet.paste(forest(i).image(), (0, i * FH))
    sheet.save(HERE / "forest_sheet.png")
    fl = Image.new("RGBA", (GW, GH * len(SKIES)), (0, 0, 0, 0))
    for i in range(len(SKIES)):
        fl.paste(floor(i).image(), (0, i * GH))
    fl.save(HERE / "floor_sheet.png")
    cards = Image.new("RGBA", (CW, CH * len(CARD_ART)), (0, 0, 0, 0))
    rows = {}
    for i, (cid, fn) in enumerate(CARD_ART.items()):
        p = RPix(CW, CH)
        fn(p)
        cards.paste(p.image(), (0, i * CH))
        rows[cid] = i
    cards.save(HERE / "cards_sheet.png")
    (HERE / "cards_sheet.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    prev = Image.new("RGBA", (FW * 3 + 16, FH * 2 + 12 + CH * 3), PAL["night_0"])
    for i in range(len(SKIES)):
        prev.paste(sheet.crop((0, i * FH, FW, i * FH + FH)), ((i % 3) * (FW + 4), (i // 3) * (FH + 4)))
    for i in range(len(CARD_ART)):
        prev.paste(cards.crop((0, i * CH, CW, i * CH + CH)), (FW + 4 + (i % 6) * (CW + 4), FH + 4 + (i // 6) * (CH + 4)))
    prev.resize((prev.width * 3, prev.height * 3), Image.NEAREST).save(HERE / "world_preview.png")
    print("wrote forest_sheet.png, cards_sheet.png,", len(CARD_ART), "card pictures")


if __name__ == "__main__":
    main()
