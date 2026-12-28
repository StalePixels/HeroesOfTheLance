"""Paints the panel: its frame, the compass, the eight faces, the menu's paper.

usage: panel.py    writes art/panel/*.png

A face is a list of areas, from back to front. Each has a ramp for the set
pixels of the original (the light) and one for the clear ones (the shade).
"""
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import pics  # noqa: E402
import view_palette as vp  # noqa: E402
from scenery import around, grey, solid, SIDES, CORNERS  # noqa: E402

R = vp.RAMPS
SKIN, FAIR, BROWN, GREY, RED, BACK = (R[n] for n in ('f_skin', 'f_fair', 'f_brown', 'f_grey', 'f_red', 'f_back'))
PAPER, PAPER_SHADE = 250, 251

# light: from the dark side of the area to its light side. shade: deep, near the light.
BEHIND = ([GREY[1]], [BACK[0], BACK[0]])
FLESH = ([SKIN[3], SKIN[4], SKIN[5]], [SKIN[1], SKIN[2]])
GOLDEN = ([FAIR[1], FAIR[2], FAIR[3]], [BROWN[2], FAIR[0]])
BLOND = ([FAIR[1], FAIR[2], FAIR[3]], [FAIR[0], FAIR[0]])
DARK = ([BROWN[2], SKIN[1]], [BROWN[0], BROWN[1]])
CHESTNUT = ([SKIN[1], SKIN[2], FAIR[1]], [BROWN[1], BROWN[2]])
STEEL = ([GREY[2], GREY[3]], [GREY[0], GREY[1]])
WHITE = ([GREY[2], GREY[3]], [GREY[1], GREY[2]])
CLOTH = ([RED[1]], [BROWN[0], RED[0]])
HOLLOW = ([BROWN[2]], [BROWN[0], BROWN[0]])
LEATHER = ([SKIN[2], SKIN[3]], [BROWN[1], BROWN[2]])

