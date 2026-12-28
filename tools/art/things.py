"""Paints the things that lie on the floor.

usage: things.py [NUMBER ...]    writes art/things/NN.png

A clear pixel of the original is transparent, so only the set ones have colour.
"""
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import pics  # noqa: E402
import view_palette as vp  # noqa: E402

# Each part: ramp, the box (x0, y0, x1, y1) of it, and its darkest and lightest
# level. A later part goes over an earlier one.
ALL = (0, 0, 99, 99)
BLADE, GRIP = ('t_steel', 2, 6), ('t_gold', 2, 5)


def part(kind, *box):
    return kind + (box or ALL,)


THINGS = {
    1: [part(('t_blue', 2, 5)), part(('t_gold', 3, 6), 24, 0, 32, 8)],                    # the blue staff
    2: [part(('t_wood', 2, 5)), part(('t_violet', 2, 4), 26, 0, 32, 8)],                  # the staff of the mage
    3: [part(('t_wood', 2, 5)), part(('t_paper', 3, 5), 0, 0, 32, 2)],                    # bow
    4: [part(BLADE), part(GRIP, 0, 0, 9, 8)],                                             # longsword
    5: [part(BLADE), part(GRIP, 0, 0, 6, 8)],                                             # dagger
    6: [part(('t_wood', 2, 5)), part(('t_paper', 2, 5), 0, 0, 5, 8)],                     # sling
    7: [part(('t_wood', 3, 5)), part(BLADE, 25, 0, 32, 8)],                               # jo stick
    8: [part(BLADE), part(('t_wood', 2, 5), 0, 0, 5, 8)],                                 # hunting knife
    9: [part(('t_wood', 3, 5)), part(BLADE, 25, 0, 32, 8)],                               # spear
    10: [part(BLADE), part(GRIP, 0, 0, 9, 8)],                                            # a large sword
    11: [part(('t_wood', 3, 5)), part(BLADE, 10, 0, 20, 8)],                              # hand axe
    16: [part(('t_wood', 1, 5)), part(('t_red', 1, 4), 0, 0, 16, 5)],                     # pouch
    17: [part(('t_gold', 2, 6))],                                                         # bracelet
    18: [part(('t_blue', 1, 4)), part(('t_steel', 3, 6), 7, 6, 17, 18)],                  # shields
    19: [part(('t_red', 1, 4)), part(('t_gold', 3, 6), 7, 6, 17, 18)],
    20: [part(('t_green', 1, 4)), part(('t_gold', 3, 6), 7, 6, 17, 18)],
    21: [part(('t_steel', 1, 6)), part(('t_red', 1, 4), 8, 6, 16, 17)],
    22: [part(('t_violet', 0, 4)), part(('t_steel', 3, 6), 7, 6, 17, 18)],
    23: [part(('t_red', 1, 4))],                                                          # gems
    24: [part(('t_blue', 2, 5))],
    25: [part(('t_green', 2, 4))],
    26: [part(('t_violet', 1, 4))],
    27: [part(('t_steel', 3, 6))],
    28: [part(('t_gold', 2, 6))],                                                         # gold, silver
    29: [part(('t_steel', 2, 6))],
    30: [part(('t_gold', 2, 6))],
    31: [part(('t_steel', 2, 6))],
    32: [part(('t_gold', 2, 6)), part(('t_wood', 1, 5), 0, 0, 12, 7)],                    # coins
    45: [part(('t_paper', 1, 5))],                                                        # scrolls
    46: [part(('t_paper', 1, 5)), part(('t_red', 1, 3), 13, 0, 16, 8)],
    56: [part(('t_paper', 1, 5))],                                                        # a dead hero
    52: [part(('t_gold', 2, 6))],                                                         # rings
    53: [part(('t_gold', 2, 6)), part(('t_blue', 3, 5), 0, 0, 8, 5)],
    54: [part(('t_wood', 2, 5)), part(('t_violet', 2, 4), 18, 0, 24, 8), part(('t_gold', 3, 6), 0, 0, 5, 8)],
    55: [part(('t_steel', 3, 6)), part(('t_gold', 3, 6), 0, 0, 4, 24)],                   # the disks that end the game
}
for n in (14, 15):                                                                        # quivers
    THINGS[n] = [part(('t_wood', 1, 4)), part(('t_paper', 3, 5), 0, 0, 8, 7), part(('t_red', 1, 4), 0, 7, 8, 10)]
THINGS[40] = [part(('t_wood', 2, 5)), part(('t_paper', 3, 5), 0, 3, 3, 29)]
THINGS[41] = [part(BLADE), part(GRIP, 0, 0, 8, 11)]
THINGS[43] = [part(BLADE), part(GRIP, 0, 0, 8, 7)]
THINGS[44] = [part(BLADE), part(('t_wood', 2, 5), 0, 0, 8, 7)]
for n, ramp in zip(range(47, 52), ('t_red', 't_blue', 't_green', 't_violet', 't_gold')):  # potions
    top = len(vp.RAMPS[ramp]) - 1
    THINGS[n] = [part((ramp, 1, top)), part(('t_paper', 2, 5), 0, 0, 8, 2)]


def paint(p, parts):
    w, h = p.w * 8, p.h
    b = np.array([[p.on(x, y) for x in range(w)] for y in range(h)], bool)
    y, x = np.mgrid[0:h, 0:w]
    pad = np.pad(b, 1)
    # a dither counts as full, so look at two pixels in each direction
    far = np.pad(b, 2)
    up = pad[:-2, 1:-1] | far[:-4, 2:-2]
    down = pad[2:, 1:-1] | far[4:, 2:-2]
    left = pad[1:-1, :-2] | far[2:-2, :-4]
    right = pad[1:-1, 2:] | far[2:-2, 4:]
    ys, xs = np.where(b)
    along = (x - xs.min()) / max(6, np.ptp(xs)) * .5 + (y - ys.min()) / max(6, np.ptp(ys)) * .5
    if np.ptp(xs) > 3 * np.ptp(ys):
        along = (y - ys.min()) / max(3, np.ptp(ys))
    elif np.ptp(ys) > 3 * np.ptp(xs):
        along = (x - xs.min()) / max(3, np.ptp(xs))
    v = .8 - .6 * along + .22 * (~up | ~left) - .3 * (~down | ~right)
    out = np.full((h, w), pics.CLEAR)
    for ramp, lo, hi, (x0, y0, x1, y1) in parts:
        where = b & (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
        r = np.array(vp.RAMPS[ramp])
        lev = np.clip(np.rint(lo + (hi - lo) * np.clip(v, 0, 1)), 0, len(r) - 1).astype(int)
        out[where] = r[lev][where]
    return out


def main(args):
    for p in pics.catalogue():
        group, name = p.id.split('/')
        if group == 'things' and (not args or name in args):
            px = paint(p, THINGS[int(name)])
            vp.save(pics.path('png', p.id), p.w * 8, p.h, px.astype(np.uint8).tobytes())


if __name__ == '__main__':
    main(sys.argv[1:])
