"""Red as pixel art: one 32x32 sprite sheet for her three upbringings (Axe, Basket, Stray).

    python art/pixel/red_pixel.py        -> art/pixel/red_sheet.png (native 32 px frames)
                                            art/pixel/red_sheet_preview.png (8x, labelled, for looking at)

Rows = upbringings (bastion, hexweaver, trickster). Columns = frames: idle 1, idle 2 (breath), attack, block,
hurt, heal. Every pixel uses a colour from art/palette.json, and no smoothing anywhere (nearest-neighbour only).
The sprite is drawn in code from simple shapes, then given a 1-pixel dark outline, so it can be tweaked by
changing a number instead of repainting.
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).parent
PAL = {k: v for k, v in json.loads((HERE.parent / "palette.json").read_text(encoding="utf-8")).items()
       if not k.startswith("_")}
N = 32
CLASSES = ("bastion", "hexweaver", "trickster")
FRAMES = ("idle 1", "idle 2", "attack", "block", "hurt", "heal")


class Canvas:
    def __init__(self):
        self.px: dict[tuple[int, int], str] = {}

    def set(self, x, y, c):
        if 0 <= x < N and 0 <= y < N:
            self.px[(int(x), int(y))] = c

    def get(self, x, y):
        return self.px.get((x, y))

    def ellipse(self, cx, cy, rx, ry, c, shade=None):
        """Filled ellipse. shade(x, y, nx, ny) -> colour may pick a tone from the position (nx, ny in -1..1)."""
        for y in range(N):
            for x in range(N):
                nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if nx * nx + ny * ny <= 1.0:
                    self.set(x, y, shade(x, y, nx, ny) if shade else c)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            for o in range(w):
                self.set(x0 + (o if dx < -dy else 0), y0 + (o if dx >= -dy else 0), c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def outline(self, c="night_0"):
        """A 1-pixel dark border around everything drawn (4 neighbours), the classic sprite edge."""
        edge = set()
        for (x, y) in self.px:
            for ax, ay in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (ax, ay) not in self.px and 0 <= ax < N and 0 <= ay < N:
                    edge.add((ax, ay))
        for p in edge:
            self.px[p] = c


# ---------------------------------------------------------------------------------------------------------------
# Red's body. bx = body shift (lean), hy = head drop (breath), eyes = "open" | "shut"
# ---------------------------------------------------------------------------------------------------------------
def cloak(cv: Canvas, bx: int, stray: bool):
    for y in range(17, 27):                         # a short, round body under a big head (chibi, A-037)
        t = (y - 17) / 9
        x0, x1 = round(11 - 3 * t) + bx, round(20 + 3 * t) + bx
        for x in range(x0, x1 + 1):
            c = "red_1"
            if x >= x1 - 1:
                c = "red_0"                         # the side away from the moon
            elif x == x0 and 19 <= y <= 25:
                c = "red_2"                         # moonlit edge
            if y == 26 and (x - x0) % 3 == 2:
                c = "red_0"                         # folds at the hem
            cv.set(x, y, c)
    # the dress shows where the cloak parts at the front
    for y in range(20, 26):
        w = 1 + (y - 20) // 3
        for x in range(15 - w + bx, 16 + w + bx):
            cv.set(x, y, "light_1" if x >= 16 + bx else "light_0")
    if stray:                                       # patches sewn on by travelling players
        cv.rect(9 + bx, 22, 10 + bx, 23, "folk_1")
        cv.set(9 + bx, 22, "folk_2")
        cv.rect(20 + bx, 21, 21 + bx, 22, "wolf_1")


def boots(cv: Canvas, bx: int):
    cv.rect(12 + bx, 27, 14 + bx, 28, "folk_3")
    cv.rect(17 + bx, 27, 19 + bx, 28, "folk_3")
    cv.set(12 + bx, 27, "folk_2")
    cv.set(17 + bx, 27, "folk_2")


def head(cv: Canvas, bx: int, hy: int, eyes: str, stray: bool):
    hy += 4                                         # the head sits low on the short body
    cx, cy = 15.5 + bx, 8.5 + hy

    def hood(x, y, nx, ny):
        if nx > 0.55:
            return "red_0"
        if nx < -0.35 and ny < -0.2:
            return "red_2"
        return "red_1"
    cv.ellipse(cx, cy, 7.2, 6.6, None, hood)
    cv.set(21 + bx, 2 + hy, "red_1")                # the hood's little tip, blown back
    cv.set(22 + bx, 1 + hy, "red_0")
    # face
    cv.ellipse(cx, cy + 1.8, 4.6, 3.8, None, lambda x, y, nx, ny: "folk_1" if nx > 0.6 else "folk_0")
    # hair: a fringe under the hood, jagged at the bottom
    for x in range(12 + bx, 20 + bx):
        cv.set(x, 7 + hy, "folk_3")
    for x in (12, 14, 16, 18, 19):
        cv.set(x + bx, 8 + hy, "folk_3")
    # eyes and cheeks
    if eyes == "open":
        for x in (14, 17):
            cv.set(x + bx, 10 + hy, "night_0")
            cv.set(x + bx, 11 + hy, "night_0")
    else:                                           # squeezed shut (hurt)
        cv.set(13 + bx, 10 + hy, "night_0"); cv.set(14 + bx, 11 + hy, "night_0")
        cv.set(18 + bx, 10 + hy, "night_0"); cv.set(17 + bx, 11 + hy, "night_0")
    if stray:                                       # the scarf over her mouth: only her eyes show
        for y in (12, 13):
            for x in range(12 + bx, 20 + bx):
                cv.set(x, y + hy, "wolf_0" if x < 18 + bx else "night_1")
        cv.set(20 + bx, 13 + hy, "wolf_0")
    else:
        cv.set(13 + bx, 12 + hy, "red_2")
        cv.set(18 + bx, 12 + hy, "red_2")
        cv.set(15 + bx, 13 + hy, "red_0")           # a small mouth
    # the bow that ties the hood
    cv.set(15 + bx, 14 + hy, "red_0")
    cv.set(16 + bx, 14 + hy, "red_0")


def hands(cv: Canvas, left, right):
    for (x, y) in (left, right):
        if x is not None:
            cv.set(x, y, "folk_0")
            cv.set(x, y + 1, "folk_1")


# ---------------------------------------------------------------------------------------------------------------
# What each upbringing carries
# ---------------------------------------------------------------------------------------------------------------
def axe(cv: Canvas, hand, tip, head_at, facing=1):
    """A woodcutter's axe: a wooden haft from the hand to the tip, an iron head near the tip."""
    cv.line(hand[0], hand[1], tip[0], tip[1], "folk_2")
    hx, hy = head_at
    cv.rect(hx, hy, hx + 2 * facing if facing > 0 else hx, hy + 3, "wolf_1") if facing > 0 else cv.rect(hx - 2, hy, hx, hy + 3, "wolf_1")
    edge = hx + 2 * facing
    for y in range(hy - 1, hy + 5):
        cv.set(edge + facing, y, "light_0")         # the bright cutting edge
    cv.set(edge, hy, "wolf_2")