ALL = ((0, 0), (32, 0), (32, 32), (0, 32))
# area: material and corners. dots: colour and pixels that go on top.
FACES = [
    # Goldmoon
    dict(areas=[(BLOND, ALL), (FLESH, ((14, 24), (21, 24), (22, 32), (13, 32))),
                (FLESH, ((8, 14), (13, 11), (23, 11), (23, 20), (20, 25), (16, 26), (11, 21)))],
         dots=[(SKIN[4], ((15, 21), (16, 20), (17, 20), (18, 20), (18, 21), (17, 21), (16, 21), (18, 22))), (RED[1], ((15, 21), (16, 21), (17, 21), (16, 22), (17, 22))), (BROWN[1], ((11, 15), (12, 15), (13, 15), (18, 14), (19, 14), (20, 14))),
               (0, ((12, 16), (19, 15))), (SKIN[2], ((15, 18), (16, 18)))]),
    # Sturm
    dict(areas=[(BEHIND, ALL), (DARK, ((5, 3), (20, 0), (26, 5), (22, 12), (28, 20), (27, 28), (5, 28), (5, 8))),
                (STEEL, ((3, 28), (12, 28), (17, 30), (22, 27), (30, 25), (32, 32), (0, 32))),
                (FLESH, ((8, 11), (21, 11), (22, 23), (18, 27), (12, 27), (9, 20))),
                (CHESTNUT, ((9, 19), (14, 18), (18, 19), (19, 23), (17, 24), (15, 21), (12, 22), (10, 27), (8, 26)))],
         dots=[(BROWN[0], ((13, 13), (14, 13), (15, 13), (18, 13), (19, 13))), (0, ((14, 14), (18, 14)))]),
    # Caramon
    dict(areas=[(BEHIND, ALL), (DARK, ((5, 12), (25, 12), (28, 20), (28, 32), (3, 32), (3, 18))),
                (STEEL, ((7, 5), (14, 0), (22, 0), (25, 5), (24, 13), (8, 13), (6, 9))),
                (FLESH, ((12, 27), (20, 27), (21, 32), (11, 32))),
                (FLESH, ((8, 13), (21, 13), (21, 25), (17, 28), (12, 28), (8, 20)))],
         dots=[(0, ((11, 16), (17, 15), (18, 15))), (RED[1], ((13, 23), (14, 23), (15, 23)))]),
    # Raistlin
    dict(areas=[(BEHIND, ALL), (CLOTH, ((8, 3), (20, 0), (26, 7), (30, 20), (28, 26), (32, 32), (0, 32), (0, 18), (5, 10))),
                (HOLLOW, ((9, 8), (20, 7), (25, 14), (25, 22), (20, 29), (12, 29), (7, 20), (7, 13))),
                (WHITE, ((9, 11), (12, 10), (14, 12), (13, 24), (10, 26), (8, 20))),
                (WHITE, ((20, 11), (23, 13), (24, 21), (21, 27), (20, 20))),
                (GOLDEN, ((11, 12), (22, 12), (21, 21), (19, 24), (15, 23), (12, 18)))],
         dots=[(0, ((13, 14), (18, 14))), (GREY[3], ((14, 14), (19, 14)))]),
    # Tanis
    dict(areas=[(BEHIND, ALL), (CHESTNUT, ((7, 3), (13, 0), (28, 0), (32, 5), (32, 20), (23, 23), (22, 32), (2, 32), (2, 12))),
                (FLESH, ((9, 11), (22, 11), (22, 20), (20, 24), (11, 24))),
                (CHESTNUT, ((10, 20), (13, 19), (19, 19), (22, 21), (21, 28), (17, 30), (12, 29), (9, 25)))],
         dots=[(0, ((13, 14), (14, 14), (19, 14), (20, 14))), (RED[1], ((15, 22), (16, 22), (17, 22)))]),
    # Tasslehoff
    dict(areas=[(BEHIND, ALL), (CHESTNUT, ((0, 6), (12, 2), (22, 0), (25, 8), (24, 12), (14, 12), (12, 18), (9, 24), (0, 24))),
                (LEATHER, ((0, 24), (9, 25), (14, 30), (20, 28), (26, 32), (0, 32))),
                (FLESH, ((8, 9), (12, 16), (17, 9), (24, 11), (24, 19), (21, 25), (18, 30), (14, 30), (9, 23), (8, 19)))],
         dots=[(0, ((18, 17), (19, 17), (19, 18))), (BROWN[1], ((17, 15), (18, 15), (19, 15), (20, 16))), (RED[1], ((19, 24), (20, 24), (21, 24)))]),
    # Riverwind
    dict(areas=[(BEHIND, ALL), (DARK, ((8, 0), (22, 0), (26, 12), (31, 24), (30, 32), (0, 32), (3, 22), (4, 10))),
                (LEATHER, ((7, 4), (19, 4), (20, 8), (7, 8))),
                (FLESH, ((10, 26), (20, 24), (20, 32), (8, 32))),
                (FLESH, ((7, 7), (19, 7), (19, 20), (15, 25), (10, 25), (7, 19)))],
         dots=[(0, ((9, 12), (14, 12), (15, 12))), (RED[1], ((11, 19), (12, 19), (13, 19)))]),
    # Flint
    dict(areas=[(BEHIND, ALL), (STEEL, ((8, 1), (26, 0), (31, 6), (32, 14), (25, 12), (18, 13), (9, 13))),
                (LEATHER, ((5, 20), (14, 20), (18, 32), (3, 32))),
                (FLESH, ((9, 13), (25, 11), (26, 20), (15, 21), (9, 18))),
                (WHITE, ((12, 19), (18, 18), (26, 19), (27, 12), (31, 13), (31, 22), (28, 32), (15, 32)))],
         dots=[(0, ((14, 14), (15, 14), (16, 15)))]),
]


def inside(corners, w=32, h=32):
    """The pixels with their middle in the polygon."""
    y, x = np.mgrid[0:h, 0:w] + .5
    out = np.zeros((h, w), bool)
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
        if y0 != y1:
            cross = (y0 <= y) != (y1 <= y)
            out ^= cross & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return out


