"""The beasts, elites and rivals as 64x64 pixel art, facing Red like Greymaw does (drawn at 1.5x in the game).

    python art/pixel/creatures_pixel.py   -> art/pixel/creatures_sheet.png (2 columns: idle, breath; one row each)
                                             art/pixel/creatures_sheet.json (id -> row, read by web/src/pixelwolf.js)
                                             art/pixel/creatures_preview.png (6x, labelled)

Ids match engine/data/beasts.json (beasts and elites) and "rival_<archetype>" (engine/data/rivals.json).
Only palette colours. Beast eyes glow amber like every pair of eyes in this forest; the Hag's Cat is the green one.
"""
from __future__ import annotations

import json

from PIL import Image, ImageDraw

from pix import HERE, PAL, Pix, shade


def glow_eye(p: Pix, x, y, w=2, h=2, c="wolf_eye_0", pupil=None):
    p.rect(x, y, x + w - 1, y + h - 1, c)
    p.set(x, y, "wolf_eye_1")
    if pupil:
        for yy in range(y, y + h):
            p.set(pupil, yy, "night_0")


# ---------------------------------------------------------------------------------------------- beasts (roam)
def briar_boar(p: Pix):
    fur = shade("folk_1", "folk_2", "folk_3")
    p.rect(17, 54, 22, 61, "folk_3"); p.rect(42, 54, 47, 61, "folk_3")          # legs
    p.rect(17, 61, 22, 62, "night_1"); p.rect(42, 61, 47, 62, "night_1")        # hooves
    p.ell(32, 46, 25, 13, fur)
    p.mirror_tri((17, 31), (25, 28), (16, 21), "folk_3")                          # ears
    p.ell(32, 38, 14, 12, fur)
    for x in range(10, 56, 5):                                                  # the bramble mane on his back
        p.line(x, 33 - (x % 3), x + 5, 31 + (x % 4), "forest_1", 2)
        p.set(x + 2, 30 - (x % 3), "forest_2")
    p.ell(32, 45, 7, 5, shade("folk_0", "folk_1", "folk_2"))                    # snout
    p.rect(29, 45, 30, 46, "night_0"); p.rect(34, 45, 35, 46, "night_0")
    p.tri((24, 48), (27, 48), (22, 39), "folk_0"); p.tri((37, 48), (40, 48), (42, 39), "folk_0")   # tusks
    p.line(22, 33, 28, 36, "night_0"); p.line(42, 33, 36, 36, "night_0")          # brows
    glow_eye(p, 25, 36); glow_eye(p, 37, 36)


def lantern_magpie(p: Pix):
    p.line(2, 57, 62, 55, "folk_3", 3)                                           # the branch
    p.rect(30, 50, 34, 62, "night_1"); p.set(31, 60, "block"); p.set(33, 61, "block")    # tail
    p.ell(32, 40, 11, 14, lambda x, y, nx, ny: "light_0" if ny > 0.05 and abs(nx) < 0.65 else "night_1")
    p.mirror_tri((22, 30), (25, 52), (15, 49), "night_0")                         # folded wings
    for y in (44, 47, 50):
        p.set(18, y, "block"); p.set(46, y, "block")                            # the blue sheen
    p.rect(25, 34, 26, 44, "light_0"); p.rect(38, 34, 39, 44, "light_0")        # white shoulder patches
    p.ell(32, 23, 8, 7, "night_1")
    glow_eye(p, 28, 21, 2, 2, "wolf_eye_1"); glow_eye(p, 35, 21, 2, 2, "wolf_eye_1")
    p.tri((30, 26), (34, 26), (32, 31), "wolf_1")
    p.line(32, 31, 47, 37, "wolf_2")                                            # string from its beak...
    p.rect(45, 38, 51, 47, "wolf_0")                                            # ...to its lantern
    p.rect(46, 39, 50, 46, "wolf_eye_0"); p.rect(47, 41, 49, 44, "wolf_eye_1")
    p.rect(26, 54, 28, 56, "folk_2"); p.rect(36, 54, 38, 56, "folk_2")          # feet on the branch


def thistle_stag(p: Pix):
    fur = shade("folk_1", "folk_2", "folk_3")
    p.rect(23, 56, 26, 63, "folk_3"); p.rect(38, 56, 41, 63, "folk_3")
    p.ell(32, 54, 17, 9, fur)
    for s in (-1, 1):                                                           # antlers with thistle heads
        bx = 32 + s * 5
        p.path([(bx, 26), (32 + s * 11, 14), (32 + s * 13, 4)], "folk_0", 2)
        p.line(32 + s * 9, 17, 32 + s * 18, 13, "folk_1", 2)
        p.line(32 + s * 12, 10, 32 + s * 7, 5, "folk_1")
        for tx, ty in ((32 + s * 13, 3), (32 + s * 19, 12), (32 + s * 7, 4)):
            p.ell(tx, ty, 2.2, 2.2, "forest_2"); p.set(tx, ty - 1, "light_1"); p.set(tx - 1, ty - 2, "light_0")
    p.mirror_tri((24, 30), (27, 34), (15, 27), "folk_2")                          # ears
    p.ell(32, 36, 8, 11, fur)
    p.ell(32, 44, 5, 4, shade("light_0", "folk_0", "folk_1"))
    p.rect(31, 44, 33, 45, "night_0")
    for y in range(47, 54, 2):
        p.line(29, y, 35, y, "folk_0")                                          # pale throat fur
    glow_eye(p, 27, 35); glow_eye(p, 36, 35)