def basket(cv: Canvas, x, y):
    """Grandmother's basket: woven body, a cloth on top, a sprig of something green poking out."""
    for yy in range(y, y + 4):
        for xx in range(x, x + 6):
            cv.set(xx, yy, "folk_2" if (xx + yy) % 2 else "folk_1")
    cv.rect(x, y - 1, x + 5, y - 1, "folk_0")       # the cloth
    cv.set(x + 4, y - 2, "poison")                  # a sprig of herbs
    cv.set(x + 4, y - 3, "heal")
    cv.line(x, y - 1, x + 1, y - 4, "folk_3")       # the handle arch
    cv.line(x + 2, y - 5, x + 3, y - 5, "folk_3")
    cv.line(x + 4, y - 4, x + 5, y - 1, "folk_3")


def knife(cv: Canvas, hand, dx, dy, n=3):
    x, y = hand
    for i in range(1, n + 1):
        cv.set(x + dx * i, y + dy * i, "light_0" if i > 1 else "wolf_2")


def bow(cv: Canvas, hand, drawn=False, arrow=True):
    """The Huntsman's bow (A-054): a wooden curve held in front of her, the string behind it, maybe an arrow."""
    x, y = hand
    bend = 3 if drawn else 2
    for dy in range(-6, 7):
        bx = x + 2 + round(bend * (1 - (dy / 6) ** 2))      # the curved limb, bulging toward the Wolf
        cv.set(bx, y + dy, "folk_2" if abs(dy) < 5 else "folk_1")
    sx = x - (1 if drawn else 0)                              # the string, pulled back when she draws
    for dy in range(-5, 6):
        cv.set(sx + (0 if abs(dy) > 2 else 0), y + dy, "light_1")
    if arrow:
        for ax in range(sx, x + 8):
            cv.set(ax, y, "folk_1")
        cv.set(x + 8, y, "light_0"); cv.set(x + 7, y - 1, "light_0"); cv.set(x + 7, y + 1, "light_0")
        cv.set(sx, y - 1, "red_1"); cv.set(sx, y + 1, "red_1")         # red fletching


def quiver(cv: Canvas, bx: int):
    """Arrows peeking over her left shoulder."""
    for k in range(3):
        cv.set(8 + bx + k, 8 - k, "folk_1"); cv.set(8 + bx + k, 7 - k, "light_0")


