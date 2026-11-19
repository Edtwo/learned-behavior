"""Shared pixel-art toolkit for the 64x64 creature sprites (beasts, elites, rivals).

Shapes are drawn into a dict of pixels with palette colour names; then `finish()` adds a moonlit rim to dark fur
(so black cats and crows still read against the night) and a 1-pixel dark outline.
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
PAL = {k: v for k, v in json.loads((HERE.parent / "palette.json").read_text(encoding="utf-8")).items()
       if not k.startswith("_")}
DARK = {"night_0", "night_1", "wolf_0"}


def shade(light: str, mid: str, dark: str, edge: float = 0.5):
    """Moonlight from the upper left: a light rim, a mid tone, dark on the far side and underneath."""
    def f(x, y, nx, ny):
        if nx > edge or ny > 0.8:
            return dark
        if nx < -0.5 and ny < 0.15:
            return light
        return mid
    return f


class Pix:
    def __init__(self, n: int = 64):
        self.n = n
        self.px: dict[tuple[int, int], str] = {}

    def set(self, x, y, c):
        if 0 <= x < self.n and 0 <= y < self.n:
            self.px[(int(x), int(y))] = c

    def ell(self, cx, cy, rx, ry, c):
        """Filled ellipse; c is a colour name or a shade function (x, y, nx, ny) -> colour."""
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if nx * nx + ny * ny <= 1.0:
                    self.set(x, y, c(x, y, nx, ny) if callable(c) else c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x, y = round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps)
            for o in range(w):
                self.set(x + (o if abs(y1 - y0) >= abs(x1 - x0) else 0), y + (o if abs(y1 - y0) < abs(x1 - x0) else 0), c)

    def path(self, pts, c, w=1):
        for a, b in zip(pts, pts[1:]):
            self.line(*a, *b, c, w)

    def tri(self, a, b, c, col):
        def side(p, q, r):
            return (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1])
        xs, ys = [p[0] for p in (a, b, c)], [p[1] for p in (a, b, c)]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            for x in range(int(min(xs)), int(max(xs)) + 1):
                pt = (x + 0.5, y + 0.5)
                d1, d2, d3 = side(pt, a, b), side(pt, b, c), side(pt, c, a)
                if not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0)):
                    if callable(col):          # shade by the position in the triangle's box (-1..1)
                        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
                        hw, hh = max(1, (max(xs) - min(xs)) / 2), max(1, (max(ys) - min(ys)) / 2)
                        self.set(x, y, col(x, y, (x + 0.5 - cx) / hw, (y + 0.5 - cy) / hh))
                    else:
                        self.set(x, y, col)

    def mirror_tri(self, a, b, c, col, cx=32):
        """A triangle and its mirror image across x = cx (ears, wings, horns)."""
        self.tri(a, b, c, col)
        m = lambda p: (2 * cx - p[0], p[1])
        self.tri(m(a), m(b), m(c), col)

    def finish(self):
        """Moonlit rim on dark fur (top/left edges), then a 1-pixel dark outline."""
        for (x, y), c in list(self.px.items()):
            if c in DARK and ((x - 1, y) not in self.px or (x, y - 1) not in self.px):
                self.px[(x, y)] = "wolf_1" if c != "wolf_0" else "wolf_2"
        edge = set()
        for (x, y) in self.px:
            for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if p not in self.px and 0 <= p[0] < self.n and 0 <= p[1] < self.n:
                    edge.add(p)
        for p in edge:
            self.px[p] = "night_0"
        return self

    def breath(self, split: int = 40) -> "Pix":
        """A second frame: everything above `split` sinks 1 pixel (the creature breathes out)."""
        out = Pix(self.n)
        for (x, y), c in self.px.items():
            if y >= split:
                out.px[(x, y)] = c
        for (x, y), c in self.px.items():
            if y < split:
                out.set(x, y + 1, c)
        return out

    def image(self) -> Image.Image:
        img = Image.new("RGBA", (self.n, self.n), (0, 0, 0, 0))
        for (x, y), c in self.px.items():
            h = PAL[c].lstrip("#")
            img.putpixel((x, y), (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255))
        return img
