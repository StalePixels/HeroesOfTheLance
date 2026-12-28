#!/usr/bin/env python3
"""Writes tools/map/map.json from the original's own tables.

usage: make_map.py    needs the disk image in original/

An item has an id, a kind, the block of the disk that it is in, its address in
the running program, its length, and its pieces in the disk image. The bytes in
the image are scrambled over a whole block (original.py), so a piece is a place
and not bytes to read alone.
"""
import json
import os

import decode
from original import BLOCKS, Memory, pieces

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTINES = {  # code: first address, address after it, what it does
    'low': [(0x7774, 0x7905, 'dragon'), (0x7E3A, 0x7E4C, 'banks')],
    'code': [(0x8000, 0x8389, 'start, pass, heroes unpacked'), (0x838A, 0x86D1, 'room and scenery'), (0x86D2, 0x88CD, 'overlays, things, keys'),
             (0x88CF, 0x8904, 'interrupt'), (0x891A, 0x8B40, 'compass, scroll'), (0x8B40, 0x8F86, 'exits, fights, damage'),
             (0x8F88, 0x8FFA, 'faces of the dead'), (0x9000, 0x913F, 'order, health bars'), (0x9148, 0x92E1, 'spells, falls'),
             (0x92E2, 0x95AE, 'traps, protection'), (0x95CA, 0x98E7, 'monsters'), (0x98F0, 0x9987, 'monsters in a fight'),
             (0x9988, 0x9EC4, 'the hero'), (0xA000, 0xA039, 'sound entries'), (0xA118, 0xA331, 'tune player'), (0xA412, 0xA67E, 'effects player'),
             (0xA9A0, 0xAA1F, 'background of figures'), (0xAA20, 0xB675, 'figures, missiles, menu'), (0xB691, 0xB8EA, 'take, give, drop, texts'),
             (0xB8EC, 0xB9B6, 'cursor, COMBAT'), (0xCC44, 0xCD63, 'page of a hero'), (0xCD66, 0xCDCA, 'cursor on the faces'), (0xCDE9, 0xCF0E, 'endings')],
    'high': [(0xD800, 0xDA85, 'save and load')],
}
DATA = {
    'low': [(0x7291, 0x7451, 'table', 'scenery/sizes'), (0x7451, 0x74DC, 'table', 'scenery/markers'), (0x74DC, 0x75F2, 'table', 'scenery/addresses'),
            (0x75F2, 0x75F4, 'state', 'dragon/state'), (0x7905, 0x792A, 'table', 'dragon/steps')],
    'code': [(0x88CD, 0x88CF, 'state', 'keys'), (0x8904, 0x891A, 'table', 'compass/places'), (0x8F86, 0x8F88, 'state', 'random'), (0x8FFA, 0x9000, 'text', 'rip'),
             (0x913F, 0x9148, 'bitmap', 'spells/web'), (0x95AE, 0x95CA, 'text', 'protection'), (0x98E7, 0x98F0, 'table', 'foes/spider steps'),
             (0xA039, 0xA118, 'state', 'sound/parts'), (0xA331, 0xA3DB, 'table', 'sound/notes'), (0xA3DB, 0xA412, 'state', 'sound/voices'),
             (0xA67E, 0xA86B, 'tune', 'sound/patterns'), (0xA86B, 0xA8D9, 'table', 'sound/tune'), (0xA8D9, 0xA968, 'effects', 'sound/effects'),
             (0xB675, 0xB691, 'text', 'burns'), (0xB8EA, 0xB8EC, 'state', 'letters/state'), (0xB9B6, 0xB9CC, 'table', 'points'), (0xB9CC, 0xB9D1, 'state', 'compass/state'),
             (0xB9D1, 0xBB5F, 'table', 'things/places'), (0xBB5F, 0xBC10, 'state', 'state'), (0xBC10, 0xBD68, 'heroes', 'heroes/records'), (0xBD68, 0xBD70, 'table', 'heroes/order'),
             (0xBD70, 0xBDCF, 'text', 'heroes/names'), (0xBDCF, 0xBDDB, 'state', 'kills'), (0xBDDB, 0xBE0C, 'table', 'traps'), (0xBE0C, 0xBE2C, 'table', 'foes/types'),
             (0xBE2C, 0xBE38, 'table', 'foes/health'), (0xBE38, 0xBEBF, 'table', 'levels'), (0xBEBF, 0xBEDD, 'table', 'missiles/kinds'), (0xC22D + 0x100, 0xC52D, 'letters', 'letters'),
             (0xC647, 0xC79D, 'table', 'things/kinds'), (0xC79D, 0xCC2C, 'text', 'menu'), (0xCC2C, 0xCC2E, 'state', 'charges'), (0xCC2E, 0xCC44, 'text', 'numbers'),
             (0xCD63, 0xCD66, 'state', 'cursor'), (0xCDCA, 0xCDE9, 'text', 'combat'), (0xCF0E, 0xCFA2, 'text', 'endings')],
    'high': [(0xDA85, 0xDAC0, 'table', 'card/commands'), (0xDAC0, 0xDB30, 'text', 'card/texts')],
    'p4': [], 'intro': [(0x8300, 0x8494, 'code', 'intro/run'), (0x8F94, 0x9134, 'bitmap', 'intro/edges'), (0x9134, 0x9350, 'text', 'intro/credits'),
                        (0x9350, 0x9485, 'text', 'intro/question'), (0x9485, 0x96A3, 'code', 'intro/ask'), (0x96A3, 0x9DD2, 'text', 'intro/heroes'), (0x9DD2, 0x9F87, 'code', 'intro/pages'),
                        (0x9F87, 0x9F95, 'text', 'intro/key'), (0xA000, 0xA67E, 'code', 'intro/sound'), (0xA67E, 0xA998, 'tune', 'intro/tune'), (0xA990, 0xAC90, 'letters', 'intro/letters')],
}