def sparkle(cv: Canvas, x, y, c="heal"):
    for ax, ay in ((x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
        cv.set(ax, ay, c)
    cv.set(x, y, "light_0")


def frame(cls: str, f: str) -> Canvas:
    cv = Canvas()
    stray = cls == "trickster"
    bx = {"attack": 1, "hurt": -1}.get(f, 0)
    hy = {"idle 2": 1, "hurt": 1}.get(f, 0)
    cloak(cv, bx, stray)
    boots(cv, bx)
    head(cv, bx, hy, "shut" if f == "hurt" else "open", stray)
    L, R = (10 + bx, 22), (21 + bx, 22)             # hand spots
    if f == "block":
        L, R = (13 + bx, 21), (18 + bx, 21)         # arms pulled in, guarding
    if cls == "bastion":
        if f == "attack":                           # swung high and forward, the blade biting down
            hx, hy0 = R[0], R[1]
            cv.line(hx, hy0, hx + 5, hy0 - 7, "folk_2")
            cv.rect(hx + 4, hy0 - 9, hx + 6, hy0 - 7, "wolf_1")
            cv.set(hx + 4, hy0 - 9, "wolf_2")
            for x in range(hx + 3, hx + 8):
                cv.set(x, hy0 - 6, "light_0")       # the bright edge, facing the Wolf
            for x, y in ((hx + 7, hy0 - 10), (hx + 8, hy0 - 9), (hx + 8, hy0 - 11)):
                cv.set(x, y, "light_1")             # a whoosh
        elif f == "block":
            cv.line(10 + bx, 20, 22 + bx, 20, "folk_2")      # the haft held across, like a bar
            cv.rect(8 + bx, 18, 10 + bx, 22, "wolf_1")
            for y in range(17, 24):
                cv.set(7 + bx, y, "light_0")
        elif f == "hurt":
            axe(cv, (R[0], R[1] + 1), (R[0] + 4, R[1] + 6), (R[0] + 3, R[1] + 3))
        else:                                       # resting on her shoulder
            axe(cv, (R[0], R[1]), (R[0] + 3, R[1] - 9), (R[0] + 2, R[1] - 9))
    elif cls == "hexweaver":
        if f == "block":
            basket(cv, 12 + bx, 22)
        else:
            basket(cv, 5 + bx + (1 if f == "attack" else 0), 22 + (1 if f == "hurt" else 0))
        if f == "attack":                           # a little brew flung toward the Wolf
            cv.set(R[0] + 3, R[1] - 3, "poison"); cv.set(R[0] + 4, R[1] - 3, "poison")
            cv.set(R[0] + 3, R[1] - 4, "light_0"); cv.set(R[0] + 5, R[1] - 5, "poison")
            cv.set(R[0] + 6, R[1] - 6, "heal")
    else:                                           # A-054: the Huntsman carries a bow (was the Stray's knife)
        quiver(cv, bx)
        if f == "attack":
            bow(cv, (R[0], R[1] - 2), drawn=True)
        elif f == "block":
            bow(cv, (R[0] + 1, R[1] - 2), arrow=False)
        elif f == "hurt":
            bow(cv, (R[0], R[1] + 1), arrow=False)
        else:
            bow(cv, (R[0], R[1] - 1))
    hands(cv, L, R)
    if f == "heal":
        sparkle(cv, 5, 8); sparkle(cv, 26, 5); sparkle(cv, 27, 20, "heal")
    cv.outline()
    if f == "hurt":                                 # a red flash along her outline
        for p, c in list(cv.px.items()):
            if c == "night_0" and p[0] <= 12:
                cv.px[p] = "red_0"
    return cv


def to_image(cv: Canvas) -> Image.Image:
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    for (x, y), c in cv.px.items():
        h = PAL[c].lstrip("#")
        img.putpixel((x, y), (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255))
    return img


def main():
    sheet = Image.new("RGBA", (N * len(FRAMES), N * len(CLASSES)), (0, 0, 0, 0))
    for r, cls in enumerate(CLASSES):
        for c, f in enumerate(FRAMES):
            sheet.paste(to_image(frame(cls, f)), (c * N, r * N))
    sheet.save(HERE / "red_sheet.png")
    # a big labelled preview on the night colour
    s, pad, top, left = 8, 8, 28, 96
    W, H = left + len(FRAMES) * (N * s + pad), top + len(CLASSES) * (N * s + pad)
    prev = Image.new("RGBA", (W, H), PAL["night_1"])
    d = ImageDraw.Draw(prev)
    names = {"bastion": "Woodcutter", "hexweaver": "Witch", "trickster": "Huntsman"}
    for c, f in enumerate(FRAMES):
        d.text((left + c * (N * s + pad) + 4, 8), f, fill=PAL["wolf_eye_1"])
    for r, cls in enumerate(CLASSES):
        d.text((8, top + r * (N * s + pad) + N * s // 2), names[cls], fill=PAL["wolf_eye_1"])
        for c in range(len(FRAMES)):
            x, y = left + c * (N * s + pad), top + r * (N * s + pad)
            d.rectangle([x, y, x + N * s - 1, y + N * s - 1], fill=PAL["forest_0"])
            prev.alpha_composite(sheet.crop((c * N, r * N, c * N + N, r * N + N)).resize((N * s, N * s), Image.NEAREST), (x, y))
    prev.save(HERE / "red_sheet_preview.png")
    print("wrote", HERE / "red_sheet.png", "and", HERE / "red_sheet_preview.png")


if __name__ == "__main__":
    main()
