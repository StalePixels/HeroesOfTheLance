"""Paints the scenery: every piece that the rooms are built of.

usage: scenery.py [NUMBER ...]    writes art/scenery/NNN.png

The shapes come from tools/pics.py. A recipe for each piece says which part of
it is wall, carved stone, column, wood, opening. The light comes from the upper
left: a block has a light edge at its top and left, a dark one at its bottom and
right. data/README.md has the rules for the transparent pixels.
"""
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import pics  # noqa: E402
import view_palette as vp  # noqa: E402
from view_palette import RAMPS  # noqa: E402

CLEAR = pics.CLEAR


# --- reading the shape -----------------------------------------------------

def shift(a, dy, dx, wrap=True):
    """The neighbour at (dy, dx) of every pixel. A wall goes on at its sides, and
    its first and last line repeat."""
    h, w = a.shape
    ys = np.clip(np.arange(h) + dy, 0, h - 1)
    xs = (np.arange(w) + dx) % w if wrap else np.clip(np.arange(w) + dx, 0, w - 1)
    return a[ys][:, xs]


def around(b, places, wrap=False):
    return sum(shift(b, *d, wrap=wrap).astype(int) for d in places)


SIDES = ((0, 1), (0, -1), (1, 0), (-1, 0))
CORNERS = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def dotted(b):
    """The area of a thin dither: single dots with a clear line between two of them."""
    d = b & (around(b, SIDES) == 0)
    d |= shift(d, 1, 0, False) & shift(d, -1, 0, False)
    return d | shift(d, 0, 1, False) & shift(d, 0, -1, False)


def solid(b):
    """The area that a dither covers: a clear pixel with three set neighbours is in it."""
    n = around(b, SIDES[:2], True)
    v = np.zeros_like(n)
    v[1:] += b[:-1]
    v[:-1] += b[1:]
    return b | (n + v >= 3)


def grey(b):
    """1 for a line or a full area, 0.5 in a dither, 0.25 in a thin one, 0 for clear."""
    n, k = around(b, SIDES), around(b, CORNERS)
    thin = dotted(b) & (n < 3)
    return np.where(b, np.where(n >= 2, 1.0, np.where(k >= 2, .5, np.where(thin & (n == 0), .25, .7))),
                    np.where(n >= 3, .5, np.where(thin, .25, 0.0)))


def joined(b, gap=4, wrap=True):
    """Closes the gaps of a line that is drawn in dashes or dots."""
    out = b.copy()
    for dy, dx, g in ((0, 1, gap + 2), (1, 0, gap), (1, 1, 2), (1, -1, 2)):
        for k in range(2, g + 1):
            for i in range(1, k):
                a, c = shift(b, -dy * i, -dx * i, wrap), shift(b, dy * (k - i), dx * (k - i), wrap)
                if not wrap and dx:
                    a &= (np.arange(b.shape[1]) - dx * i) % b.shape[1] == np.arange(b.shape[1]) - dx * i
                    c &= (np.arange(b.shape[1]) + dx * (k - i)) % b.shape[1] == np.arange(b.shape[1]) + dx * (k - i)
                if dy:
                    a[:dy * i] = False
                    c[b.shape[0] - dy * (k - i):] = False
                out |= a & c
    return out


def blocks(s):
    """A number for each block of the area s, the same on every wall that has the
    pattern, also where the block goes over the side of the piece."""
    h, w = s.shape
    out = np.zeros((h, w), int)
    for y in range(h):
        for x in range(w):
            if s[y, x] and not out[y, x]:
                todo = [(y, x)]
                out[y, x] = n = y * w + x + 1
                while todo:
                    v, u = todo.pop()
                    for q, p in ((v + 1, u), (v - 1, u), (v, (u + 1) % w), (v, (u - 1) % w)):
                        if 0 <= q < h and s[q, p] and not out[q, p]:
                            out[q, p] = n
                            todo.append((q, p))
    return out


def flood(free, starts):
    """All of the area `free` that joins one of the starts (y, x)."""
    h, w = free.shape
    out = np.zeros((h, w), bool)
    todo = [p for p in starts if 0 <= p[0] < h and 0 <= p[1] < w and free[p]]
    for p in todo:
        out[p] = True
    while todo:
        y, x = todo.pop()
        for q, p in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= q < h and 0 <= p < w and free[q, p] and not out[q, p]:
                out[q, p] = True
                todo.append((q, p))
    return out


def level(ramp, v):
    """Indexes of a ramp for an array of levels, from 0."""
    r = np.array(RAMPS[ramp])
    return r[np.clip(np.rint(v).astype(int), 0, len(r) - 1)]


# --- a picture that is being painted ---------------------------------------