# ---------------------------------------------------------------------------------------------- elites
def grey_gander(p: Pix):
    p.rect(23, 59, 27, 61, "wolf_eye_0"); p.rect(37, 59, 41, 61, "wolf_eye_0")  # big orange feet
    feather = shade("light_0", "wolf_2", "wolf_1")
    p.mirror_tri((20, 44), (3, 20), (24, 34), feather)                            # wings thrown up, hissing
    for k in range(3):
        p.line(6 + k * 4, 24 + k * 3, 20, 42, "light_1"); p.line(58 - k * 4, 24 + k * 3, 44, 42, "light_1")
    p.ell(32, 50, 18, 11, feather)
    p.rect(28, 20, 36, 44, "wolf_2"); p.rect(31, 24, 33, 44, "light_0")       # the long neck
    p.ell(32, 16, 8, 7, feather)
    glow_eye(p, 27, 14, 2, 2, "wolf_eye_0"); glow_eye(p, 36, 14, 2, 2, "wolf_eye_0")
    p.line(25, 12, 29, 13, "night_0"); p.line(39, 12, 35, 13, "night_0")
    p.tri((27, 19), (37, 19), (32, 28), "wolf_eye_0"); p.rect(31, 23, 33, 23, "night_0")   # beak, open
    p.set(32, 25, "red_0")


def old_badger(p: Pix):
    p.ell(32, 51, 23, 12, shade("wolf_2", "wolf_1", "wolf_0"))
    for (x, y) in ((16, 48), (22, 53), (44, 47), (48, 54), (30, 58)):
        p.set(x, y, "light_1")                                                  # grizzled with age
    for cx in (18, 46):                                                         # big digging claws
        p.ell(cx, 60, 6, 3, "night_1")
        for k in range(-2, 3, 2):
            p.set(cx + k, 62, "light_0")
    p.ell(21, 26, 3.5, 3.5, "light_1"); p.ell(43, 26, 3.5, 3.5, "light_1")      # ears
    p.ell(32, 36, 13, 11, lambda x, y, nx, ny: "night_0" if 0.3 < abs(nx) < 0.75 else "light_0" if abs(nx) <= 0.3 else "wolf_2")
    p.ell(32, 44, 5, 4, "light_0")
    p.rect(30, 45, 34, 47, "night_0")
    glow_eye(p, 25, 36); glow_eye(p, 37, 36)


def crow_court(p: Pix):
    p.line(1, 52, 63, 49, "folk_3", 3)
    for cx, cy, s, crown in ((14, 38, 0.95, False), (50, 37, 0.95, False), (32, 30, 1.25, True)):
        p.rect(int(cx - 2 * s), int(cy + 7 * s), int(cx + 2 * s), int(cy + 12 * s), "night_1")   # tail
        p.ell(cx, cy, 6.5 * s, 9 * s, "night_1")
        p.set(int(cx - 4 * s), int(cy + 2 * s), "block"); p.set(int(cx + 4 * s), int(cy + 3 * s), "block")
        p.ell(cx, cy - 9 * s, 5 * s, 4.5 * s, "night_1")
        p.tri((cx - 1.5 * s, cy - 8 * s), (cx + 1.5 * s, cy - 8 * s), (cx, cy - 3 * s), "wolf_1")
        p.set(int(cx - 2 * s), int(cy - 10 * s), "wolf_eye_1"); p.set(int(cx + 2 * s), int(cy - 10 * s), "wolf_eye_1")
        if crown:                                                               # the court's king
            for k in (-3, 0, 3):
                p.rect(int(cx + k), int(cy - 16 * s), int(cx + k), int(cy - 15 * s), "wolf_eye_0")
            p.rect(int(cx - 3), int(cy - 14 * s), int(cx + 3), int(cy - 14 * s), "wolf_eye_0")


def mire_toad(p: Pix):
    skin = shade("forest_2", "forest_1", "forest_0")
    p.ell(18, 60, 6, 3, "forest_2"); p.ell(46, 60, 6, 3, "forest_2")
    p.ell(32, 47, 27, 14, skin)
    p.ell(32, 54, 15, 7, shade("folk_0", "folk_1", "folk_2"))                   # pale belly
    for (x, y) in ((14, 42), (20, 38), (45, 39), (50, 44), (26, 36), (39, 35), (10, 48), (55, 49)):
        p.set(x, y, "poison"); p.set(x + 1, y, "forest_2")                      # warts
    p.ell(20, 34, 6.5, 5.5, skin); p.ell(44, 34, 6.5, 5.5, skin)                # bulging eyes
    glow_eye(p, 17, 32, 6, 3, "wolf_eye_0"); glow_eye(p, 41, 32, 6, 3, "wolf_eye_0")
    p.rect(17, 33, 22, 33, "night_0"); p.rect(41, 33, 46, 33, "night_0")       # flat pupils
    p.path([(12, 44), (22, 47), (32, 48), (42, 47), (52, 44)], "night_0")      # a wide, wide mouth


def stone_ram(p: Pix):
    stone = shade("light_1", "wolf_1", "wolf_0")
    p.rect(20, 56, 24, 62, "wolf_0"); p.rect(40, 56, 44, 62, "wolf_0")
    p.ell(32, 51, 21, 11, stone)
    for (x0, y0, x1, y1) in ((14, 48, 19, 53), (40, 46, 46, 51), (28, 55, 33, 59)):
        p.line(x0, y0, x1, y1, "night_1")                                       # cracks
    p.ell(22, 43, 4, 2, "forest_2"); p.ell(44, 42, 5, 2, "forest_2")            # moss
    for s, hx in ((-1, 17), (1, 47)):                                           # curled horns, ringed
        for y in range(18, 44):
            for x in range(hx - 9, hx + 10):
                d = ((x - hx) ** 2 + (y - 30) ** 2) ** 0.5
                if 3.5 <= d <= 8.5 and not (s * (x - hx) > 0 and y > 31):
                    p.set(x, y, "light_1" if int(d * 1.3 + (x + y) * 0.2) % 2 else "wolf_2")
    p.ell(32, 31, 9, 12, shade("light_0", "light_1", "wolf_1"))           # a long pale face between the horns
    p.ell(32, 40, 6, 5, shade("light_0", "light_1", "wolf_1"))
    p.set(30, 41, "night_0"); p.set(34, 41, "night_0"); p.line(30, 44, 34, 44, "wolf_0")
    p.line(24, 26, 29, 28, "night_0"); p.line(40, 26, 35, 28, "night_0")
    glow_eye(p, 26, 29, 3, 2, pupil=27); glow_eye(p, 36, 29, 3, 2, pupil=37)


