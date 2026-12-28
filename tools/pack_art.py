#!/usr/bin/env python3
"""Lays our masks out as the game's memory, for the end of the NEX.

usage: pack_art.py data OUT     the masks in 8K pages, the index and palettes
       pack_art.py header OUT   src/game/art.h: the numbers for the program

The program reads the pages from the card to where they stay, then puts the
original's pixels under the masks in place (src/front/compose.c). A picture for
Layer 2 has one byte for each pixel, rows from the top. A sprite is in patterns
of 16 x 16 with 4 bits for each pixel, row by row of patterns, and a part of a
pattern outside the picture is transparent. No picture crosses a page, except
the panel, with 32 lines in a page, and the portraits, which have a whole
number of lines in each.

The order in the file: one page with the index and the palettes, the pages of
the game, then the portraits, each from the start of a page.
"""
import json
import os
import struct
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = 8192

# Index numbers. A picture that is not there has page 0.
SCENERY, THINGS, PANEL, HEROES, FOES, DRAGON, SHOTS, COUNT = 0, 140, 200, 208, 360, 450, 460, 484
SHOT_KINDS = [('cloud', 2), ('block', 2), ('arrow', 1), ('spear', 1), ('sparkle', 6), ('stone', 4), ('axe', 4), ('spit', 4)]
VIEW_PAGES = ('view', *(f'intro{i}' for i in range(1, 9)))
SMALL = (*(f'hero{i}' for i in range(1, 9)), *(f'foe{i}' for i in range(10)), 'dragon', 'shots')
INDEX_BYTES = 6


def shots():
    out, n = {}, 0
    for name, k in SHOT_KINDS:
        for i in range(k):
            out[f'shots/{name}{i}'] = SHOTS + n
            n += 1
    return out


def number(id, table=shots()):
    g, n = id.split('/')
    if g == 'scenery':
        return SCENERY + int(n)
    if g == 'things':
        return THINGS + int(n)
    if g == 'panel':
        return PANEL + ['screen', 'compass0', 'compass1', 'compass2', 'compass3', 'compass4', 'edge', 'edge2'].index(n)
    if g.startswith('hero'):
        return HEROES + 19 * (int(g[4:]) - 1) + int(n)
    if g.startswith('foe'):
        return FOES + 9 * int(g[3:]) + int(n)
    if g == 'dragon':
        return DRAGON + ['head1', 'head2', 'head3', 'head4', 'body', 'breath0', 'breath1', 'breath2'].index(n)
    return table[id]


def tiles(p, mask):
    """The mask as sprite patterns."""
    W, out = p.w * 8, bytearray()
    for ty in range((p.h + 15) // 16):
        for tx in range((W + 15) // 16):
            for y in range(16 * ty, 16 * ty + 16):
                for x in range(16 * tx, 16 * tx + 16, 2):
                    a, b = (mask[y * W + i] if i < W and y < p.h else 3 for i in (x, x + 1))
                    out.append(a << 4 | b)
    return bytes(out)


def where(kind, id):
    return os.path.join(TOP, 'data', *(('masks', id + '.msk') if kind == 'msk' else ('palettes', id + '.nxp')))


def read(p):
    with open(p, 'rb') as f:
        return f.read()


def save(p, data):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p, 'wb') as f:
        f.write(data)


def layout():
    pages, index, own, holes = [bytearray()], {}, [], {}

    def put(data):
        for i, page in enumerate(pages):
            if len(page) + len(data) <= PAGE:
                page += data
                return i, len(page) - len(data)
        pages.append(bytearray(data))
        return len(pages) - 1, 0

    todo = []
    for p in json.loads(read(os.path.join(TOP, 'data', 'pictures.json')), object_hook=lambda d: SimpleNamespace(**d)):
        mask = read(where('msk', p.id))
        if p.id == 'panel/screen':
            panel = (p, mask)
        elif p.set.startswith('intro'):
            own.append((p, mask))
        else:
            todo.append((p, tiles(p, mask) if p.deep == 4 else mask))
            holes[number(p.id)] = p.holes
    p, mask = panel
    index[number(p.id)] = (0, 0, p.w, p.h)
    pages[:] = [bytearray(mask[i:i + PAGE]) for i in range(0, len(mask), PAGE)]
    for p, data in sorted(todo, key=lambda t: -len(t[1])):
        index[number(p.id)] = (*put(data), p.w, p.h)
    portraits = []
    for p, mask in own:
        rows = PAGE // (p.w * 8)
        for y in range(0, p.h, rows):
            portraits.append(mask[y * p.w * 8:(y + rows) * p.w * 8].ljust(PAGE, b'\0'))
    first = []
    at = 0
    for p, _ in own:
        first.append(at)
        at += -(-p.h // (PAGE // (p.w * 8)))
    return pages, index, holes, portraits, first


def main(args):
    if len(args) != 2 or args[0] not in ('data', 'header'):
        sys.exit(__doc__)
    pages, index, holes, portraits, first = layout()
    if args[0] == 'header':
        out = ['/* Written by tools/pack_art.py. */', '#ifndef ART_H', '#define ART_H', '']
        for k in ('SCENERY', 'THINGS', 'PANEL', 'HEROES', 'FOES', 'DRAGON', 'SHOTS', 'COUNT'):
            out.append(f'#define ART_{k} {globals()[k]}')
        n = SHOTS
        for name, k in SHOT_KINDS:
            out.append(f'#define ART_{name.upper()} {n}')
            n += k
        out += ['', f'#define ART_PAGES {len(pages)}', f'#define ART_PORTRAIT_PAGES {len(portraits)}',
                f'#define ART_FILE_PAGES {1 + len(pages) + len(portraits)}',
                f'#define ART_PALETTES {COUNT * INDEX_BYTES}        /* after the index: view, intro1 to 8, 512 bytes each */',
                f'#define ART_SMALL {COUNT * INDEX_BYTES + 512 * len(VIEW_PAGES)}          /* then 32 bytes for each figure */',
                '#define PAL_FOE 8', '#define PAL_DRAGON 18', '#define PAL_SHOTS 19',
                '#define ART_PORTRAITS { ' + ', '.join(str(v) for v in first) + ' }  /* the first page of each */', '', '#endif', '']
        text = '\n'.join(out)
        old = open(args[1]).read() if os.path.exists(args[1]) else ''
        if text != old:
            save(args[1], text.encode())
        return
    head = bytearray()
    for i in range(COUNT):
        page, off, w, h = index.get(i, (0xFF, 0, 0, 0))
        head += struct.pack('<BHBBB', (page + 1) & 0xFF, off, w, h, holes.get(i, 0))
    for s in VIEW_PAGES:
        head += read(where('nxp', s)).ljust(512, b'\0')
    for s in SMALL:
        head += read(where('nxp', s))[:32]
    if len(head) > PAGE:
        sys.exit('the index and the palettes are over one page')
    save(args[1], bytes(head.ljust(PAGE, b'\0')) + b''.join(bytes(p.ljust(PAGE, b'\0')) for p in pages) + b''.join(portraits))


if __name__ == '__main__':
    main(sys.argv[1:])
