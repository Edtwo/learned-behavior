"""Greymaw as pixel art: one 64x64 sheet, drawn in the game at 1.5x (the 96x96 box the paper Wolf used).

    python art/pixel/wolf_pixel.py       -> art/pixel/wolf_sheet.png, art/pixel/wolf_sheet_preview.png

Frames (one row): idle 1, idle 2 (breath), jaws (open mouth: lunges and phase 2), then three EYE layers drawn on
top of the body (open, half, closed: the blink), and the NIGHTCAP layer (Grandmother's cap and collar, the last
fight). The eyes sit where the paper Wolf's did (centres 38,43 and 58,43 in the 96 box), so the Pounce glow and
the Gaze still line up. Same rules as Red: only palette colours, a dark 1-pixel outline, no smoothing.
"""
from __future__ import annotations

from PIL import Image, ImageDraw

from red_pixel import HERE, PAL, Canvas, to_image  # noqa: E402  (run from this folder or with it on sys.path)

N = 64
FRAMES = ("idle 1", "idle 2", "jaws", "eyes open", "eyes half", "eyes closed", "nightcap")
EYES = ((24, 28), (37, 28))      # top-left of each 4x2 eye (centres 25.5/38.5, 29 -> x1.5 = 38/58, 43)


class Big(Canvas):
    def set(self, x, y, c):
        if 0 <= x < N and 0 <= y < N:
            self.px[(int(x), int(y))] = c

    def ellipse(self, cx, cy, rx, ry, c, shade=None):
        for y in range(N):
            for x in range(N):
                nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if nx * nx + ny * ny <= 1.0:
                    self.set(x, y, shade(x, y, nx, ny) if shade else c)

    def tri(self, a, b, c, col, shade=None):
        xs, ys = [p[0] for p in (a, b, c)], [p[1] for p in (a, b, c)]

        def side(p, q, r):
            return (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1])
        for y in range(int(min(ys)), int(max(ys)) + 1):
            for x in range(int(min(xs)), int(max(xs)) + 1):
                pt = (x + 0.5, y + 0.5)
                d1, d2, d3 = side(pt, a, b), side(pt, b, c), side(pt, c, a)
                if not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0)):
                    self.set(x, y, shade(x, y) if shade else col)

    def outline(self, c="night_0"):
        edge = set()
        for (x, y) in self.px:
            for ax, ay in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (ax, ay) not in self.px and 0 <= ax < N and 0 <= ay < N:
                    edge.add((ax, ay))
        for p in edge:
            self.px[p] = c


def fur(x, y, nx, ny):
    """Moonlight from the upper left: light rim, mid grey, dark on the far side."""
    if nx > 0.5 or ny > 0.75:
        return "wolf_0"
    if nx < -0.55 and ny < 0.2:
        return "wolf_2"
    return "wolf_1"