def moth_queen(p: Pix):
    p.ell(20, 46, 11, 10, shade("folk_1", "folk_2", "folk_3")); p.ell(44, 46, 11, 10, shade("folk_1", "folk_2", "folk_3"))
    p.ell(16, 26, 15, 12, shade("folk_0", "folk_1", "folk_2")); p.ell(48, 26, 15, 12, shade("folk_0", "folk_1", "folk_2"))
    for cx in (15, 49):                                                          # eye spots on the wings
        p.ell(cx, 26, 5.5, 5.5, "folk_3"); p.ell(cx, 26, 3.5, 3.5, "wolf_eye_0"); p.rect(cx - 1, 25, cx, 26, "night_0")
        p.set(cx - 2, 24, "wolf_eye_1")
    for (x, y) in ((17, 48), (21, 51), (43, 48), (47, 51)):
        p.set(x, y, "light_1")
    p.ell(32, 38, 5, 16, lambda x, y, nx, ny: "light_1" if y % 3 == 0 else "folk_3")   # the furry body
    p.ell(32, 20, 5.5, 4.5, "folk_2")
    glow_eye(p, 28, 19, 2, 3, "wolf_eye_1"); glow_eye(p, 35, 19, 2, 3, "wolf_eye_1")
    for s in (-1, 1):                                                            # feathery antennae
        p.line(32 + s * 2, 16, 32 + s * 10, 4, "folk_1")
        for k in range(1, 5):
            p.set(32 + s * (2 + k * 2) + s, 16 - k * 3, "folk_0")
    for k in (-2, 0, 2):
        p.set(32 + k, 14, "light_0")                                            # a pale crown


def briar_bear(p: Pix):
    fur = shade("folk_2", "folk_3", "night_1")
    p.ell(32, 50, 26, 15, fur)
    for cx in (19, 45):
        p.ell(cx, 60, 7, 3, "folk_3")
        for k in (-3, -1, 1, 3):
            p.set(cx + k, 62, "light_0")
    p.ell(19, 18, 4.5, 4.5, fur); p.ell(45, 18, 4.5, 4.5, fur)
    p.ell(19, 18, 2, 2, "folk_2"); p.ell(45, 18, 2, 2, "folk_2")
    p.ell(32, 29, 14, 12, fur)
    p.ell(32, 35, 7, 5, shade("folk_0", "folk_1", "folk_2"))
    p.rect(30, 32, 34, 33, "night_0"); p.line(29, 38, 35, 38, "night_0")
    p.line(23, 25, 28, 27, "night_0"); p.line(41, 25, 36, 27, "night_0")
    glow_eye(p, 26, 27); glow_eye(p, 37, 27)
    p.path([(6, 45), (14, 41), (22, 46), (32, 42), (42, 46), (50, 41), (58, 45)], "forest_1", 2)   # brambles
    for (x, y) in ((10, 42), (18, 43), (27, 43), (37, 44), (46, 43), (54, 42)):
        p.set(x, y - 2, "forest_2"); p.set(x, y + 2, "light_1")


def barn_owl(p: Pix):
    wing = shade("folk_1", "folk_2", "folk_3")
    p.mirror_tri((18, 34), (6, 58), (21, 56), wing)
    p.ell(32, 44, 15, 18, wing)
    for (x, y) in ((22, 40), (42, 41), (25, 52), (39, 53), (32, 60)):
        p.set(x, y, "folk_3")
    p.ell(32, 48, 9, 11, shade("light_0", "folk_0", "folk_1"))
    for (x, y) in ((29, 45), (35, 47), (31, 52), (34, 41)):
        p.set(x, y, "folk_1")
    p.ell(32, 22, 15, 11, wing)
    p.ell(26, 27, 8, 9, "folk_2"); p.ell(38, 27, 8, 9, "folk_2")                # the heart-shaped face
    p.ell(26, 27, 6.5, 7.5, "folk_0"); p.ell(38, 27, 6.5, 7.5, "folk_0")
    p.ell(26, 27, 3, 3, "night_0"); p.ell(38, 27, 3, 3, "night_0")
    p.set(25, 26, "light_0"); p.set(37, 26, "light_0")
    p.tri((31, 30), (34, 30), (32, 36), "folk_2")
    p.rect(26, 61, 29, 62, "folk_3"); p.rect(35, 61, 38, 62, "folk_3")


def hag_cat(p: Pix):
    p.path([(46, 52), (55, 42), (51, 32), (57, 24), (55, 20)], "night_1", 3)   # a crooked tail
    p.ell(32, 49, 19, 12, "night_1")
    for x in range(16, 46, 4):
        p.tri((x, 40), (x + 3, 40), (x + 1, 36), "night_1")                     # fur standing up
    p.ell(22, 60, 5, 3, "night_1"); p.ell(42, 60, 5, 3, "night_1")
    p.mirror_tri((21, 26), (28, 22), (20, 11), "night_1")
    p.mirror_tri((23, 23), (26, 22), (22, 15), "night_0")
    p.ell(32, 30, 11, 9, "night_1")
    glow_eye(p, 24, 28, 4, 3, "poison", pupil=26); glow_eye(p, 36, 28, 4, 3, "poison", pupil=37)
    p.set(32, 33, "wolf_1")
    for s in (-1, 1):                                                           # whiskers
        p.line(32 + s * 5, 34, 32 + s * 15, 32, "light_1"); p.line(32 + s * 5, 35, 32 + s * 15, 36, "light_1")
    p.rect(31, 39, 33, 40, "wolf_eye_0")                                        # a little bell
    p.set(32, 40, "folk_3")


