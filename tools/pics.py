#!/usr/bin/env python3
"""The pictures of the game, from the player's disk image, with our colours.

usage: pics.py list [NAME ...]    the pictures, their size, set, PNG and mask
       pics.py png [NAME ...]     original + mask -> art/ID.png. With no mask,
                                  the original in black and white
       pics.py make [NAME ...]    art/ID.png + original -> data/masks/ID.msk
       pics.py check [NAME ...]   each mask is that of its PNG
       pics.py make also writes data/pictures.json, the list for the build
       pics.py palette SET PNG    data/palettes/SET.nxp from a PNG's palette

NAME is a group (scenery), a picture (scenery/001) or a pattern. png keeps a
PNG that is there, unless you add --force. data/README.md has the sets and the
rules for the indexes. The original's pictures are packed and changed on the
disk, so tools/masks.py cannot reach them: it does the loading screen only.
"""
import fnmatch
import json
import os
import sys

sys.dont_write_bytecode = True
TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(TOP, 'tools', 'map'))
import decode  # noqa: E402
from original import Memory  # noqa: E402

CLEAR = 227             # the transparent index of a 256-colour picture
CLEAR4 = 3              # and of a 16-colour one
PORTRAITS = [('intro1', 0xC000, 13), ('intro1', 0xDCB0, 15), ('intro1', 0xCAF8, 21), ('intro3', 0xC000, 15),
             ('intro1', 0xE958, 19), ('intro3', 0xCCA8, 17), ('intro3', 0xDB00, 21), ('intro3', 0xECB8, 19)]
FOES = 10               # the monsters' figures, from bank 1 C000


class Pic:
    """A picture: rows of bytes, a bit for each pixel. kind is flat (a clear bit is
    paper), bytes (8 clear bits in a row show what is behind when a room draws it
    over others), over (a clear bit shows what is behind) or figure (what is behind
    shows outside the first and the last pixel of each line)."""

    def __init__(self, id, shape, set_, kind='flat'):
        self.id, self.set, self.kind = id, set_, kind
        self.w, self.h, self.bits = shape
        self.deep = 4 if set_ in SPRITE_SETS else 8

    def on(self, x, y):
        return self.bits[y * self.w + (x >> 3)] >> (7 - (x & 7)) & 1

    def base(self):
        """What the program makes of the original before the mask."""
        full = 15 if self.deep == 4 else 255
        return bytes(full * self.on(x, y) for y in range(self.h) for x in range(self.w * 8))

    def plain(self):
        clear = CLEAR4 if self.deep == 4 else CLEAR
        out = bytearray(self.base())
        W = self.w * 8
        for y in range(self.h):
            row = [x for x in range(W) if self.on(x, y)]
            for x in range(W):
                hidden = {'flat': False, 'over': not self.on(x, y),
                          'bytes': not self.bits[y * self.w + (x >> 3)],
                          'figure': not row or not row[0] <= x <= row[-1]}[self.kind]
                if hidden:
                    out[y * W + x] = clear
        return bytes(out)


SPRITE_SETS = {f'hero{i}' for i in range(1, 9)} | {f'foe{i}' for i in range(FOES)} | {'dragon', 'shots'}


