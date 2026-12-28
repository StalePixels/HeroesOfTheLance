#!/usr/bin/env python3
"""Paints the figures: the heroes, the foes, the dragon and what flies.

usage: figures.py [SET ...]          paints art/SET/*.png and writes the palette
       figures.py sheet [SET ...]    build/sheets/SET.png: the original beside ours

The shapes come from the player's disk image, through tools/pics.py. A design
(figures_heroes.py, figures_foes.py, figures_others.py) has for each set:

  colours    index: (red, green, blue), levels 0 to 7. 0 is black, 3 is clear
  materials  name: indexes, from dark to light
  solid      materials that also colour a large clear area, such as a shield.
             In the others a large clear area is a hole, and black
  base       the material of all that has no other
  behind     materials that also colour what is behind them, such as a cloak
  parts      marks that many frames share, relative to a corner
  frames     name of the picture: marks

Marks are separated by ;, and a later one covers an earlier one:

  MATERIAL x,y x,y            a box
  MATERIAL x,y x,y x,y ...    a polygon
  @PART x,y                   a part, with its corner here
  hole ...                    its clear pixels are a hole
  eye ...                     its clear pixels get the brightest eye colour

A clear pixel of the original gets the darkest step of its material. A light
one gets the others, by the light: from above and from the front.
"""
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import pics  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

BLACK, CLEAR = 0, 3


def rgb(level):
    return tuple((v * 255 + 3) // 7 for v in level)


def palette(design):
    out = [0] * 48
    out[9:12] = [255, 0, 255]
    for i, c in design['colours'].items():
        out[3 * i:3 * i + 3] = rgb(c)
    return out


def marks(text, parts, dx=0, dy=0):
    for op in text.split(';'):
        name, *points = op.split()
        points = [tuple(int(v) for v in p.split(',')) for p in points]
        points = [(x + dx, y + dy) for x, y in points]
        if name[0] == '@':
            yield from marks(parts[name[1:]], parts, *points[0])
        else:
            yield name, points


def area(points, W, H):
    """The pixels of a box or a polygon, with its edges."""
    pad = 40
    im = Image.new('1', (W + 2 * pad, H + 2 * pad))
    d = ImageDraw.Draw(im)
    at = [(x + pad, y + pad) for x, y in points]
    if len(at) == 1:
        d.point(at, 1)
    elif len(at) == 2:
        d.rectangle(at, 1)
    else:
        d.polygon(at, 1, 1)
    px = im.load()
    return {(x, y) for y in range(H) for x in range(W) if px[x + pad, y + pad]}


def near(p):
    x, y = p
    return ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))


def holes(clear):
    """Clear pixels in a block of 2 x 3 or more, and those between them."""
    out = set()
    for x, y in clear:
        for w, h in ((2, 3), (3, 2)):
            block = {(x + i, y + j) for i in range(w) for j in range(h)}
            if block <= clear:
                out |= block
    return out | {(x, y) for x, y in clear if sum(p in out for p in near((x, y))) > 1}


def beside(hole, clear, of, solid):
    """The holes, with the clear pixels, 3 at most, between them and a light one."""
    out = set(hole)
    for x, y in hole:
        for way in (-1, 1):
            for n in range(1, 4):
                p = x + way * n, y
                if p not in clear or of[p] in solid:
                    break
                out.add(p)
    return out


def tidy(of, base, behind, hole):
    """What no mark has: on a line, what is behind a cloak is cloak, and a spot
    of 4 pixels or fewer becomes what is most around it."""
    for name in behind:
        first = {}
        for (x, y), m in of.items():
            if m == name:
                first[y] = min(x, first.get(y, x))
        for (x, y), m in of.items():
            if m == base and x < first.get(y, 0):
                of[x, y] = name
    left = {p for p, m in of.items() if m == base and p not in hole}
    while left:
        spot = todo = {left.pop()}
        while todo:
            todo = {q for p in todo for q in near(p)} & left
            left -= todo
            spot = spot | todo
        around = [of[q] for p in sorted(spot) for q in near(p) if q in of and q not in spot and q not in hole]
        if len(spot) < 5 and around:
            most = max(sorted(set(around)), key=around.count)
            for p in spot:
                of[p] = most