# ---------------------------------------------------------------------------------------------- rivals (people)
def person(p: Pix, coat, coat_dark, face_y=22):
    """A chibi grown-up: a long coat and a big head, like Red but taller."""
    for y in range(32, 62):
        t = (y - 32) / 29
        x0, x1 = round(22 - 6 * t), round(42 + 6 * t)
        for x in range(x0, x1 + 1):
            p.set(x, y, coat_dark if x > x1 - 3 else coat)
    p.rect(24, 61, 29, 62, "folk_3"); p.rect(35, 61, 40, 62, "folk_3")
    p.ell(32, face_y, 10.5, 10, shade("folk_0", "folk_0", "folk_1", 0.6))


def rival_gamekeeper(p: Pix):
    p.line(53, 63, 55, 8, "folk_2", 2)                                          # the boar spear
    p.tri((52, 9), (58, 9), (55, 1), "light_0"); p.line(51, 12, 59, 12, "wolf_1")
    person(p, "forest_1", "forest_0")
    p.rect(22, 44, 42, 46, "folk_3")                                            # belt with snares
    for x in (25, 31, 37):
        p.ell(x, 49, 2, 2, "light_1"); p.set(x, 49, "forest_1")
    p.ell(32, 14, 12, 5, shade("folk_1", "folk_2", "folk_3"))                   # flat cap
    p.rect(20, 17, 44, 18, "folk_3")
    p.rect(26, 21, 28, 22, "night_0"); p.rect(36, 21, 38, 22, "night_0")
    p.path([(25, 27), (29, 26), (32, 27), (35, 26), (39, 27)], "folk_3", 2)     # the moustache
    p.ell(54, 35, 3, 3, "folk_0")                                               # his hand on the spear


def rival_hedge_witch(p: Pix):
    person(p, "folk_2", "folk_3")
    p.tri((18, 30), (46, 30), (36, 0), "folk_3")                               # a tall pointed hood
    p.ell(32, 22, 13, 12, shade("folk_2", "folk_2", "folk_3"))
    p.ell(32, 24, 9, 9, shade("folk_0", "folk_0", "folk_1", 0.6))
    for (a, b) in (((22, 10), (16, 4)), ((40, 8), (46, 3)), ((26, 6), (24, 0)), ((43, 18), (50, 14))):
        p.line(*a, *b, "folk_3"); p.set(b[0], b[1], "forest_2")                 # twigs in her hood
    for y in range(24, 34):
        p.set(23, y, "light_1"); p.set(41, y, "light_1")                        # grey hair
    p.rect(27, 23, 29, 24, "night_0"); p.rect(35, 23, 37, 24, "night_0")
    p.set(32, 27, "folk_1"); p.line(29, 30, 35, 30, "folk_2")
    p.rect(44, 42, 48, 50, "poison"); p.rect(45, 39, 47, 41, "forest_2")       # the green bottle
    p.set(45, 43, "light_0"); p.rect(45, 38, 47, 38, "folk_1")
    p.ell(43, 47, 2.5, 2.5, "folk_0")


def rival_toll_keeper(p: Pix):
    p.line(10, 63, 9, 6, "folk_3", 2)                                           # a lantern on a pole
    p.line(9, 6, 16, 6, "folk_3"); p.line(16, 6, 16, 10, "wolf_1")
    p.rect(13, 11, 19, 19, "wolf_0"); p.rect(14, 12, 18, 18, "wolf_eye_0"); p.rect(15, 14, 17, 16, "wolf_eye_1")
    person(p, "wolf_1", "wolf_0")
    for k, x in enumerate(range(23, 42, 3)):                                    # a string of coins
        p.ell(x, 38 + abs(k - 3), 1.5, 1.5, "wolf_eye_0")
    p.ell(32, 13, 17, 4, "night_1")                                             # a wide-brimmed hat
    p.ell(32, 10, 9, 6, "night_1")
    p.rect(27, 21, 28, 22, "night_0"); p.set(27, 21, "light_1")                # one eye...
    p.line(39, 20, 43, 15, "night_0"); p.ell(37, 22, 2.6, 2.3, "night_0")      # ...and a patch over the other
    p.line(28, 28, 36, 28, "folk_2")
    p.ell(10, 40, 3, 3, "folk_0")


def npc_mother(p: Pix):
    """Red's mother at the cottage door: a brown dress, a white apron, a kerchief, a warm smile."""
    person(p, "folk_2", "folk_3", face_y=21)
    for y in range(36, 60):                                                     # the apron
        w = 6 + (y - 36) // 5
        for x in range(32 - w, 32 + w):
            p.set(x, y, "light_0" if x < 34 else "light_1")
    p.line(24, 36, 40, 36, "light_1")                                           # apron strings
    p.ell(32, 13, 12.5, 7.5, shade("forest_2", "forest_1", "forest_0"))         # the kerchief (green)
    for x in range(21, 44, 2):
        p.set(x, 19, "light_0")                                                 # its frill
    p.rect(20, 18, 22, 27, "folk_3"); p.rect(42, 18, 44, 27, "folk_3")         # hair at the sides
    p.line(26, 22, 28, 21, "night_0"); p.line(28, 21, 29, 22, "night_0")       # kind, smiling eyes
    p.line(35, 22, 36, 21, "night_0"); p.line(36, 21, 38, 22, "night_0")
    p.set(25, 25, "red_2"); p.set(39, 25, "red_2")                             # rosy cheeks
    p.line(30, 27, 34, 27, "folk_2"); p.set(29, 26, "folk_2"); p.set(35, 26, "folk_2")    # the smile
    p.ell(22, 44, 3, 3, "folk_0"); p.ell(42, 44, 3, 3, "folk_0")               # hands folded at the apron