def panel(m):
    """The panel, 32 x 88, from the order of the Spectrum's screen by columns."""
    src = m.b(1, 0xED00, 32 * 88)
    rows = [bytearray(32) for _ in range(88)]
    for i, v in enumerate(src):
        rows[i % 88][i // 88] = v
    return 32, 88, b''.join(rows)


def catalogue():
    m = Memory()
    out = []
    add = lambda *a: out.append(Pic(*a))
    main = lambda a, w, h, n=1: decode.frames(m[a:a + w * h * 8 * n], w, h)
    for i, (block, a, w) in enumerate(PORTRAITS):
        d = m.block[block][a - 0xC000:][:w * 192]
        add(f'intro/{i + 1}', (w, 192, bytes(d[(y // 8) * w * 8 + (y % 8) * w + x] for y in range(192) for x in range(w))), f'intro{i + 1}')
    seen = {}
    for r in decode.rooms(m).values():
        for s in r['strips']:
            for n, _, over in s[4]:
                seen.setdefault(n, set()).add(over)
    for n in sorted(seen):
        add(f'scenery/{n:03}', decode.piece(m, n)[0], 'view', 'bytes' if True in seen[n] else 'flat')
    # 56 is the body of a hero. It has no name, because nobody can take it
    for i in range(1, 0x39):
        a = 0xC649 + 6 * i
        if m.word(a) and (m.word(a - 2) or i == 56) and (m[a + 2] or 0) < 9 and i not in (12, 13):
            add(f'things/{i:02}', main(m.word(a), m[a + 2], m[a + 3])[0], 'view', 'over')
    add('panel/screen', panel(m), 'view')
    for i, a in enumerate((0xC165, 0xC16D, 0xC175, 0xC17D, 0xC185)):
        add(f'panel/compass{i}', main(a, 1, 1)[0], 'view')
    # the torn sides of the paper: a set bit is what is behind the paper
    for name, a in (('edge', 0xC18D), ('edge2', 0xC25D)):
        d = m[a:a + 208]
        add(f'panel/{name}', (2, 104, bytes(d[r * 16 + c * 8 + l] ^ 255 for r in range(13) for l in range(8) for c in range(2))), 'view')
    for i in range(8):
        r = decode.hero(m, i)
        w = lambda o: r[o] | r[o + 1] << 8
        k = 0
        for p, size in ((w(18), 0x580), (w(35), 0x280), (w(37), 0x180)):
            if p:
                for f in decode.frames(decode.unpack(m, p, size, w(39), w(41))[0], 4, 4):
                    if any(f[2]):
                        add(f'hero{i + 1}/{k:02}', f, f'hero{i + 1}', 'figure')
                    k += 1
    for i in range(FOES):
        for k, f in enumerate(decode.frames(m.b(1, 0xC000 + 0x480 * i, 0x480), 4, 4)):
            if any(f[2]):
                add(f'foe{i}/{k}', f, f'foe{i}', 'figure')
    for k, f in enumerate(main(0x792A, 9, 4, 4)):
        add(f'dragon/head{k + 1}', f, 'dragon', 'figure')
    add('dragon/body', main(0x7DAA, 6, 3)[0], 'dragon', 'figure')
    for k, f in enumerate(main(0x75F4, 4, 4, 3)):
        add(f'dragon/breath{k}', f, 'dragon', 'over')
    for name, a, w, h, n in (('cloud', 0xC005, 4, 4, 2), ('block', 0xC125, 4, 1, 2), ('arrow', 0xBEDD, 2, 1, 1), ('spear', 0xBEED, 3, 1, 1),
                             ('sparkle', 0xBF05, 2, 1, 6), ('stone', 0xBFE5, 1, 1, 4), ('axe', 0xBF65, 2, 2, 4), ('spit', 0xC105, 1, 1, 4)):
        for k, f in enumerate(main(a, w, h, n)):
            if any(f[2]):
                add(f'shots/{name}{k}', f, 'shots', 'figure')
    return out


def path(kind, id):
    return os.path.join(TOP, *{'png': ('art', id + '.png'), 'msk': ('data', 'masks', id + '.msk'), 'nxp': ('data', 'palettes', id + '.nxp')}[kind])


def save(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(data)


def load(p):
    with open(p, 'rb') as f:
        return f.read()


def mask_of(pic):
    from PIL import Image
    im = Image.open(path('png', pic.id))
    if im.mode != 'P' or im.size != (pic.w * 8, pic.h):
        sys.exit(f'{pic.id}: not a palette PNG of {pic.w * 8} x {pic.h}')
    px = im.tobytes()
    if pic.deep == 4 and max(px) > 15:
        sys.exit(f'{pic.id}: a sprite has indexes 0 to 15')
    nxp = path('nxp', pic.set)
    if not os.path.exists(nxp):
        sys.exit(f'{pic.id}: no palette {pic.set}')
    pal, want = im.getpalette(), load(nxp)
    clear = CLEAR4 if pic.deep == 4 else CLEAR
    for i in set(px) - {clear}:
        if entry(pal[3 * i:3 * i + 3]) != want[2 * i:2 * i + 2]:
            sys.exit(f'{pic.id}: index {i} has another colour than the set {pic.set}')
    return bytes(a ^ b for a, b in zip(px, pic.base()))


def entry(rgb):
    """The two bytes of a palette entry: RRRGGGBB, then the low blue bit."""
    r, g, b = (min(7, (v * 7 + 127) // 255) for v in rgb)
    return bytes((r << 5 | g << 2 | b >> 1, b & 1))


def colours(nxp):
    out = []
    for i in range(0, len(nxp), 2):
        a, b = nxp[i], nxp[i + 1]
        out += [(v * 255 + 3) // 7 for v in (a >> 5, a >> 2 & 7, (a & 3) << 1 | b & 1)]
    return out + [0] * (768 - len(out))


def write_list():
    """data/pictures.json: what the build needs, so that it does not read the original."""
    out = []
    for p in catalogue():
        msk = path('msk', p.id)
        if os.path.exists(msk):
            holes = p.deep == 8 and any(a ^ b == CLEAR for a, b in zip(load(msk), p.base()))
            out.append(json.dumps({'id': p.id, 'set': p.set, 'w': p.w, 'h': p.h, 'deep': p.deep, 'holes': int(holes)}))
    save(os.path.join(TOP, 'data', 'pictures.json'), ('[\n ' + ',\n '.join(out) + '\n]\n').encode())


def make_png(pic):
    from PIL import Image
    msk, nxp = path('msk', pic.id), path('nxp', pic.set)
    if os.path.exists(msk):
        px, pal = bytes(a ^ b for a, b in zip(load(msk), pic.base())), colours(load(nxp))
    else:
        px = pic.plain()
        pal = [0] * 768
        full, clear = (15, CLEAR4) if pic.deep == 4 else (255, CLEAR)
        pal[3 * full:3 * full + 3] = [255] * 3
        pal[3 * clear:3 * clear + 3] = [255, 0, 255]
    im = Image.frombytes('P', (pic.w * 8, pic.h), px)
    im.putpalette(pal)
    os.makedirs(os.path.dirname(path('png', pic.id)), exist_ok=True)
    im.save(path('png', pic.id))


def main(args):
    force = '--force' in args
    args = [a for a in args if a != '--force']
    if not args or args[0] not in ('list', 'png', 'make', 'check', 'palette'):
        sys.exit(__doc__)
    if args[0] == 'palette':
        from PIL import Image
        pal = Image.open(args[2]).getpalette()
        pal += [0] * (768 - len(pal))
        n = 16 if args[1] in SPRITE_SETS else 256
        save(path('nxp', args[1]), b''.join(entry(pal[3 * i:3 * i + 3]) for i in range(n)))
        return 0
    names = args[1:]
    chosen = [p for p in catalogue() if not names or any(p.id == n or p.id.split('/')[0] == n or fnmatch.fnmatch(p.id, n) for n in names)]
    bad = done = 0
    for p in chosen:
        png, msk = os.path.exists(path('png', p.id)), os.path.exists(path('msk', p.id))
        if args[0] == 'list':
            print(f'{p.id:18} {p.w * 8:3} x {p.h:3}  {p.kind:6} {p.set:7}', 'PNG' if png else '   ', 'mask' if msk else 'plain')
        elif args[0] == 'png' and (force or not png):
            make_png(p)
            done += 1
        elif args[0] == 'make' and png:
            save(path('msk', p.id), mask_of(p))
            done += 1
        elif args[0] == 'check':
            if png and msk and load(path('msk', p.id)) == mask_of(p):
                done += 1
            elif png or not msk:
                print(p.id, 'has no mask' if not msk else 'its PNG differs')
                bad += 1
    if args[0] == 'make':
        write_list()
    if args[0] != 'list':
        print(f'{args[0]}: {done} of {len(chosen)}')
    return bad > 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
