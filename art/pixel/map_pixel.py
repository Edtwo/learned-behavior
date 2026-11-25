"""Pixel art for the forest map (2026-11-25).

    python art/pixel/map_pixel.py   -> map_tiles.png (4 depths, 180 x 150), map_icons.png + .json (16 x 16),
                                       map_pines.png (8 pines, 22 x 34), map_cottage.png (34 x 28), map_preview.png

The map scrolls up through the forest toward the Wolf, so the ground gets darker with depth (4 tiles). Stops are
16 x 16 icons drawn on a pixel box by web/src/trail.js. One pixel per map unit; drawn without smoothing.
"""
import json
import random

from PIL import Image

from pix import HERE, PAL
from title_pixel import fir
from world_pixel import RPix

TW, TH = 180, 150
GROUND = [("forest_0", "forest_1"), ("forest_0", "night_1"), ("night_1", "forest_0"), ("night_1", "night_0")]


def tile(depth: int) -> RPix:
    r = random.Random(30 + depth)
    a, b = GROUND[depth]
    p = RPix(TW, TH)
    p.dither(0, 0, TW - 1, TH - 1, a, b, lambda y: 0.3)
    for _ in range(70):                                                         # grass tufts
        x, y = r.randrange(TW), r.randrange(TH)
        p.set(x, y, "forest_2" if depth < 2 else "forest_1"); p.set(x + 1, y - 1, "forest_1")
    for _ in range(8):                                                          # stones
        x, y = r.randrange(30, 150), r.randrange(TH)
        p.rect(x, y, x + 2, y + 1, "wolf_1"); p.set(x, y, "wolf_2")
    for _ in range(5):                                                          # toadstools
        x, y = r.randrange(24, 156), r.randrange(TH)
        p.set(x, y + 1, "light_1"); p.rect(x - 1, y, x + 1, y, "red_1" if depth < 3 else "pounce")
    for _ in range(4):                                                          # ferns
        x, y = r.randrange(30, 150), r.randrange(8, TH)
        for j in range(-2, 3):
            p.line(x, y, x + j * 2, y - 4 + abs(j), "forest_1" if depth < 2 else "forest_0")
    trees = [(r.randrange(-6, 30) if r.random() < 0.5 else r.randrange(150, 186), r.randrange(0, TH)) for _ in range(30)]
    looks = [(22 + r.randrange(12), ("forest_0", "night_1", "night_0")[r.randrange(3) if depth > 1 else r.randrange(2)]) for _ in trees]
    for dy in (-TH, 0, TH):                                                     # the forest at both edges, wrapping
        for (x, y), (h, c) in sorted(zip(trees, looks), key=lambda t: t[0][1]):  # top to bottom so the tile repeats
            fir(p, x, y + dy, h, c)
    return p


def icon(kind: str) -> RPix:
    p = RPix(16, 16)
    if kind == "fight":          # crossed sticks
        p.line(3, 13, 12, 3, "folk_1", 2); p.line(12, 13, 3, 3, "folk_1", 2); p.set(12, 3, "light_0"); p.set(3, 3, "light_0")
    elif kind == "elite":        # a horned skull
        p.ell(8, 8, 5, 5, "light_0"); p.rect(5, 11, 11, 13, "light_1")
        p.rect(5, 7, 6, 8, "night_0"); p.rect(10, 7, 11, 8, "night_0"); p.set(8, 10, "night_0")
        p.line(3, 6, 1, 1, "red_1", 2); p.line(13, 6, 15, 1, "red_1", 2)
    elif kind == "campfire":
        p.line(3, 13, 13, 11, "folk_3", 2); p.line(3, 11, 13, 13, "folk_3", 2)
        p.tri((4, 11), (12, 11), (8, 2), "damage"); p.tri((6, 11), (10, 11), (8, 5), "wolf_eye_1")
    elif kind == "peddler":      # a spool of red thread
        p.rect(4, 2, 12, 3, "folk_2"); p.rect(4, 13, 12, 14, "folk_2"); p.rect(5, 4, 11, 12, "red_1")
        for y in (5, 7, 9, 11):
            p.line(5, y, 11, y, "red_0")
    elif kind == "mystery":      # a question mark
        p.path([(5, 5), (6, 3), (10, 3), (11, 5), (11, 7), (8, 9), (8, 10)], "wolf_eye_0", 2); p.rect(8, 12, 9, 13, "wolf_eye_0")
    elif kind == "treasure":     # a chest
        p.rect(2, 7, 13, 13, "folk_2"); p.rect(2, 5, 13, 7, "folk_3"); p.rect(2, 9, 13, 9, "wolf_eye_0"); p.rect(7, 8, 8, 10, "wolf_eye_1")
    elif kind in ("keepsake", "relic"):   # a locket
        p.ell(8, 9, 4, 5, "wolf_eye_0"); p.ell(8, 9, 2, 3, "red_1"); p.line(8, 4, 8, 1, "wolf_eye_1")
    elif kind == "draft":        # a card
        p.rect(4, 2, 11, 13, "folk_0"); p.rect(5, 3, 10, 7, "red_1"); p.line(5, 9, 10, 9, "folk_2"); p.line(5, 11, 9, 11, "folk_2")
    elif kind == "forge":        # an anvil and spark
        p.rect(3, 8, 12, 9, "wolf_2"); p.rect(6, 10, 9, 12, "wolf_1"); p.rect(4, 13, 11, 13, "wolf_1"); p.set(10, 4, "wolf_eye_1"); p.set(12, 6, "wolf_eye_0")
    elif kind == "sanctum":      # a candle
        p.rect(6, 6, 9, 13, "light_0"); p.set(7, 4, "wolf_eye_1"); p.set(7, 5, "wolf_eye_0"); p.rect(4, 13, 11, 13, "folk_2")
    elif kind == "clearing":     # a lantern
        p.rect(5, 4, 10, 12, "wolf_0"); p.rect(6, 5, 9, 11, "wolf_eye_0"); p.rect(7, 7, 8, 9, "wolf_eye_1"); p.line(7, 2, 8, 2, "wolf_1")
    elif kind == "hunt":         # a hunter's horn
        p.path([(2, 6), (6, 9), (11, 9), (14, 5)], "folk_1", 2); p.rect(12, 3, 14, 6, "folk_0"); p.line(2, 6, 2, 9, "folk_2")
    elif kind == "wolf":         # two amber eyes
        p.ell(8, 8, 7, 6, "night_0"); p.rect(4, 7, 6, 8, "wolf_eye_0"); p.rect(10, 7, 12, 8, "wolf_eye_0"); p.set(4, 7, "wolf_eye_1"); p.set(10, 7, "wolf_eye_1")
    return p