# ---------------------------------------------------------------------------------------------- the friendly folk (A-051)
def npc_lamplighter(p: Pix):
    """An old lamplighter in a long night-blue coat, a tall hat, a lit pole lantern."""
    p.line(51, 63, 50, 4, "folk_3", 2)                                          # the pole
    p.line(50, 4, 56, 4, "folk_3"); p.line(56, 4, 56, 8, "wolf_1")
    p.rect(53, 9, 59, 17, "wolf_0"); p.rect(54, 10, 58, 16, "wolf_eye_0"); p.rect(55, 12, 57, 14, "wolf_eye_1")
    person(p, "night_1", "night_0")
    p.rect(22, 44, 42, 45, "wolf_1")                                            # a belt
    p.ell(32, 21, 10.5, 10, shade("folk_0", "folk_0", "folk_1", 0.6))
    p.rect(24, 4, 40, 12, "night_1"); p.rect(20, 12, 44, 13, "night_0")         # tall hat and brim
    p.rect(24, 10, 40, 11, "wolf_eye_0")                                        # its band
    for y in range(22, 32):
        p.set(22, y, "light_1"); p.set(42, y, "light_1")                        # white sideburns
    p.rect(27, 20, 28, 21, "night_0"); p.rect(36, 20, 37, 21, "night_0")
    p.path([(27, 27), (32, 30), (37, 27)], "light_1", 2)                        # a white beard
    p.ell(50, 36, 3, 3, "folk_0")


def npc_beekeeper(p: Pix):
    """A round beekeeper in a straw hat with a veil, holding a skep hive; bees about."""
    person(p, "folk_1", "folk_2")
    p.ell(32, 22, 10.5, 10, shade("folk_0", "folk_0", "folk_1", 0.6))
    p.ell(32, 12, 16, 4, shade("wolf_eye_1", "wolf_eye_0", "folk_2"))          # wide straw hat
    p.ell(32, 9, 8, 5, shade("wolf_eye_1", "wolf_eye_0", "folk_2"))
    for x in range(18, 47, 2):                                                  # the veil, see-through
        for y in range(15, 30, 2):
            if abs(x - 32) > 7 or y > 26:
                p.set(x, y, "light_1")
    p.rect(27, 21, 28, 22, "night_0"); p.rect(36, 21, 37, 22, "night_0")
    p.line(29, 26, 35, 26, "red_0")
    p.ell(46, 46, 8, 7, shade("wolf_eye_1", "wolf_eye_0", "folk_2"))            # the skep hive
    for y in (42, 45, 48, 51):
        p.line(39, y, 53, y, "folk_2")
    p.rect(45, 49, 47, 51, "night_0")
    for (x, y) in ((54, 30), (58, 36), (12, 34), (50, 24)):                     # bees
        p.set(x, y, "wolf_eye_0"); p.set(x + 1, y, "night_0"); p.set(x, y - 1, "light_0")
    p.ell(40, 46, 3, 3, "folk_0")


def npc_crow(p: Pix):
    """The Crow Who Counts: a big crow on a stump, counting pebbles with one foot."""
    p.rect(14, 50, 50, 63, "folk_3"); p.rect(14, 50, 18, 63, "folk_2")            # the stump
    p.ell(32, 50, 18, 4, "folk_2"); p.ell(32, 50, 12, 2.5, "folk_1")
    p.ell(30, 34, 12, 13, shade("wolf_1", "night_1", "night_0"))                # body
    p.ell(36, 20, 8, 7, shade("wolf_1", "night_1", "night_0"))                  # head
    p.tri((42, 18), (42, 24), (53, 22), "wolf_1"); p.line(43, 22, 52, 22, "night_0")   # beak
    p.ell(38, 18, 2, 2, "light_0"); p.set(38, 18, "night_0"); p.set(39, 17, "wolf_eye_1")
    p.tri((16, 30), (24, 40), (8, 46), "night_1")                               # tail feathers
    for x in (26, 32):
        p.line(x, 46, x, 50, "wolf_eye_0")
    for k, x in enumerate((20, 25, 40, 45)):                                    # the counted pebbles
        p.ell(x, 48, 1.5, 1.2, "light_1" if k % 2 else "wolf_2")


def npc_apprentice(p: Pix):
    """The woodcutter's apprentice: a young lad in a green tunic with a small axe and a cap."""
    person(p, "forest_1", "forest_0", face_y=24)
    p.rect(22, 46, 42, 47, "folk_3")
    p.ell(32, 24, 10, 9.5, shade("folk_0", "folk_0", "folk_1", 0.6))
    p.ell(32, 16, 11, 5, "red_0")                                               # a red wool cap (the only warm thing)
    p.rect(21, 17, 43, 18, "red_0"); p.set(43, 12, "light_0")
    p.rect(22, 19, 24, 24, "folk_2"); p.rect(40, 19, 42, 24, "folk_2")         # hair
    p.rect(27, 23, 28, 24, "night_0"); p.rect(36, 23, 37, 24, "night_0")
    for (x, y) in ((26, 27), (38, 27), (27, 28), (37, 28)):
        p.set(x, y, "folk_2")                                                   # freckles
    p.line(30, 30, 34, 30, "folk_3")
    p.line(49, 60, 49, 34, "folk_2", 2)                                         # the small axe
    p.tri((45, 33), (55, 33), (52, 41), "light_1"); p.line(45, 33, 52, 41, "wolf_1")
    p.ell(48, 46, 3, 3, "folk_0")


def npc_peddler(p: Pix):
    """The Peddler: a stooped traveller under an enormous pack, a spool of red thread on top."""
    p.rect(30, 18, 58, 48, "folk_2"); p.rect(30, 18, 33, 48, "folk_1"); p.rect(55, 18, 58, 48, "folk_3")   # the pack
    for y in (24, 32, 40):
        p.line(30, y, 58, y, "folk_3")
    p.ell(44, 14, 7, 5, "red_1"); p.line(38, 14, 50, 14, "red_0"); p.rect(43, 9, 45, 19, "folk_3")   # the red spool
    p.rect(52, 26, 55, 34, "wolf_eye_0")                                        # a dangling lantern
    person(p, "folk_2", "folk_3", face_y=26)
    p.ell(24, 26, 10, 9.5, shade("folk_0", "folk_0", "folk_1", 0.6))
    p.ell(24, 18, 14, 4, "folk_3"); p.ell(24, 15, 7, 4, "folk_3")               # a battered wide hat
    p.rect(19, 25, 20, 26, "night_0"); p.rect(27, 25, 28, 26, "night_0")
    p.set(24, 28, "folk_1"); p.line(20, 31, 28, 31, "light_1")                  # a grey stubbly grin
    p.line(10, 63, 14, 30, "folk_3", 2)                                         # walking stick
    p.ell(14, 40, 3, 3, "folk_0")