def body(cv: Big):
    cv.ellipse(32, 56, 23, 15, None, fur)                       # the great shoulders
    # a shaggy top edge: little spikes of fur along the shoulders
    for x0 in range(10, 54, 4):
        top = 56 - int(15 * (1 - ((x0 + 2 - 32) / 23) ** 2) ** 0.5) if abs(x0 + 2 - 32) < 23 else 60
        col = "wolf_2" if x0 < 22 else "wolf_0" if x0 > 42 else "wolf_1"
        cv.tri((x0 - 1, top + 2), (x0 + 4, top + 2), (x0 + 1 + (x0 % 3), top - 4), col)
    # the ruff: a pale ragged bib down his chest, zig-zag at the edges
    for i, y in enumerate(range(42, 63)):
        w = max(1, 9 - i // 2)
        jag = 1 if (y // 2) % 2 else 0
        for x in range(32 - w - jag, 32 + w + jag):
            edge = x in (32 - w - jag, 31 + w + jag)
            cv.set(x, y, "light_0" if edge and x < 32 else "wolf_2" if x < 32 else "light_1")
        if i % 4 == 1:                                          # dark strokes of fur in the bib
            cv.line(29, y, 31, y + 2, "wolf_1"); cv.line(35, y, 33, y + 2, "wolf_1")
    for x in range(26, 39, 3):                                  # tufts at the top of the ruff
        cv.tri((x, 44), (x + 3, 44), (x + 1, 39), "light_0" if x < 31 else "wolf_2")


def head(cv: Big, hy: int, jaws: bool):
    # ears first, behind the head
    cv.tri((15, 20 + hy), (27, 15 + hy), (17, 3 + hy), "wolf_1", lambda x, y: "wolf_2" if x < 19 else "wolf_1")
    cv.tri((37, 15 + hy), (49, 20 + hy), (47, 3 + hy), "wolf_0")
    cv.tri((19, 16 + hy), (24, 14 + hy), (18, 8 + hy), "night_1")   # inside the ears
    cv.tri((40, 14 + hy), (45, 16 + hy), (46, 8 + hy), "night_1")
    cv.ellipse(32, 27 + hy, 15.5, 13, None, fur)
    for s, x0 in ((-1, 17), (1, 47)):                           # cheek fur, spiky
        for k in range(3):
            y0 = 27 + hy + k * 4
            cv.tri((x0, y0), (x0, y0 + 4), (x0 + s * 4, y0 + 3), "wolf_1" if s < 0 else "wolf_0")
    # a dark stripe down the forehead and heavy brows
    for y in range(16 + hy, 25 + hy):
        cv.set(31, y, "wolf_0"); cv.set(32, y, "wolf_0")
    cv.line(20, 24 + hy, 28, 27 + hy, "night_0")
    cv.line(44, 24 + hy, 36, 27 + hy, "night_0")
    cv.line(20, 25 + hy, 27, 28 + hy, "wolf_0")
    cv.line(44, 25 + hy, 37, 28 + hy, "wolf_0")
    for (ex, ey) in EYES:                                       # dark sockets, the eye layers sit on these
        cv.rect(ex, ey - 1 + hy, ex + 3, ey + 1 + hy, "night_0")
    # the muzzle
    cv.ellipse(32, 37 + hy, 8, 6.5, None, lambda x, y, nx, ny: "wolf_1" if nx > 0.45 else "wolf_2")
    cv.rect(30, 33 + hy, 34, 34 + hy, "night_0")                # nose
    cv.set(31, 33 + hy, "wolf_1")
    cv.set(32, 35 + hy, "night_0")
    if jaws:                                                    # the mouth thrown open
        cv.ellipse(32, 41.5 + hy, 6.5, 4.6, "red_0")
        cv.rect(29, 42 + hy, 35, 43 + hy, "red_1")              # tongue
        for x in (27, 29, 35, 37):
            cv.set(x, 38 + hy, "light_0"); cv.set(x, 39 + hy, "light_0")
        for x in (28, 36):
            cv.set(x, 45 + hy, "light_0"); cv.set(x, 44 + hy, "light_0")
    else:
        cv.line(27, 39 + hy, 31, 40 + hy, "night_0")
        cv.line(33, 40 + hy, 37, 39 + hy, "night_0")
        cv.set(28, 40 + hy, "light_0"); cv.set(36, 40 + hy, "light_0")     # fangs, just showing


def eyes(cv: Big, state: str):
    """4 wide, 3 tall, cut on a slant by the brow (inner corners lower): an angry, watchful squint."""
    for i, (ex, ey) in enumerate(EYES):
        inner = (ex + 2, ex + 3) if i == 0 else (ex, ex + 1)
        outer = (ex, ex + 1) if i == 0 else (ex + 2, ex + 3)
        pup = ex + (2 if i == 0 else 1)                           # slit pupils, turned toward Red
        if state == "open":
            cv.rect(outer[0], ey - 1, outer[1], ey - 1, "wolf_eye_0")
            cv.rect(ex, ey, ex + 3, ey + 1, "wolf_eye_0")
            for y in (ey - 1, ey, ey + 1):
                cv.set(pup, y, "night_0")
            cv.set(outer[0] if i == 0 else outer[1], ey - 1, "wolf_eye_1")   # the glint
            cv.set(inner[1] if i == 0 else inner[0], ey + 1, "wolf_eye_1")
        elif state == "half":
            cv.rect(ex, ey - 1, ex + 3, ey, "wolf_0")
            cv.rect(ex, ey + 1, ex + 3, ey + 1, "wolf_eye_0")
            cv.set(pup, ey + 1, "night_0")
        else:
            cv.rect(ex, ey - 1, ex + 3, ey, "wolf_0")
            cv.rect(ex, ey + 1, ex + 3, ey + 1, "night_0")


def nightcap(cv: Big):
    """Grandmother's things, worn for the last fight: a frilled cap between the ears and a lace collar."""
    cv.ellipse(32, 14, 10.5, 6.5, None, lambda x, y, nx, ny: "folk_1" if nx > 0.5 else "folk_0")
    for x in range(22, 43):
        cv.set(x, 19, "light_0" if x % 2 else "folk_0")         # the frill
    cv.set(40, 9, "red_1"); cv.set(41, 9, "red_1"); cv.set(42, 10, "red_1"); cv.set(39, 10, "red_1")   # a bow
    cv.set(41, 10, "red_0")
    for x in range(14, 51):                                     # the collar of her nightgown
        y = 47 + (abs(x - 32) // 6)
        cv.set(x, y, "light_0" if x % 3 else "folk_0")
        cv.set(x, y + 1, "folk_0" if x % 2 else "folk_1")


def frame(f: str) -> Big:
    cv = Big()
    if f.startswith("eyes"):
        eyes(cv, f.split()[1])
        return cv                                               # no outline: drawn into the sockets
    if f == "nightcap":
        nightcap(cv)
        cv.outline()
        return cv
    body(cv)
    head(cv, 1 if f == "idle 2" else 0, f == "jaws")
    cv.outline()
    return cv


def main():
    sheet = Image.new("RGBA", (N * len(FRAMES), N), (0, 0, 0, 0))
    imgs = []
    for c, f in enumerate(FRAMES):
        img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        for (x, y), col in frame(f).px.items():
            h = PAL[col].lstrip("#")
            img.putpixel((x, y), (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255))
        sheet.paste(img, (c * N, 0))
        imgs.append(img)
    sheet.save(HERE / "wolf_sheet.png")
    # preview: the frames as the game shows them (eyes and cap on top of the body), at 5x
    s, pad = 5, 8
    combos = [("idle", [0, 3]), ("breath", [1, 3]), ("blink", [0, 4]), ("eyes shut", [0, 5]), ("jaws", [2, 3]),
              ("last fight", [0, 3, 6])]
    prev = Image.new("RGBA", (len(combos) * (N * s + pad) + pad, N * s + 30), PAL["night_1"])
    d = ImageDraw.Draw(prev)
    for i, (label, layers) in enumerate(combos):
        x = pad + i * (N * s + pad)
        d.rectangle([x, 24, x + N * s - 1, 24 + N * s - 1], fill=PAL["forest_0"])
        d.text((x + 4, 6), label, fill=PAL["wolf_eye_1"])
        comp = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        for k in layers:
            comp.alpha_composite(imgs[k])
        prev.alpha_composite(comp.resize((N * s, N * s), Image.NEAREST), (x, 24))
    prev.save(HERE / "wolf_sheet_preview.png")
    print("wrote", HERE / "wolf_sheet.png")


if __name__ == "__main__":
    main()