def open_up(out, black, W, H):
    """Large black areas become clear. A line of black stays round the figure."""
    core = {(x, y) for x, y in black if all((x + i, y + j) in black or out.get((x + i, y + j), CLEAR) == CLEAR
                                            for i in (-1, 0, 1) for j in (-1, 0, 1))}
    for p in core:
        out[p] = CLEAR


def paint(pic, design):
    W, H = pic.w * 8, pic.h
    plain = pic.plain()
    inside = {(x, y) for y in range(H) for x in range(W) if plain[y * W + x] != CLEAR}
    light = {p for p in inside if pic.on(*p)}
    hole = holes(inside - light)
    of = dict.fromkeys(inside, design['base'])
    special, forced = {}, set()
    for name, points in marks(design['frames'][pic.id.split('/')[1]], design.get('parts', {})):
        for p in area(points, W, H) & inside:
            if name == 'hole':
                forced.add(p)
            elif name == 'eye':
                if p not in light:
                    special[p] = design['materials']['eye'][-1]
            else:
                of[p] = name
    tidy(of, design['base'], design.get('behind', ()), hole)
    out = bytearray([CLEAR]) * (W * H)
    solid = design.get('solid', ())
    hole = beside({p for p in hole if of[p] not in solid}, inside - light, of, solid)
    for x, y in inside:
        p, ramp = (x, y), design['materials'][of[x, y]]
        if p in special:
            v = special[p]
        elif p not in light:
            v = BLACK if p in forced or p in hole else ramp[0]
        else:
            same = lambda dx, dy: (x + dx, y + dy) in light and of[x + dx, y + dy] == of[p]
            up, down, back, front = same(0, -1), same(0, 1), same(-1, 0), same(1, 0)
            step = (not up) - (not down) + (not front) - (not back)
            if len(ramp) == 4:
                v = ramp[3 if step > 0 else 1 if step < 0 else 2]
            else:
                v = ramp[2 if step >= 0 and len(ramp) > 2 else 1]
        out[y * W + x] = v
    got = {(x, y): out[y * W + x] for y in range(H) for x in range(W)}
    open_up(got, {p for p in hole | forced if got.get(p) == BLACK}, W, H)
    for (x, y), v in got.items():
        out[y * W + x] = v
    im = Image.frombytes('P', (W, H), bytes(out))
    im.putpalette(palette(design))
    return im


def designs():
    import figures_foes
    import figures_heroes
    import figures_others
    return {**figures_heroes.DESIGNS, **figures_foes.DESIGNS, **figures_others.DESIGNS}


def show(im, back, zoom):
    pal = im.getpalette()
    out = Image.new('RGB', im.size)
    out.putdata([back if v == CLEAR else tuple(pal[3 * v:3 * v + 3]) for v in im.getdata()])
    return out.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def sheet(set_, group, design, zoom=4):
    """Three rows for each line of frames: the original, ours on grey, ours on black."""
    wide = max(p.w * 8 for p in group) * zoom + 6
    across = max(1, 1500 // wide)
    lines = [group[i:i + across] for i in range(0, len(group), across)]
    tall = max(p.h for p in group) * zoom + 4
    out = Image.new('RGB', (across * wide, len(lines) * (3 * tall + 14)), (90, 60, 110))
    d = ImageDraw.Draw(out)
    for n, line in enumerate(lines):
        top = n * (3 * tall + 14)
        for i, p in enumerate(line):
            d.text((i * wide, top), p.id, fill=(255, 255, 0))
            plain = Image.frombytes('P', (p.w * 8, p.h), p.plain())
            plain.putpalette([0] * 45 + [255] * 3)
            ours = paint(p, design)
            for k, (im, back) in enumerate(((plain, (60, 60, 70)), (ours, (73, 73, 73)), (ours, (0, 0, 0)))):
                out.paste(show(im, back, zoom), (i * wide, top + 12 + k * tall))
    path = os.path.join(pics.TOP, 'build', 'sheets', set_ + '.png')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    print(path, out.size)


def main(args):
    sheets = args[:1] == ['sheet']
    all_, groups = designs(), {}
    for p in pics.catalogue():
        groups.setdefault(p.set, []).append(p)
    for set_ in args[sheets:] or all_:
        if sheets:
            sheet(set_, groups[set_], all_[set_])
            continue
        for p in groups[set_]:
            path = pics.path('png', p.id)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            paint(p, all_[set_]).save(path)
        pics.main(['palette', set_, path])


if __name__ == '__main__':
    main(sys.argv[1:])