# ---------------------------------------------------------------------------------------------- A-052 beasts and elites
def quad(p: Pix, cx, cy, rx, ry, fur, leg, legs=(-0.6, 0.6), leg_len=8):
    """A four-legged body: legs first, then the barrel."""
    for f in legs:
        x = int(cx + f * rx)
        p.rect(x - 2, cy, x + 2, cy + ry + leg_len, leg)
    p.ell(cx, cy, rx, ry, fur)


def bramble_hare(p: Pix):
    fur = shade("folk_0", "folk_1", "folk_2")
    p.ell(30, 50, 14, 10, fur); p.ell(44, 56, 6, 4, fur)                        # body, big hind foot
    p.ell(30, 34, 9, 8, fur)
    p.tri((24, 30), (28, 30), (22, 8), fur); p.tri((32, 30), (36, 30), (38, 7), fur)   # tall ears
    p.line(24, 26, 23, 12, "red_2"); p.line(34, 26, 37, 12, "red_2")
    p.ell(16, 48, 4, 4, "light_0")                                              # tail
    glow_eye(p, 25, 33); glow_eye(p, 33, 33); p.set(30, 38, "red_1")
    for x in (40, 46, 52):
        p.line(x, 36, x + 4, 30, "forest_1"); p.set(x + 4, 30, "forest_2")      # brambles in its fur


def mossback_tortoise(p: Pix):
    p.rect(14, 52, 20, 60, "forest_0"); p.rect(42, 52, 48, 60, "forest_0")
    p.ell(31, 44, 22, 14, shade("forest_2", "forest_1", "forest_0"))            # the mossy shell
    for (x, y) in ((22, 38), (32, 34), (42, 40), (28, 48), (38, 48)):
        p.ell(x, y, 4, 3, "folk_2"); p.set(x, y, "folk_1")
    p.ell(54, 46, 7, 6, shade("folk_1", "folk_2", "folk_3")); glow_eye(p, 55, 44)
    p.line(10, 30, 16, 24, "forest_2"); p.set(16, 24, "heal")                   # a sprout on its back


def nettle_fox(p: Pix):
    fur = shade("red_2", "red_1", "red_0")
    quad(p, 30, 46, 15, 8, fur, "red_0")
    p.ell(12, 40, 8, 4, fur); p.ell(6, 38, 3, 3, "light_0")                     # tail
    p.ell(46, 34, 9, 8, fur); p.mirror_tri((40, 28), (45, 28), (40, 18), "red_0", cx=46)
    p.tri((50, 36), (50, 40), (60, 38), "light_1")                              # snout
    p.set(59, 38, "night_0"); glow_eye(p, 44, 32); glow_eye(p, 49, 32)
    for x in range(18, 44, 4):
        p.line(x, 38, x + 1, 33, "forest_2")                                    # nettles in the fur


def burr_sow(p: Pix):
    fur = shade("red_2", "folk_1", "folk_2")
    quad(p, 32, 44, 22, 12, fur, "folk_3", leg_len=6)
    p.ell(54, 40, 7, 6, fur); p.ell(59, 42, 3, 3, "red_2"); p.set(59, 42, "night_0")
    p.mirror_tri((48, 34), (52, 34), (50, 28), "folk_2", cx=54)
    glow_eye(p, 52, 38)
    for (x, y) in ((16, 36), (24, 32), (34, 33), (42, 36), (20, 46), (30, 44), (40, 46)):
        p.ell(x, y, 2, 2, "forest_1"); p.set(x - 2, y, "forest_2"); p.set(x + 2, y, "forest_2"); p.set(x, y - 2, "forest_2")


def marsh_heron(p: Pix):
    p.line(28, 44, 26, 63, "folk_2"); p.line(34, 44, 36, 63, "folk_2")         # stilt legs
    p.ell(31, 38, 9, 10, shade("light_0", "light_1", "wolf_2"))
    p.path([(31, 30), (28, 22), (32, 14)], "light_1", 3)                       # the S-neck
    p.ell(33, 12, 5, 4, "light_0"); p.line(28, 10, 40, 9, "night_1")            # black crest
    p.tri((37, 11), (37, 14), (58, 13), "wolf_eye_0")                           # spear beak
    glow_eye(p, 33, 11, 2, 1)
    p.rect(0, 60, 63, 63, "block")                                              # marsh water


def grave_rats(p: Pix):
    for k, (x, y) in enumerate(((14, 50), (32, 54), (50, 48), (24, 38), (42, 40))):
        p.ell(x, y, 8, 5, shade("wolf_2", "wolf_1", "wolf_0"))
        p.ell(x + 7, y - 2, 3, 3, "wolf_1"); p.set(x + 9, y - 2, "red_2")
        glow_eye(p, x + 6, y - 3, 1, 1, "red_1")
        p.line(x - 8, y + 1, x - 14, y + 4 - k % 2 * 4, "red_2")               # tails