class Piece:
    def __init__(self, b):
        self.b = b
        self.h, self.w = b.shape
        self.px = np.zeros(b.shape, int)
        self.halo = np.zeros(b.shape, bool)
        self.y, self.x = np.mgrid[0:self.h, 0:self.w]

    def box(self, x0=0, y0=0, x1=None, y1=None):
        """The area from (x0, y0) up to, and without, (x1, y1)."""
        x1 = self.w if x1 is None else x1
        y1 = self.h if y1 is None else y1
        return (self.x >= x0) & (self.x < x1) & (self.y >= y0) & (self.y < y1)

    def put(self, where, what):
        self.px[where] = np.broadcast_to(what, self.b.shape)[where]

    def outside(self, starts=None, free=None):
        """The clear area that joins the edge of the picture, or the starts."""
        free = ~self.b if free is None else free
        if starts is None:
            starts = [(y, x) for y in range(self.h) for x in (0, self.w - 1)] + [(y, x) for x in range(self.w) for y in (0, self.h - 1)]
        return flood(free, starts)

    # materials

    def masonry(self, where, ramp, base=4, gap=1, vary=1, s=None):
        """Blocks with dark joints. s is the area of the blocks: that of the
        dithers, when it is not given."""
        s = solid(self.b) if s is None else s
        n = blocks(s)
        tone = -((n * 40503 >> 7) % 3 == 0).astype(int)
        tone[n // self.w >= 66] = 0         # the lowest course has no joints of its own
        v = np.where(s, base + tone * vary, gap).astype(float)
        up, left = s & ~(shift(s, -1, 0) & shift(s, 0, -1)), s & ~(shift(s, 1, 0) & shift(s, 0, 1))
        top = self.y == 0
        up &= ~(top & shift(s, 0, -1))
        v += up & ~left
        v -= 1.6 * (left & ~up)
        self.put(where, level(ramp, v))

    def lined(self, where, ramp, base=4, gap=1, vary=1, close=4):
        """Blocks that the original shows by their joints only."""
        self.masonry(where, ramp, base, gap, vary, ~joined(self.b, close))

    def scored(self, where, ramp, base=4, deep=2):
        """A wall that is seen from the side: joints with a light edge below them."""
        line = joined(self.b, 2, False)
        v = base - deep * line + .8 * (~line & shift(line, -1, 0) & ~shift(line, 1, 0))
        self.put(where, level(ramp, v))

    def carve(self, where, ramp, lo=1, hi=6, edge=1, side=0):
        """Carved stone, metal or wood: dark in the clear, lighter in a dither,
        light in the white. side darkens to the right, by levels for each 8 pixels."""
        g, s = grey(self.b), solid(self.b)
        v = lo + (hi - lo) * g
        v += edge * (s & ~shift(s, -1, 0, False)) - edge * .6 * (s & ~shift(s, 1, 0, False))
        if side:
            xs = np.where(where.any(axis=0))[0]
            v -= side * (self.x - xs[0]) / max(1, xs[-1] - xs[0]) * s
        self.put(where, level(ramp, v))

    def column(self, x0, x1, y0, y1, ramp='marble', dark=0, top=4.4):
        """A round shaft from y0 to y1, with the flutes of the original."""
        m = self.b[y0:y1, x0:x1].mean(axis=0)
        n = x1 - x0
        for i in range(n):
            u = (i + .5) / n
            v = top - 5.2 * abs(u - .36) / (.64 if u > .36 else .5)
            v += (m[i] > .8) * .8 - (m[i] < .2) * 1.4
            self.px[y0:y1, x0 + i] = level(ramp, np.array([max(dark, v)]))[0]

    def under(self, where, other, line, col=0):
        """The wall behind, from its line `line` on."""
        o = other.px
        self.put(where, o[np.clip(self.y + line, 0, o.shape[0] - 1), (self.x + col) % o.shape[1]])

    def body(self, ramp, lo=1, hi=6, halo=None, side=2.0, where=None, inner=None):
        """A thing that stands free: light at its left, dark at its right."""
        s = solid(self.b)
        out = self.outside(free=~(s | dotted(self.b)))
        where = self.box() if where is None else where
        g = grey(self.b)
        v = lo + (hi - lo) * np.where(self.b & (g == .7), .55, g)
        for y in range(self.h):
            xs = np.where(~out[y])[0]
            if len(xs):
                v[y] -= side * np.clip((self.x[y] - xs[0]) / max(4, xs[-1] - xs[0]) - .3, 0, 1)
        v += .8 * (~out & shift(out, -1, 0, False)) - .8 * (~out & shift(out, 0, 1, False))
        self.put(where & ~out, level(ramp, v))
        if halo is None:
            self.halo |= where & out
        else:
            self.put(where & out, halo)
        return out


# --- the recipes -----------------------------------------------------------

SHAPES = {int(p.id.split('/')[1]): p for p in pics.catalogue() if p.id.startswith('scenery/')}
DONE = {}
RECIPE = {}


def shape(n):
    p = SHAPES[n]
    a = np.frombuffer(p.bits, np.uint8).reshape(p.h, p.w)
    return np.unpackbits(a, axis=1).astype(bool)


def paint(n):
    if n not in DONE:
        p = Piece(shape(n))
        RECIPE[n](p)
        DONE[n] = p
    return DONE[n]


def of(*numbers):
    def keep(f):
        for n in numbers:
            RECIPE[n] = (lambda p, n=n: f(p, n)) if len(numbers) > 1 else f
        return f
    return keep


# Temple: block walls

def cornice(p, where):
    p.carve(where, 'temple', 2, 6, 0)
    s = joined(p.b, 3)
    for y in range(11):
        k = y % 4
        lev = 1 if k == 3 else np.where(s[y], (5, 4, 3)[k], (4, 3, 2)[k])
        row = level('temple', np.broadcast_to(lev, (p.w,)).astype(float))
        w = where[y]
        p.px[y][w] = row[w]


@of(4)
def _(p):
    b = p.b.copy()
    b[:12] = False
    b[11] = True
    p.masonry(p.box(y0=11), 'temple', 4, 1, 1, ~joined(b))
    cornice(p, p.box(y1=11))
    p.px[11] = RAMPS['temple'][0]


@of(35)
def _(p):
    b = shape(4)
    b[:12] = False
    b[11] = True
    b[40:] = p.b
    q = Piece(b)
    q.masonry(q.box(), 'temple', 4, 1, 1, ~joined(b))
    p.px = q.px[40:].copy()


@of(2)
def _(p):
    p.lined(p.box(), 'temple', 4, 1, 1)


def corner(p, n):
    front, back = p.box(x1=6), p.box(x0=54)
    c = [(5, 19), (41, 53)] if n == 1 else [(3, 15), (37, 51)]
    if n == 3:
        front, back = p.box(x0=51), p.box(x1=3)
    mid = p.box(c[0][1], 0, c[1][0])
    b = p.b.copy()
    p.scored(mid, 'temple', 2 if n == 1 else 4, 1 if n == 1 else 2)
    slope = mid & (p.y < 12)
    p.carve(slope, 'temple', 1, 5 if n == 1 else 6, 1)
    p.under(front, paint(4), 0)
    p.under(back, paint(2), 0)
    for i, (x0, x1) in enumerate(c):
        tall = i == (0 if n == 1 else 1)
        cap = 11 if tall else 0
        p.carve(p.box(x0, 0, x1, cap), 'marble', 1, 5, 1)
        p.column(x0, x1, cap, 92, 'marble')
        p.carve(p.box(x0, 92, x1), 'marble', 1, 5, 1)


of(1, 3)(corner)


@of(8)
def _(p):
    p.carve(p.box(), 'marble', 1, 5, 1)
    p.halo = p.outside(free=~solid(p.b)) & ((p.y < 11) | (p.y >= 92))
    p.halo |= p.box(y0=11, y1=92) & ((p.x < 2) | (p.x >= 14))
    p.column(2, 14, 11, 92, 'marble')
    p.carve(p.box(2, 92, 14), 'marble', 1, 5, 1)


@of(9, 10)
def _(p, n):
    line = joined(p.b, 3)
    dark = p.outside([(0, 15 if n == 9 else 0)])
    v = p.x if n == 9 else 15 - p.x
    p.scored(~dark, 'temple', np.where(v > 9, 2 if n == 10 else 1, 4 if n == 10 else 2), 1)
    edge = p.b & (shift(dark, 0, 1, False) | shift(dark, 0, -1, False) | shift(dark, -1, 0, False))
    p.put(edge & (p.y < 62), level('temple', np.array(6.0)))
    p.put(dark, 0)


@of(16)
def _(p):
    line = joined(p.b, 3)
    dark = p.outside([(0, 0)])
    p.scored(p.box(), 'street', np.where(p.x < 8, 2, 4), 1)
    p.put(p.b & shift(dark, 0, -1, False), level('street', np.array(5.0)))
    p.halo = dark


@of(86)
def _(p):
    """The top of piece 16, where the rough wall meets it."""
    p.scored(p.box(), 'street', np.where(p.x < 8, 2, 4), 1)
    p.under(p.box(x1=7, y1=11), paint(88), 0)


@of(36)
def _(p):
    p.masonry(p.box(), 'temple', 2.4, 1, .6, ~joined(p.b, 3))
    p.carve(p.box(4, 42, 16, 80), 'marble', 1, 5)
    p.under(p.outside(free=~solid(p.b)) & p.box(0, 42, 11, 80), Piece_of('temple', 2), 0)
    p.carve(p.box(0, 80, 16), 'marble', 1, 5)
    p.carve(p.box(10, 0, 16, 42), 'temple', 1, 5)


def Piece_of(ramp, v, w=56, h=104):
    """A plain area."""
    q = Piece(np.zeros((h, w), bool))
    q.px[:] = RAMPS[ramp][v]
    return q


# Doors

@of(6, 34)
def _(p, n):
    top = 18 if n == 6 else 16
    jamb0, jamb1 = (4, 12), (44, 53)
    p.px[:] = 0
    p.carve(p.box(2, 0, 54, top), 'marble', 1.4, 5.4, .6)
    s = solid(p.b)
    p.masonry(p.box(*[jamb0[0], top, jamb0[1]]) | p.box(jamb1[0], top, jamb1[1]), 'marble', 3.4, .4, .5)
    out = np.zeros_like(p.b)
    for y in range(p.h):
        xs = np.where(p.b[y])[0]
        a, b = (xs[0], xs[-1]) if y < top - (2 if n == 6 else 0) and len(xs) else (3, 53) if y else (56, 56)
        out[y, :a] = out[y, b + 1:] = True
    if n == 6:
        p.under(out, paint(4), 24)
        p.put(out & (p.y >= top), 0)
    else:
        p.halo = out
    p.put(p.box(12, top, 44), 0)
    p.put(p.box(12, top, 44, top + 2), RAMPS['temple'][0])


@of(5)
def _(p):
    s = solid(p.b)
    hole = p.outside([(p.h - 1, 28)], ~s)
    p.masonry(p.box(), 'marble', 3.4, .4, .5)
    p.put(hole, 0)
    out = np.zeros_like(p.b)
    for y in range(p.h):
        xs = np.where(s[max(0, y - 1):y + 2].any(axis=0))[0]
        a, b = max(4, xs[0]), min(51, xs[-1])
        out[y, :a] = out[y, b + 1:] = True
    p.under(out, paint(4), 32)
    p.put(out & (p.y >= 16), 0)
    p.put(hole & shift(~hole & ~out, 0, -1, False), RAMPS['temple'][0])


@of(7)
def _(p):
    p.px[:] = 0
    p.carve(p.box(4, 2, 36, 13), 'temple', 1, 5)
    p.masonry(p.box(4, 17, 9) | p.box(31, 17, 36), 'temple', 4, 1, .5)
    s = solid(p.b)
    out = p.outside(free=~s)
    p.put(out, 0)


# Floors

@of(12, 13)
def _(p, n):
    p.masonry(p.box(), 'floor', 4, 1, 1, solid(joined(p.b, 1)))
    p.px[0] = np.where(p.b[0] | shift(p.b, 0, 1)[0], RAMPS['floor'][5], RAMPS['floor'][4])


@of(50)
def _(p):
    p.masonry(p.box(), 'earth', 4, 2, 0, solid(joined(p.b, 2)))
    p.px[0] = np.where(p.b[0] | shift(p.b, 0, 1)[0], RAMPS['earth'][5], RAMPS['earth'][4])


def broken(p, n):
    """The edge of a pit: the paving ends in a broken lip, and the rest is black.
    The hole starts where a hero falls, so it takes most of the piece."""
    ramp = 'floor' if n in (11, 14) else 'earth'
    floor = paint(13 if ramp == 'floor' else 50)
    room = {11: 11, 14: 11, 51: 7, 52: 7}[n]
    jag = np.array([0, -1, 1, 0, -3, -2, -5, -4])[p.y]
    d = (p.x if n in (11, 51) else p.w - 1 - p.x) - room - jag      # below 0: paving
    p.px[:] = 0
    p.under(d < 0, floor, 0)
    p.put((d < 0) & (d >= -2), RAMPS[ramp][2])
    p.put((d < 0) & (d >= -4) & (p.y == 0), RAMPS[ramp][6])


of(11, 14, 51, 52)(broken)


@of(106, 135, 136, 137)
def _(p, n):
    s = p.b
    v = np.where(s, 5.4, 2.2) + (s & ~shift(s, -1, 0, False)) - (p.y > 5) * 1.2
    p.put(p.box(), level('marble', v))
    if n != 136:
        for y in range(p.h):
            # the joints are part of the slab: only its slanting ends are outside
            xs = np.where(s[max(0, y - 1):y + 2].any(axis=0))[0]
            p.halo[y] = (p.x[y] < xs[0]) | (p.x[y] > xs[-1])


# Colonnade

@of(17)
def _(p):
    b = p.b.copy()
    q = Piece(b[:20])
    q.lined(q.box(), 'temple', 4, 1, 1)
    p.px[:20] = q.px
    p.carve(p.box(y0=20, y1=32), 'marble', 1, 5, 1)
    p.put(p.box(y0=32), 0)
    capital(p, 13, 42, 35, 49)
    p.column(18, 38, 49, 90)
    capital(p, 16, 40, 90, 96)


def capital(p, x0, x1, y0, y1, ramp='marble', lo=1, hi=5):
    s = solid(p.b)
    w = p.box(x0, y0, x1, y1)
    p.carve(w, ramp, lo, hi, 1, 2)
    p.put(w & p.outside(free=~s), 0)


@of(19, 20)
def _(p, n):
    left = n == 19
    wall = p.box(x1=20, y1=20) if left else p.box(x0=36, y1=20)
    b = p.b & wall
    q = Piece(b[:20])
    q.lined(q.box(), 'temple', 4, 1, 1)
    p.px[:] = 0
    p.px[:20] = np.where(wall[:20], q.px, 0)
    dith = solid(p.b)
    # the arch: its stones, a dark groove, and the shell in the middle
    arch = (dith | p.b) & (p.y < 31)
    p.masonry(arch, 'marble', 3, 1, 0)
    shell = p.outside([(26, 45 if left else 10)], dith)
    p.carve(shell & (p.y < 36), 'mirror', 1, 3.6, 0)
    p.carve(shell & p.b & (grey(p.b) > .6) & (p.y < 34), 'bronze', 2, 6, 0)
    band = p.box(x1=11, y0=20, y1=29) if left else p.box(x0=45, y0=20, y1=29)
    p.carve(band & dith, 'marble', 1, 5, 1)
    x = (0, 31) if left else (25, 56)
    capital(p, x[0], x[1], 29, 43)
    b = p.b[43:84].mean(axis=0)
    xs = [i for i in range(x[0], x[1]) if b[i] > .1]
    p.column(xs[0], xs[-1] + 1, 43, 84)
    capital(p, x[0], x[1], 84, 92)
    p.carve(p.box(y0=89), 'marble', 1, 5, 1)
    c = p.outside(free=~dith) & (p.y >= 84) & (p.y < 93)
    p.put(c, 0)


@of(18, 21)
def _(p, n):
    q = Piece(p.b[:20])
    q.lined(q.box(), 'temple', 4, 1, 1)
    p.px[:20] = q.px
    p.carve(p.box(y0=20, y1=32), 'marble', 1, 5, 1)
    x = (0, 6) if n == 18 else (10, 16)
    b = p.b[34:90].mean(axis=0)
    xs = np.where(b > .1)[0]
    p.column(xs[0], xs[-1] + 1, 0, 92, 'marble', top=4.2)
    p.carve(p.box(xs[0], 92, xs[-1] + 1), 'marble', 1, 5)


@of(22)
def _(p):
    p.carve(p.box(), 'marble', 1, 5, 1, 2)
    p.put(p.outside(free=~solid(p.b)), 0)
    xs = np.where(p.b[16:78].mean(axis=0) > .1)[0]
    p.put(p.box(y0=15, y1=79), 0)
    p.column(xs[0], xs[-1] + 1, 15, 79)


# Statues and furniture

@of(23, 24, 25, 26, 27)
def _(p, n):
    p.body('marble', 1, 4.8, side=2)


@of(28, 31, 104, 105)
def _(p, n):
    p.body('wood', 2, 5.6, side=1.2)


@of(32, 33)
def _(p, n):
    p.carve(p.box(), 'wood', 1.4, 6, 1)
    s = solid(p.b)
    p.put(p.outside([(p.h - 1, 28 if n == 32 else 11)], ~s), 0)


@of(29, 30, 37)
def _(p, n):
    p.body('iron', 1, 5.4, side=0)


@of(38, 39)
def _(p, n):
    p.body('iron', 1, 5, side=1.5)


@of(40)
def _(p):
    out = p.body('bronze', 1, 6, side=2.4)
    p.carve(p.box(y1=32) & ~out, 'iron', 1, 5, 0)
    p.halo |= p.box(y1=31) & ~solid(p.b)      # the wall shows between the chains


@of(134)
def _(p):
    s = solid(p.b)
    r = np.hypot(p.x - 27.5, p.y - 28.4)
    p.halo = r >= 21.2
    g = grey(p.b)
    p.put(r <= 18, level('mirror', 1 + 5.4 * g))
    ring = (r > 17.6) & (r < 21.2)
    p.put(ring, level('bronze', 3.6 + 1.2 * (r < 20) - (p.x + p.y - 56) / 14))


# House fronts

def bricks(p, where=None, base=4):
    p.masonry(p.box() if where is None else where, 'street', base, 1, .8)


@of(44, 68, 42, 43)
def _(p, n):
    bricks(p)
    if n in (44, 68):
        p.carve(p.box(y1=4), 'street', 1, 6)
    if n in (42, 43):
        s = solid(p.b)
        gap = p.outside(free=~s) & (blocks(~s) == np.bincount(blocks(~s)[~s]).argmax())
        if n == 42:
            p.halo = gap
        else:
            p.put(gap, 0)


def front(p, frame, hole, cols=(), base=None, holes=()):
    """A part of a house front with a window or a door."""
    bricks(p)
    for f in frame:
        p.carve(p.box(*f), 'marble', 1, 5, 1)
    for h in (hole,) + tuple(holes):
        p.put(p.box(*h), 0)
        p.px[h[1]:h[3], h[2] - 1] = RAMPS['marble'][2]
    for c in cols:
        p.column(*c, 'marble', top=4.2)


@of(41)
def _(p):
    front(p, [(0, 0, 56, 6), (6, 6, 50, 72)], (17, 7, 39, 64), [(8, 16, 12, 59), (40, 48, 12, 59)])


@of(47)
def _(p):
    front(p, [(5, 5, 51, 10), (8, 12, 15, 50), (41, 12, 48, 50), (6, 50, 50, 52)], (15, 15, 42, 50))
    p.put(p.box(y1=5), RAMPS['street'][1])
    p.put(p.box(y0=10, y1=12), RAMPS['street'][1])


@of(49)
def _(p):
    front(p, [(6, 12, 50, 16), (14, 0, 21, 11), (35, 0, 42, 11)], (21, 0, 35, 11))


@of(94)
def _(p):
    front(p, [(8, 16, 48, 64)], (18, 20, 39, 56), [(8, 17, 20, 50), (40, 48, 20, 50)])
    p.carve((p.y < 16) & (abs(p.x - 28) < 7 + 1.7 * p.y), 'marble', 1, 5, 1)


@of(117)
def _(p):
    front(p, [(0, 0, 56, 45)], (15, 7, 41, 40))


@of(119)
def _(p):
    front(p, [(0, 0, 56, 45)], (10, 7, 24, 39), holes=((33, 7, 47, 39),))


@of(97, 103)
def _(p, n):
    bricks(p)
    s = solid(p.b)
    n = blocks(~s)
    big = np.bincount(n[~s])
    p.put(~s & (big[np.minimum(n, len(big) - 1)] > 40), 0)
    n = blocks(s)
    p.put(s & (np.bincount(n.ravel())[n] < 4), 0)


@of(45)
def _(p):
    p.carve(p.box(), 'marble', 1, 5.4, 1)
    p.put(p.box(12, 16, 42, 63), 0)
    p.put(p.box(y0=14, x1=4, y1=69) | p.box(y0=14, x0=52, y1=69) | p.box(y1=7, x1=15) | p.box(y1=7, x0=40), RAMPS['brick'][2])
    p.carve(p.box(y0=74), 'marble', 1, 4, 1)


# Old brick inside the houses

@of(77, 69, 76, 74)
def _(p, n):
    line = joined(p.b, 3)
    base = 4
    if n == 77:
        p.lined(p.box(), 'brick', base, 1, .8, 3)
        return
    near = np.zeros(p.b.shape)
    for d in range(6, 0, -1):
        a = np.zeros_like(p.b)
        for dy in range(-min(d, 3), min(d, 3) + 1):
            a |= shift(p.b, dy, d, False) | shift(p.b, dy, -d, False) | shift(p.b, dy, 0, False)
        near[a] = d
    near[p.b] = .5
    p.lined(p.box(), 'brick', base, 1, .8, 3)
    p.put((near == 0) | (near > 4), RAMPS['brick'][1] if n == 69 else 0)
    if n == 74:
        p.halo = (near == 0) | (near > 4)
    p.put(near == 4, RAMPS['brick'][2])


@of(75)
def _(p):
    p.body('moss', .6, 3.4, side=1)


@of(71)
def _(p):
    p.carve(p.box(), 'marble', 1, 4.6, 1)
    p.carve(p.box(y1=6), 'marble', 1, 5, 1)


@of(72, 73)
def _(p, n):
    """Shelves: each book has its own colour, a row of scrolls at the ends."""
    names = ('red', 'green', 'blue', 'wood', 'red', 'bone')
    s = solid(p.b)
    p.put(p.box(), RAMPS['wood'][0])
    for r in range(3):
        y0, y1 = r * 16, r * 16 + 14
        for x in range(p.w):
            k = names[((x // 4) * 5 + r * 3) % 6]
            col = p.b[y0:y1, x]
            g = grey(p.b)[y0:y1, x]
            v = np.where(col | s[y0:y1, x], 1 + 2.4 * g, -1)
            if k in ('wood', 'bone'):
                v = np.where(v > 0, v + 1.6, v)
            for y in range(y0, y1):
                if v[y - y0] > 0:
                    p.px[y, x] = level(k, np.array(v[y - y0]))
        p.px[y1:y1 + 2] = [[RAMPS['wood'][5]] * p.w, [RAMPS['wood'][2]] * p.w]


@of(70)
def _(p):
    p.carve(p.box(), 'marble', 0, 4)
    p.put(p.outside(free=~solid(p.b)), 0)


@of(48)
def _(p):
    p.body('earth', 1, 6, side=1)


@of(53, 54, 55, 56, 57, 58, 66, 67, 118, 65)
def _(p, n):
    p.body('earth', 1.4, 6, 0 if n == 58 else None, 1.6)


@of(62, 63)
def _(p, n):
    p.body('bone', 1, 5.4, 0, 0)


@of(133)
def _(p):
    p.body('earth', 1, 5.4, side=.6)


# Halls with rough walls

def rough(p, where=None):
    s = solid(p.b)
    v = np.where(s, 3.8, 2) + (s & ~shift(s, -1, 0)) - .8 * (~s & shift(s, -1, 0))
    p.put(p.box() if where is None else where, level('rough', v))


@of(88, 46)
def _(p, n):
    rough(p)


@of(85)
def _(p):
    rough(p)
    s = solid(p.b)
    hole = p.outside([(30, 28)], ~s)
    ring = np.zeros_like(p.b)
    for y in range(p.h):
        ring[y, 9:47] = True
    arch = ring & (np.hypot((p.x - 27.5) * .95, np.minimum(0, p.y - 20)) < 19.5)
    p.carve(arch & ~hole, 'marble', 1, 5.4, 1)
    p.put(hole, 0)


@of(83)
def _(p):
    line = joined(p.b, 3)
    p.put(p.box(), level('rough', 2.6 - 1.4 * line + .8 * (shift(line, -1, 0) & ~line)))
    arms = p.box(6, 4, 13, 27) | p.box(18, 0, 27, 29) | p.box(37, 0, 43, 26) | p.box(45, 0, 53, 25)
    p.carve(arms & p.b & ((p.y % 8 != 3) | (grey(p.b) > .9)), 'iron', 2, 5.4, 0)


@of(81)
def _(p):
    p.carve(p.box(), 'marble', 1, 5, 1)
    s = solid(p.b)
    p.put(~s, 0)
    out = np.zeros_like(p.b)
    for y in range(p.h):
        out[y] = abs(p.x[y] - 27.5) > 2.5 + 1.15 * y + (y > 10) * (y - 10) * .2
    p.under(out, paint(88), 0)


@of(84, 87)
def _(p, n):
    rough(p)
    left = n == 84
    s = solid(p.b)
    n = blocks(s)
    big = np.bincount(n.ravel())[n] > 7
    p.carve((p.box(x0=26) if left else p.box(x1=30)) & s & big, 'marble', 1, 4.8, 1)
    for y in range(p.h):
        near = np.where(p.b[max(0, y - 1):y + 2].any(axis=0))[0]
        if left:
            p.px[y, near[-1] + 1 if y > 17 else np.where(p.b[y])[0][-1] + 1:] = 0
        else:
            p.px[y, :near[0] if y > 17 else np.where(p.b[y])[0][0]] = 0
    a = (8, 23) if left else (33, 48)
    p.carve(p.box(a[0], 0, a[1], 3), 'marble', 1, 5)
    p.column(a[0], a[1], 3, 64, 'marble', top=4.2)


@of(96, 99, 102)
def _(p, n):
    s = solid(p.b)
    p.carve(p.box(), 'marble', 1, 5.4, 1)
    out = p.outside(free=~s)
    p.halo = out


@of(91)
def _(p):
    p.carve(p.box(), 'marble', 1, 4.4, 1)
    p.put(p.box(17, 10, 39, 56), 0)


@of(98)
def _(p):
    p.carve(p.box(), 'marble', 1, 5.4, 1)
    p.put(p.box(14, 12, 42), 0)
    p.under(p.box(x1=4, y0=12) | p.box(x0=53, y0=12), paint(88), 32)


@of(101)
def _(p):
    p.carve(p.box(), 'marble', 1, 5, 1)
    for x0, x1 in ((0, 14), (42, 56)):
        for x in range(x0, x1):
            m = p.b[7:, x].mean()
            p.px[7:, x] = level('marble', np.array(2 + 3.6 * m - (x - x0) * .06))
    r = np.hypot((p.x - 28) * .92, np.minimum(0, p.y - 34))
    p.put(p.box(14, 7, 42), level('marble', 3))
    p.put(p.box(14, 7, 42) & (r < 17) & (p.y < 36), level('marble', 4 + 1.2 * p.b))
    p.put(p.box(16, 24, 42) & (r < 11.6), 0)
    heap = p.box(16, 32, 42) & (abs(p.x - 27.5) < (p.y - 29) * .85)
    p.put(heap, level('ember', 0))
    p.put(heap & (p.b | shift(p.b, 0, -1)), level('ember', np.clip((p.y - 33) / 5, 0, 3)))
    p.put(heap & (p.y > 44), level('earth', 1 + 2 * p.b))


@of(78)
def _(p):
    p.carve(p.box(), 'earth', 1, 4.6, 1)
    s = solid(p.b)
    n = blocks(s)
    p.put(p.outside(free=~s) | s & (np.bincount(n.ravel())[n] < 4), 0)


@of(108, 132)
def _(p, n):
    p.carve(p.box(), 'temple', 1, 6, 1)
    s = solid(p.b)
    p.put(p.outside([(p.h - 1, p.w - 1 if n == 108 else 0)], ~s), 0)


# The dragon's hall: fallen walls

@of(93, 95, 82)
def _(p, n):
    s = solid(p.b)
    s = solid(s)
    p.masonry(p.box(), 'temple', 4, 1, 1, s)
    sm = blocks(s)
    big = np.bincount(sm[s])
    small = s & (big[np.minimum(sm, len(big) - 1)] < 24)
    count = sum(shift(small, dy, dx, False).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    p.put(p.outside(free=~s), 0)
    leaf = (small | (count >= 3)) & (small | ~s)
    p.put(leaf, level('moss', 1.4 + (count > 4) + .8 * ~shift(leaf, -1, 0, False)))


@of(130, 131)
def _(p, n):
    p.px[:] = 0
    s = solid(p.b)
    p.carve(s, 'temple', 1, 5)
    x = p.box(12, 9, 34) if n == 130 else p.box(22, 9, 44)
    leaf = x & ~p.outside(free=~s)
    p.carve(leaf, 'wood', 1.4, 5.2, 1)
    for a, b in ((29, 40), (62, 69)):
        p.carve(leaf & p.box(y0=a, y1=b) & s, 'iron', 2, 5)


# Sewers

def pipe(y):
    """The level of the pipe at a line of the view, from 57 to 96."""
    u = (y - 57) / 39
    return 5 - 6 * np.abs(u - .28) * np.where(u < .28, 1.6, 1)


@of(109)
def _(p):
    p.masonry(p.box(y1=57), 'sewer', 4, 2, 1)
    p.carve(p.box(y0=49, y1=57), 'sewer', 1, 6, 1)
    b = p.b.copy()
    v = pipe(p.y)
    ring = np.zeros_like(b)
    for y in range(60, 96):
        w = b[y] & shift(b, 0, 2)[y] | b[y] & shift(b, 0, -2)[y]
        for x0, x1 in ((7, 14), (39, 46)):
            ring[y, x0:x1] = w[x0:x1]
    r = joined(ring, 3)
    v = v + 1.2 * r - 1.2 * (shift(r, 0, -1) & ~r)
    v -= 1.0 * (p.y == 65) + .8 * (p.y == 58) + .8 * (p.y == 76) - .6 * (p.y == 66)
    p.put(p.box(y0=57, y1=97), level('pipe', v))
    p.carve(p.box(y0=97), 'sewer', 1, 5.4, 1)


def ringed(p, cx, cy, r, shiftx):
    """The mouth of a pipe: an iron rim, and the inside in rings, darker to the end."""
    d = np.hypot(p.x - cx, p.y - cy)
    e = np.hypot(p.x - cx - shiftx * np.clip(1 - d / r, 0, 1), p.y - cy)
    lit = (p.x - cx) + (p.y - cy)
    # black, with the rings of the original as dark dots, and a lip that the
    # light reaches at the lower right
    p.put(d < r, np.where(p.b & (e > 5), level('pipe', 3 * np.ones_like(d)), 0))
    p.put((d < r) & (d >= r - 2.4), level('pipe', np.where(lit > 8, 3, np.where(lit > -8, 2, 1))))
    rim = (d >= r) & (d < r + 3.4)
    p.put(rim, level('iron', 3 + 1.2 * (d < r + 2.2) - lit / 16))
    return d >= r + 3.4


@of(110)
def _(p):
    p.halo = ringed(p, 27.5, 28.4, 17.6, 0)


@of(111, 112)
def _(p, n):
    p.masonry(p.box(), 'sewer', 4, 2, 1)
    side = p.box(x0=30) if n == 111 else p.box(x1=26)
    p.under(side & p.box(y0=1), paint(109), 48)
    ringed(p, 26 if n == 111 else 29, 28.4, 17.6, 7 if n == 111 else -7)


@of(114)
def _(p):
    p.under(p.box(), paint(109), 40)
    s = solid(p.b)
    p.put(p.box(6, 0, 50, 17) & ~s, 0)
    p.masonry(p.box(y1=17) & s, 'sewer', 4, 2, 1)
    heap = np.zeros_like(p.b)
    for y in range(18, 56):
        half = 5 + (y - 18) * .47
        heap[y] = abs(p.x[y] - 26) < half
    p.carve(heap, 'earth', 1, 6, 1)


@of(121, 138, 139)
def _(p, n):
    p.under(p.box(), paint(109), 104 - p.h)
    if n != 121:
        # the mouth of the pipe comes down behind the drain
        ringed(p, 29 if n == 138 else 26, 28.4 - 40, 17.6, 0)
        keep = np.hypot(p.x - (29 if n == 138 else 26), p.y + 11.6) >= 21
    else:
        keep = p.box()
    p.carve((p.b | dotted(p.b) | solid(p.b)) & keep, 'iron', .6, 4, .6)


# ---------------------------------------------------------------------------

def finish(n):
    """The indexes of piece n. What is outside the thing is transparent."""
    p = paint(n)
    out = p.px.copy()
    out[p.halo] = CLEAR
    return out


def main(args):
    for n in [int(a) for a in args if a != '-v'] or sorted(SHAPES):
        px = finish(n)
        vp.save(pics.path('png', f'scenery/{n:03}'), px.shape[1], px.shape[0], px.astype(np.uint8).tobytes())


if __name__ == '__main__':
    main(sys.argv[1:])