def items(m):
    out = []
    head = {b[0]: b for b in BLOCKS}

    def add(id, kind, block, at, length, **more):
        out.append(dict({'id': id, 'kind': kind, 'block': block, 'address': f'0x{at:04X}', 'length': length}, **more))

    for block, parts in ROUTINES.items():
        for a, b, name in parts:
            add('code/' + name, 'code', block, a, b - a)
    for block, parts in DATA.items():
        for a, b, kind, name in parts:
            add('data/' + name if '/' not in name else name, kind, block, a, b - a)
    for name in ('screen', 'loader', 'boot'):
        add('disk/' + name, 'screen' if name == 'screen' else 'code', name, head[name][7], head[name][2])
    rooms = decode.rooms(m)
    add('rooms/table', 'table', 'low', 0x73A7, 170)
    for n, r in rooms.items():
        add(f'rooms/{n:02}', 'room', 'p4', r['at'], 12)
        add(f'rooms/{n:02} strips', 'strips', 'p4', r['scenery'], r['scenery_end'] - r['scenery'])
        for col, _, at, size, _ in r['strips']:
            add(f'rooms/pieces {at:04X}', 'pieces', 'p4', at, size)
        add(f'rooms/{n:02} exits', 'exits', 'p4', r['exits'], decode.exits(m, r)[2] - r['exits'])
        for k in ('falls', 'walls'):
            add(f'rooms/{n:02} {k}', k, 'p4', r[k], decode.pairs(m, r[k])[1] - r[k])
        p = r['monsters']
        while m.b(4, p):
            p += 2
        add(f'rooms/{n:02} monsters', 'monsters', 'p4', r['monsters'], p + 1 - r['monsters'])
    add('rooms/maze strips', 'strips', 'p4', decode.MAZE_STRIPS, next(i for i in range(0, 400, 4) if m.b(4, decode.MAZE_STRIPS + i) == 0xFF) + 1)
    for lvl in range(1, 9):
        p = q = m.word(0xBE9B + 4 * lvl + 2)
        while m.b(4, q) != 0xFF:
            q += 1
        add(f'levels/monsters {lvl}', 'monsters', 'p4', p, q + 1 - p)
    for n in range(1, decode.PIECES + 1):
        try:
            shape, at = decode.piece(m, n)
        except (IndexError, ValueError):
            continue            # a number with no data, which no room uses
        if shape:
            add(f'scenery/{n:03}', 'piece', f'p{at[0]}', at[1], at[2], width_bytes=shape[0], height=shape[1])
    for i in range(8):
        r = decode.hero(m, i)
        w = lambda o: r[o] | r[o + 1] << 8
        for p, size, name in ((w(18), 0x580, 'main'), (w(35), 0x280, 'fight'), (w(37), 0x180, 'far')):
            if p:
                add(f'hero{i + 1}/{name}', 'packed', 'p3', p, decode.unpack(m, p, size, w(39), w(41))[1] - p, frames=size // 128)
        for p, name in ((w(39), 'tokens'), (w(41), 'words')):
            a = p
            if name == 'tokens':
                a += 2
                while m.b(3, a) != m.b(3, p + 1):
                    a += 1
                a += 1
                last = m.b(3, a - 2)
            else:
                first = m.b(3, w(39) + 1)
                while m.b(3, a) != last:
                    a += 1
                a += 1
                while m.b(3, a) != first:
                    a += 1
                a += 1
            add(f'hero{i + 1}/{name}', 'dictionary', 'p3', p, a - p)
    for i in range(10):
        add(f'foe{i}/figures', 'figures', 'p1', 0xC000 + 0x480 * i, 0x480, frames=9)
    add('panel/screen', 'bitmap', 'p1', 0xED00, 0xB00, width_bytes=32, height=88)
    for a, w, h, n, name in ((0x792A, 9, 4, 4, 'dragon/heads'), (0x7DAA, 6, 3, 1, 'dragon/body'), (0x75F4, 4, 4, 3, 'dragon/breath')):
        add(name, 'figures', 'low', a, w * h * 8 * n, width_bytes=w, height=h * 8, frames=n)
    for a, w, h, n, name in ((0xBEDD, 2, 1, 1, 'arrow'), (0xBEED, 3, 1, 1, 'spear'), (0xBF05, 2, 1, 6, 'sparkle'), (0xBF65, 2, 2, 4, 'axe'), (0xBFE5, 1, 1, 4, 'stone'),
                             (0xC005, 4, 4, 2, 'cloud'), (0xC105, 1, 1, 4, 'spit'), (0xC125, 4, 1, 2, 'dart'), (0xC165, 1, 1, 5, 'compass'), (0xC18D, 2, 13, 1, 'left edge of the paper'), (0xC25D, 2, 13, 1, 'right edge of the paper')):
        add('shots/' + name, 'figures', 'code', a, w * h * 8 * n, width_bytes=w, height=h * 8, frames=n)
    for i in range(1, 0x39):
        a = 0xC649 + 6 * i
        if m.word(a) and m[a + 2] < 9:
            add(f'things/{i:02}', 'bitmap', 'code' if m.word(a) >= 0x8000 else 'low', m.word(a), m[a + 2] * m[a + 3] * 8, width_bytes=m[a + 2], height=m[a + 3] * 8)
    for i, (block, a, w) in enumerate((('intro1', 0xC000, 13), ('intro1', 0xDCB0, 15), ('intro1', 0xCAF8, 21), ('intro3', 0xC000, 15), ('intro1', 0xE958, 19),
                                       ('intro3', 0xCCA8, 17), ('intro3', 0xDB00, 21), ('intro3', 0xECB8, 19))):
        add(f'intro/portrait{i + 1}', 'portrait', block, a, w * 216, width_bytes=w, height=192)
    seen, unique = set(), []
    for i in out:
        key = i['block'], i['address'], i['length']
        if key in seen:
            continue
        seen.add(key)
        b = head[i['block']]
        at, left = int(i['address'], 16) - b[7], i['length']
        i['pieces'] = []
        for o, n in pieces(b[1], b[2]):
            if at < n and left:
                take = min(n - at, left)
                i['pieces'].append({'file': 1, 'offset': o + at, 'length': take})
                left -= take
                at = 0
            else:
                at = at - n if left else 0
        unique.append(i)
    return unique


if __name__ == '__main__':
    found = items(Memory())
    with open(os.path.join(HERE, 'map.json'), 'w') as f:
        f.write('[\n' + ',\n'.join(' ' + json.dumps(i) for i in found) + '\n]\n')
    print(len(found), 'items')