def face(b, f):
    near = around(b, SIDES + CORNERS)
    out = np.zeros(b.shape, int)
    y, x = np.mgrid[0:32, 0:32]
    for (light, shade), corners in f['areas']:
        a = inside(corners)
        ys, xs = np.where(a)
        u = (x - xs.min()) / max(1, np.ptp(xs)) * .7 + (y - ys.min()) / max(1, np.ptp(ys)) * .3
        # the light side is the upper left; a pixel at the edge of the light is a step darker
        k = (1 - u) * len(light) + .5 * (near > 6) - .6 * (near < 4)
        k = np.clip(k, 0, len(light) - 1).astype(int)
        out = np.where(a, np.where(b, np.array(light)[k], np.array(shade)[(near >= 3).astype(int)]), out)
    for c, dots in f['dots']:
        for px, py in dots:
            out[py, px] = c
    out[0] = out[:, 0] = 0
    return out


def screen(p):
    b = np.array([[p.on(x, y) for x in range(256)] for y in range(88)], bool)
    y, x = np.mgrid[0:88, 0:256]
    g, s = grey(b), solid(b)
    stone, gold = np.array(R['p_stone']), np.array(R['p_gold'])
    # flat stone where the original has its dither, dark in the grooves
    v = np.where(s, 4, 1)
    top, low = s & (np.roll(s, 1, 0) == 0), s & (np.roll(s, -1, 0) == 0)
    v = v + top - low
    out = stone[np.clip(v, 0, 7)]
    line = b & (around(b, SIDES[:2]) == 2) | b & (around(b, SIDES[2:]) == 2)
    line |= b & (g == 1) & (around(line, SIDES) > 0)
    out = np.where(line, gold[np.where(around(line, SIDES[2:]) == 2, 4, 5)], out)
    # the slab of the compass
    slab = (x < 56) & s & ~line
    for j, yy in enumerate((22, 43, 64)):
        out[(slab) & (y == yy) & (x > 6) & (x < 52)] = stone[2]
        out[(slab) & (y == yy + 1) & (x > 6) & (x < 52)] = stone[5]
    rose = (x >= 18) & (x < 40) & (y >= 33) & (y < 54)
    out = np.where(rose & b & (g > .6), gold[np.where(x + y < 72, 5, 4)], out)
    # openings: the letters of the compass, the bars, the faces
    for x0, y0 in ((24, 23), (8, 39), (40, 39), (24, 55)):
        out[y0:y0 + 10, x0:x0 + 9] = np.where(b[y0:y0 + 10, x0:x0 + 9], out[y0:y0 + 10, x0:x0 + 9], 0)
    for i in range(8):
        cx, cy = 48 * (i % 4), 40 * (i // 4)
        bar = out[7 + cy:41 + cy, 62 + cx:66 + cx]
        bar[:] = 0
        a = b[8 + cy:40 + cy, 72 + cx:104 + cx]
        out[8 + cy:40 + cy, 72 + cx:104 + cx] = face(a, FACES[i])
    out[:2] = 0
    return out


def letter(p):
    b = np.array([[p.on(x, y) for x in range(8)] for y in range(8)], bool)
    row = np.array([6, 6, 5, 5, 4, 4, 3, 3])[:, None]
    return np.where(b, np.array(R['p_gold'])[row], 0)


def edge(p):
    """The torn side of the paper, with a darker rim."""
    b = np.array([[not p.on(x, y) for x in range(16)] for y in range(p.h)], bool)
    # the paper goes on beside the picture, at the right of the left edge and the other way round
    side = np.pad(b, ((0, 1), (1, 1)), 'edge')
    rim = b & ~(side[:-1, 2:] & side[1:, 1:-1] & side[:-1, :-2])
    return np.where(rim, PAPER_SHADE, np.where(b, PAPER, 0))


def main():
    for p in pics.catalogue():
        group, name = p.id.split('/')
        if group == 'panel':
            px = screen(p) if name == 'screen' else edge(p) if name in ('edge', 'edge2') else letter(p)
            vp.save(pics.path('png', p.id), p.w * 8, p.h, px.astype(np.uint8).tobytes())


if __name__ == '__main__':
    main()