def hollow_scarecrow(p: Pix):
    p.rect(30, 30, 33, 63, "folk_3"); p.line(12, 30, 52, 30, "folk_3", 2)      # the cross-pole
    p.ell(31, 40, 12, 12, "folk_2")                                             # sacking coat
    for x in range(20, 44, 3):
        p.line(x, 50, x - 1, 56, "wolf_eye_0")                                  # straw sticking out
    p.ell(32, 20, 9, 9, shade("folk_0", "folk_1", "folk_2"))                     # sack head
    p.tri((20, 14), (44, 14), (32, 0), "night_1")                               # pointed hat
    p.rect(27, 18, 29, 20, "night_0"); p.rect(35, 18, 37, 20, "night_0")
    p.set(28, 19, "wolf_eye_0"); p.set(36, 19, "wolf_eye_0")
    p.path([(26, 25), (29, 27), (32, 25), (35, 27), (38, 25)], "night_0")      # stitched grin
    p.line(52, 30, 58, 46, "light_1", 2); p.tri((54, 44), (62, 44), (58, 52), "light_1")   # rusty sickle


def shadow_lynx(p: Pix):
    fur = shade("wolf_1", "night_1", "night_0")
    quad(p, 30, 44, 16, 9, fur, "night_1")
    p.line(14, 42, 6, 50, "night_1", 2)
    p.ell(46, 32, 9, 8, fur); p.mirror_tri((40, 27), (44, 27), (41, 15), "night_1", cx=46)
    p.set(41, 15, "light_1"); p.set(51, 15, "light_1")                          # ear tufts
    glow_eye(p, 42, 31, 3, 2, "wolf_eye_0", pupil=43); glow_eye(p, 48, 31, 3, 2, "wolf_eye_0", pupil=49)
    for y in (40, 46):
        p.line(20, y, 36, y, "wolf_0")


def elder_stag(p: Pix):
    fur = shade("folk_1", "folk_2", "folk_3")
    quad(p, 30, 44, 15, 9, fur, "folk_3", leg_len=10)
    p.ell(44, 30, 6, 7, fur); p.ell(48, 34, 4, 3, "folk_1")
    for s in (-1, 1):                                                           # great antlers with hanging moss
        x0 = 44 + 3 * s
        p.path([(x0, 24), (x0 + 6 * s, 14), (x0 + 12 * s, 6)], "light_1", 2)
        p.line(x0 + 6 * s, 14, x0 + 12 * s, 16, "light_1")
        p.line(x0 + 10 * s, 8, x0 + 10 * s, 14, "forest_2"); p.line(x0 + 4 * s, 18, x0 + 4 * s, 23, "forest_2")
    glow_eye(p, 42, 29); glow_eye(p, 46, 29)


def raven_swarm(p: Pix):
    import random as _r
    r = _r.Random(7)
    for _ in range(11):
        x, y = r.randrange(8, 56), r.randrange(10, 56)
        p.tri((x - 9, y - 6), (x, y + 1), (x - 2, y - 1), "wolf_1"); p.tri((x + 9, y - 6), (x, y + 1), (x + 2, y - 1), "night_1")
        p.ell(x, y, 4, 3, "night_1"); p.set(x + 2, y - 1, "wolf_eye_0"); p.set(x + 4, y, "wolf_2")
    p.ell(32, 32, 7, 6, "night_1"); glow_eye(p, 29, 30); glow_eye(p, 34, 30)    # the swarm's one face
    p.tri((30, 34), (35, 34), (32, 40), "wolf_2")


def bramble_golem(p: Pix):
    p.rect(20, 50, 28, 62, "folk_3"); p.rect(36, 50, 44, 62, "folk_3")
    p.ell(32, 38, 17, 15, shade("wolf_2", "wolf_1", "wolf_0"))                   # stone body
    p.ell(10, 40, 6, 9, "wolf_1"); p.ell(54, 40, 6, 9, "wolf_1")                # boulder fists
    p.ell(32, 18, 9, 7, "wolf_1")
    glow_eye(p, 27, 17, 3, 2, "heal"); glow_eye(p, 34, 17, 3, 2, "heal")
    for (a, b) in (((16, 30), (48, 46)), ((46, 26), (20, 50)), ((24, 12), (40, 24))):
        p.line(*a, *b, "forest_1", 2)                                           # roots binding the stones
        p.set(b[0], b[1], "forest_2")


def witchlight(p: Pix):
    p.ell(32, 38, 12, 16, "block"); p.ell(32, 40, 8, 12, "light_1"); p.ell(32, 44, 4, 6, "light_0")
    p.tri((24, 30), (40, 30), (32, 6), "block"); p.tri((28, 30), (36, 30), (33, 14), "light_1")
    glow_eye(p, 28, 36, 2, 2, "night_0"); glow_eye(p, 35, 36, 2, 2, "night_0")
    p.path([(28, 44), (32, 46), (36, 44)], "night_0")
    for (x, y) in ((10, 20), (54, 26), (14, 54), (50, 56)):
        p.set(x, y, "light_1"); p.set(x + 1, y + 1, "block")                    # cold sparks


def grey_hound(p: Pix):
    fur = shade("wolf_2", "wolf_1", "wolf_0")
    quad(p, 28, 42, 16, 8, fur, "wolf_0", leg_len=12)
    p.line(12, 40, 4, 32, "wolf_1", 2)
    p.ell(46, 30, 8, 7, fur); p.tri((48, 30), (48, 36), (62, 34), "wolf_1")     # long snout
    p.tri((40, 26), (46, 26), (38, 34), "wolf_0")                               # floppy ear
    p.rect(26, 34, 36, 36, "red_0"); p.set(31, 37, "wolf_eye_0")                # a torn red collar
    glow_eye(p, 46, 28); p.set(61, 34, "night_0")
    p.line(50, 37, 60, 37, "light_0")                                            # teeth


def hollow_oak_walker(p: Pix):
    p.rect(22, 20, 42, 56, "folk_3"); p.rect(24, 20, 27, 56, "folk_2")          # the trunk
    for (a, b) in (((22, 56), (10, 63)), ((42, 56), (54, 63)), ((30, 56), (30, 63))):
        p.line(*a, *b, "folk_3", 3)                                             # walking roots
    p.ell(32, 12, 22, 12, shade("forest_2", "forest_1", "forest_0"))            # crown of leaves
    p.ell(32, 36, 6, 8, "night_0")                                              # hollow mouth
    glow_eye(p, 26, 28, 3, 2); glow_eye(p, 36, 28, 3, 2)
    p.line(22, 34, 8, 26, "folk_3", 2); p.line(42, 34, 56, 26, "folk_3", 2)     # branch arms