def pine(depth: int, v: int) -> RPix:
    p = RPix(22, 34)
    cols = [("forest_1", "forest_0"), ("forest_0", "night_1"), ("night_1", "night_0"), ("night_0", "night_1")][depth]
    fir(p, 11, 31, 28 + v * 2, cols[v])
    p.rect(10, 31, 11, 33, "folk_3")
    return p


def cottage() -> RPix:
    p = RPix(34, 28)
    p.rect(5, 13, 29, 27, "folk_3"); p.rect(5, 13, 7, 27, "folk_2")
    p.tri((1, 14), (33, 14), (17, 2), "red_0"); p.line(1, 14, 17, 2, "red_1")
    p.rect(22, 3, 24, 10, "night_0")
    p.rect(9, 17, 14, 22, "wolf_eye_0"); p.rect(11, 17, 11, 22, "folk_3"); p.rect(9, 19, 14, 19, "folk_3")
    p.rect(19, 18, 24, 27, "night_1"); p.set(23, 23, "folk_1")
    return p


KINDS = ["fight", "elite", "campfire", "peddler", "mystery", "treasure", "keepsake", "draft", "forge", "sanctum", "clearing", "hunt", "wolf"]


def main():
    tiles = Image.new("RGBA", (TW, TH * 4), (0, 0, 0, 0))
    for d in range(4):
        tiles.paste(tile(d).image(), (0, d * TH))
    tiles.save(HERE / "map_tiles.png")
    icons = Image.new("RGBA", (16, 16 * len(KINDS)), (0, 0, 0, 0))
    for i, k in enumerate(KINDS):
        p = icon(k); p.finish() if hasattr(p, "finish") else None
        icons.paste(p.image(), (0, i * 16))
    icons.save(HERE / "map_icons.png")
    (HERE / "map_icons.json").write_text(json.dumps({k: i for i, k in enumerate(KINDS)}, indent=1), encoding="utf-8")
    pines = Image.new("RGBA", (22 * 8, 34), (0, 0, 0, 0))
    for d in range(4):
        for v in range(2):
            pines.paste(pine(d, v).image(), ((d * 2 + v) * 22, 0))
    pines.save(HERE / "map_pines.png")
    cottage().image().save(HERE / "map_cottage.png")
    prev = Image.new("RGBA", (TW * 2 + 120, TH * 2), PAL["night_0"])
    prev.paste(tiles.crop((0, 0, TW, TH)), (0, 0)); prev.paste(tiles.crop((0, TH * 3, TW, TH * 4)), (TW, 0))
    for i in range(len(KINDS)):
        ic = icons.crop((0, i * 16, 16, i * 16 + 16)); prev.paste(ic, (TW * 2 + 4 + (i % 5) * 22, 4 + (i // 5) * 22), ic)
    prev.paste(pines, (TW * 2 - 60, TH + 10), pines)
    c = Image.open(HERE / "map_cottage.png"); prev.paste(c, (TW * 2 + 10, TH + 60), c)
    prev.resize((prev.width * 3, prev.height * 3), Image.NEAREST).save(HERE / "map_preview.png")
    print("wrote map art")


if __name__ == "__main__":
    main()
