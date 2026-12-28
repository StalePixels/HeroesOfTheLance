"""Turns a dithered black and white drawing into a painting in flat steps.

light() takes the drawing's bits and gives the light at each pixel, 0 to 1: a
dither becomes its share of set pixels, and a line stays a line. Canvas then
paints materials over it: a region is a polygon with a material, and each
material is a ramp of colours from dark to light. Colours have 3 bits each of
red, green and blue, written as three digits 0 to 7.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(TOP, 'tools'), os.path.join(TOP, 'tools', 'map')]
CLEAR = 227


def shift(a, dx, dy):
    """The picture moved: out[y, x] = a[y + dy, x + dx], with the edge repeated."""
    h, w = a.shape[:2]
    ys, xs = np.clip(np.arange(h) + dy, 0, h - 1), np.clip(np.arange(w) + dx, 0, w - 1)
    return a[ys][:, xs]


def window(a, n):
    """The mean in a square of 2n + 1 pixels."""
    a = a.astype(float)
    a = sum(shift(a, d, 0) for d in range(-n, n + 1))
    return sum(shift(a, 0, d) for d in range(-n, n + 1)) / (2 * n + 1) ** 2


def blur(a, s):
    """A Gaussian of width s."""
    n = max(1, int(3 * s + .5))
    k = [math.exp(-d * d / (2 * s * s)) for d in range(-n, n + 1)]
    for flat in (True, False):
        a = sum(v * shift(a, d * flat, d * (not flat)) for v, d in zip(k, range(-n, n + 1))) / sum(k)
    return a


def dithered(bits):
    """Where the pixels alternate in a block of 3 x 2 or 2 x 3."""
    h, w = bits.shape
    out = np.zeros((h, w), bool)
    b = bits.astype(int)
    for bw, bh in ((3, 2), (2, 3)):
        ok = np.ones((h - bh + 1, w - bw + 1), bool)
        for y in range(bh):
            for x in range(bw):
                ok &= (b[y:h - bh + 1 + y, x:w - bw + 1 + x] ^ (x + y & 1)) == b[:h - bh + 1, :w - bw + 1]
        for y in range(bh):
            for x in range(bw):
                out[y:h - bh + 1 + y, x:w - bw + 1 + x] |= ok
    return out


def even(a, s, r, turns=1):
    """Evens out what is nearly the same, and keeps the edges: a bilateral filter."""
    n = int(2 * s + .5)
    for _ in range(turns):
        total, weight = np.zeros(a.shape), np.zeros(a.shape)
        for dy in range(-n, n + 1):
            for dx in range(-n, n + 1):
                v = shift(a, dx, dy)
                g = math.exp(-(dx * dx + dy * dy) / (2 * s * s)) * np.exp(-(v - a) ** 2 / (2 * r * r))
                total += g * v
                weight += g
        a = total / weight
    return a


def light(bits):
    """The light at each pixel, with crisp edges."""
    b = bits.astype(float)
    t = np.where(dithered(bits), .5, b)
    alone = sum((shift(bits, dx, dy) == bits).astype(int) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 0
    t = np.where(alone & (t != .5), window(b, 1) * .6 + window(b, 2) * .4, t)
    return even(t, 1.0, .22, 2)


def along(a, angle, n=5):
    """Smears the light along a direction (degrees, 0 = right, 90 = down), so
    that a rough dither becomes strands. angle is a number or a picture."""
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.radians(angle)
    c, s = np.cos(r), np.sin(r)
    total = np.zeros(a.shape)
    for d in range(-n, n + 1):
        ys = np.clip(np.rint(yy + d * s), 0, h - 1).astype(int)
        xs = np.clip(np.rint(xx + d * c), 0, w - 1).astype(int)
        total += a[ys, xs] * (n + 1 - abs(d))
    return total / (n + 1) ** 2


def closed(on, r):
    """The set pixels and the gaps between them that a disc of radius r fills."""
    disc = [(x, y) for y in range(-r, r + 1) for x in range(-r, r + 1) if x * x + y * y <= r * r + 1]
    h, w = on.shape
    wide = np.zeros((h + 4 * r, w + 4 * r), bool)
    wide[2 * r:-2 * r, 2 * r:-2 * r] = on
    # the picture goes on past its border
    wide[:2 * r] |= wide[2 * r]
    wide[-2 * r:] |= wide[-2 * r - 1]
    fat = np.logical_or.reduce([shift(wide, x, y) for x, y in disc])
    thin = np.logical_and.reduce([shift(fat, x, y) for x, y in disc])
    return thin[2 * r:-2 * r, 2 * r:-2 * r] | on


def filled(on, most):
    """on, with its holes of at most so many pixels filled."""
    h, w = on.shape
    seen = on.copy()
    out = on.copy()
    for y, x in zip(*np.nonzero(~on)):
        if seen[y, x]:
            continue
        hole, todo, edge = [], [(y, x)], False
        seen[y, x] = True
        while todo:
            v, u = todo.pop()
            hole.append((v, u))
            for b, a in ((v + 1, u), (v - 1, u), (v, u + 1), (v, u - 1)):
                if not (0 <= b < h and 0 <= a < w):
                    edge = True
                elif not seen[b, a]:
                    seen[b, a] = True
                    todo.append((b, a))
        if not edge and len(hole) <= most:
            out[tuple(np.array(hole).T)] = True
    return out


def inside(size, polygons):
    """Where the polygons are. polygons is one list of points, or a list of lists."""
    if isinstance(polygons[0][0], (int, float)):
        polygons = [polygons]
    im = Image.new('L', size)
    d = ImageDraw.Draw(im)
    for p in polygons:
        d.polygon([tuple(q) for q in p], fill=1, outline=1)
    return np.array(im, bool)


def flowing(shape, lines):
    """The direction at each pixel, from lines (x0, y0, x1, y1): the nearest count most."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    c = np.zeros(shape)
    s = np.zeros(shape)
    for x0, y0, x1, y1 in lines:
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        g = 1 / (1 + (xx - x0 - t * dx) ** 2 + (yy - y0 - t * dy) ** 2) ** 1.5
        a = 2 * math.atan2(dy, dx)
        c += g * math.cos(a)
        s += g * math.sin(a)
    return np.degrees(np.arctan2(s, c) / 2)