def bramble_king(p: Pix):
    person(p, "forest_1", "forest_0")
    p.ell(32, 22, 10.5, 10, shade("forest_2", "forest_1", "forest_0"))         # face of woven brambles
    for x in range(20, 46, 3):
        p.line(x, 40, x + 2, 60, "forest_0")
        p.set(x + 1, 46, "red_1")                                               # thorns and berries
    p.rect(22, 8, 42, 12, "wolf_eye_0")                                         # crown
    for x in (22, 28, 32, 36, 42):
        p.tri((x - 2, 8), (x + 2, 8), (x, 2), "wolf_eye_0")
    glow_eye(p, 27, 21, 2, 2, "red_1"); glow_eye(p, 35, 21, 2, 2, "red_1")
    p.line(28, 28, 36, 28, "night_0")


def night_mare(p: Pix):
    fur = shade("wolf_1", "night_1", "night_0")
    quad(p, 28, 40, 18, 10, fur, "night_1", leg_len=12)
    p.path([(42, 36), (48, 22), (52, 14)], "night_1", 6)                       # neck
    p.ell(54, 14, 7, 5, fur); p.tri((52, 10), (56, 10), (54, 3), "night_0")
    for y in range(10, 34, 3):
        p.line(44 - (y - 10) // 4, y, 40 - (y - 10) // 4, y + 2, "pounce")     # a mane like smoke
    glow_eye(p, 54, 12, 2, 2, "damage"); p.set(60, 16, "damage")               # coal eyes and breath
    p.line(10, 36, 4, 48, "pounce", 2)


def bear_mother(p: Pix):
    fur = shade("folk_2", "folk_3", "night_1")
    p.ell(32, 44, 22, 18, fur)
    p.ell(32, 22, 13, 11, fur); p.ell(21, 13, 4, 4, fur); p.ell(43, 13, 4, 4, fur)
    p.ell(32, 27, 6, 4, "folk_1"); p.ell(32, 25, 2, 1.5, "night_0")
    glow_eye(p, 26, 20); glow_eye(p, 36, 20)
    p.ell(14, 46, 6, 8, fur); p.ell(50, 46, 6, 8, fur)
    for x in (10, 13, 16, 48, 51, 54):
        p.line(x, 52, x, 55, "light_0")                                         # claws
    p.ell(52, 58, 5, 4, "folk_2"); glow_eye(p, 52, 57, 1, 1)                    # a cub peeking out


def raven_queen(p: Pix):
    p.tri((10, 62), (54, 62), (32, 20), "night_1")                              # cloak of feathers
    for y in range(30, 62, 4):
        for x in range(32 - (y - 20) // 2, 32 + (y - 20) // 2, 4):
            p.set(x, y, "wolf_1"); p.set(x + 1, y + 1, "block")
    p.ell(32, 22, 8, 8, "light_1")                                              # pale face
    p.tri((28, 22), (36, 22), (32, 32), "wolf_2")                               # beak mask
    glow_eye(p, 28, 19, 2, 2, "wolf_eye_0"); glow_eye(p, 34, 19, 2, 2, "wolf_eye_0")
    for x in (24, 28, 32, 36, 40):
        p.line(x, 14, x + (x - 32) // 2, 4, "night_0", 1)                       # a crown of black quills
    p.set(32, 12, "red_1")


CREATURES = {f.__name__: f for f in (briar_boar, lantern_magpie, thistle_stag, grey_gander, old_badger, crow_court,
                                     mire_toad, stone_ram, moth_queen, briar_bear, barn_owl, hag_cat,
                                     rival_gamekeeper, rival_hedge_witch, rival_toll_keeper, npc_mother,
                                     npc_lamplighter, npc_beekeeper, npc_crow, npc_apprentice, npc_peddler,
                                     bramble_hare, mossback_tortoise, nettle_fox, burr_sow, marsh_heron, grave_rats, hollow_scarecrow, shadow_lynx, elder_stag, raven_swarm, bramble_golem, witchlight, grey_hound, hollow_oak_walker, bramble_king, night_mare, bear_mother, raven_queen)}


def main():
    rows = {}
    sheet = Image.new("RGBA", (128, 64 * len(CREATURES)), (0, 0, 0, 0))
    for r, (cid, fn) in enumerate(CREATURES.items()):
        p = Pix(); fn(p)
        b = p.breath(38)
        sheet.paste(p.finish().image(), (0, r * 64)); sheet.paste(b.finish().image(), (64, r * 64))
        rows[cid] = r
    sheet.save(HERE / "creatures_sheet.png")
    (HERE / "creatures_sheet.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    s, cols = 4, 5
    prev = Image.new("RGBA", (cols * (64 * s + 8) + 8, ((len(CREATURES) + cols - 1) // cols) * (64 * s + 24) + 8), PAL["night_1"])
    d = ImageDraw.Draw(prev)
    for cid, r in rows.items():
        x, y = 8 + (r % cols) * (64 * s + 8), 8 + (r // cols) * (64 * s + 24)
        d.text((x, y), cid, fill=PAL["wolf_eye_1"])
        d.rectangle([x, y + 14, x + 64 * s - 1, y + 14 + 64 * s - 1], fill=PAL["forest_0"])
        prev.alpha_composite(sheet.crop((0, r * 64, 64, r * 64 + 64)).resize((64 * s, 64 * s), Image.NEAREST), (x, y + 14))
    prev.save(HERE / "creatures_preview.png")
    print("wrote", len(rows), "creatures")


if __name__ == "__main__":
    main()