class Canvas:
    """A picture in the making. Each pixel has a material and a light, 0 to 1."""

    def __init__(self, bits, ramps, sun=(1, -1), gap=4):
        self.bits = bits.astype(bool)
        self.h, self.w = bits.shape
        self.light = light(bits)
        self.known = filled(closed(self.bits, gap), 400)
        self.sun = np.array(sun) / math.hypot(*sun)
        self.ramps, self.first, n = {}, {}, 1
        for name, text in ramps.items():
            self.ramps[name] = text.split()
            self.first[name] = n
            n += len(self.ramps[name])
        if n > CLEAR:
            sys.exit(f'{n} colours')
        self.names = list(self.ramps)
        self.mat = np.full((self.h, self.w), -1)
        self.val = np.zeros((self.h, self.w))
        self.dabs = []

    def mask(self, polygons):
        return inside((self.w, self.h), polygons)

    def region(self, name, polygons, solid=False, flow=None, smear=4, bump=.5, gain=.86, base=.04, wide=5, line=.12, tight=None):
        """Gives polygons a material. The light is the drawing's. The dark
        between lit parts gets the dark steps; solid fills all of the polygon.
        tight fills gaps of that radius only, so that the shadow around a thing
        stays that of what is behind it.
        flow is an angle or lines that the strands of hair follow."""
        m = self.mask(polygons)
        if tight is not None:
            m &= closed(self.bits & m, tight)
        elif not solid:
            m &= self.known
        if not m.any():
            return m
        L = self.light
        if flow is not None:
            L = .25 * L + .75 * along(L, flow if isinstance(flow, (int, float)) else flowing(L.shape, flow), smear)
        f = m.astype(float)
        soft = blur(L * f, wide) / np.maximum(blur(f, wide), 1e-3)
        near = blur(L * f, 1.5) / np.maximum(blur(f, 1.5), 1e-3)
        fat = blur(f, 3)
        gx, gy = (shift(fat, 1, 0) - shift(fat, -1, 0)) / 2, (shift(fat, 0, 1) - shift(fat, 0, -1)) / 2
        form = -(gx * self.sun[0] + gy * self.sun[1]) * 3
        v = base + gain * (.45 * L + .2 * near + .35 * soft) + bump * form * (.25 + .75 * soft)
        v -= line * np.clip(near - L, 0, 1)
        self.val[m] = v[m]
        self.mat[m] = self.names.index(name)
        return m

    def put(self, name, mask, value):
        """Gives the pixels of a mask a material and the light of value, a number or a picture."""
        self.mat[mask] = self.names.index(name)
        self.val[mask] = np.broadcast_to(value, mask.shape)[mask]

    def round(self, mask, s=3):
        """How much each pixel of a mask turns to the light, some -1 to 1, as if the mask was a solid thing."""
        fat = blur(mask.astype(float), s)
        gx, gy = (shift(fat, 1, 0) - shift(fat, -1, 0)) / 2, (shift(fat, 0, 1) - shift(fat, 0, -1)) / 2
        return -(gx * self.sun[0] + gy * self.sun[1]) * s * 2.5

    def shade(self, polygons, by, soft=0):
        """Makes a place lighter or darker."""
        m = self.mask(polygons).astype(float)
        self.val += by * (blur(m, soft) if soft else m)

    def set(self, name, polygons, value):
        """Gives a place a material and one light."""
        m = self.mask(polygons)
        self.mat[m], self.val[m] = self.names.index(name), value

    def void(self, polygons):
        """Black again, where the drawing has no light."""
        m = self.mask(polygons) & ~self.bits
        self.mat[m] = -1

    def dab(self, name, step, *points):
        """Pixels of one step, after everything else."""
        self.dabs.append((name, step, 'point', points))

    def stroke(self, name, step, *points):
        self.dabs.append((name, step, 'line', points))

    def patch(self, name, step, *points):
        self.dabs.append((name, step, 'polygon', points))

    def adopt(self):
        """Gives the set pixels that no region has the material of the nearest region."""
        lone, near = (self.bits | dithered(self.bits)) & (self.mat < 0), self.mat
        for _ in range(self.w + self.h):
            if not (near[lone] < 0).any():
                break
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                near = np.where(near < 0, shift(near, dx, dy), near)
        self.mat = np.where(lone, near, self.mat)
        self.val = np.where(lone, .55 * self.light, self.val)

    def finish(self):
        """The indexes."""
        self.adopt()
        out = np.zeros((self.h, self.w), np.uint8)
        size = np.array([len(self.ramps[n]) for n in self.names] + [1])[self.mat]
        step = np.clip(np.rint(self.val * (size - 1)), 0, size - 1).astype(int)
        # a pixel that agrees with none of its neighbours takes their middle
        for _ in range(3):
            near = np.stack([shift(step, dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy])
            same = np.stack([shift(self.mat, dx, dy) == self.mat for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy])
            friends = ((np.abs(near - step) <= 1) & same).sum(0)
            middle = np.median(np.where(same, near, step), axis=0)
            step = np.where((friends < 2) & (same.sum(0) > 4), np.rint(middle), step).astype(int)
        for i, n in enumerate(self.names):
            m = self.mat == i
            out[m] = self.first[n] + step[m]
        im = Image.fromarray(out)
        d = ImageDraw.Draw(im)
        for name, step, kind, points in self.dabs:
            s = self.first[name] + (step if step >= 0 else len(self.ramps[name]) + step)
            getattr(d, kind)(list(points), fill=s)
        return np.array(im)

    def palette(self, extra=()):
        """768 values. extra has the colours of the program: {index: digits}."""
        pal = [0] * 768
        colours = {self.first[n] + i: c for n in self.names for i, c in enumerate(self.ramps[n])}
        colours.update(extra)
        for i, c in colours.items():
            pal[3 * i:3 * i + 3] = [round(int(v) * 255 / 7) for v in c]
        pal[3 * CLEAR:3 * CLEAR + 3] = [255, 0, 255]
        return pal


def save(path, pixels, palette):
    im = Image.fromarray(pixels)
    im.putpalette(palette)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)


def sheet(path, bits, pixels, palette, scale=4):
    """The original beside the painting, larger and with no smoothing."""
    h, w = bits.shape
    out = Image.new('RGB', (2 * w * scale + 12, h * scale), (70, 70, 70))
    paint = Image.fromarray(pixels)
    paint.putpalette(palette)
    for i, im in enumerate((Image.fromarray(bits.astype(np.uint8) * 255), paint)):
        out.paste(im.convert('RGB').resize((w * scale, h * scale), Image.NEAREST), (i * (w * scale + 12), 0))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
