#!/usr/bin/env python3
"""Checks map.json against the disk image, and lists what is in no item.

usage: check.py    decodes every picture to build/map/ and prints the rest

It stops when a block's sum is wrong, when an item is outside its block, or when
a decoder of a list or a picture does not end where the item ends.
"""
import json
import os
import sys

import decode
import make_map
from original import BLOCKS, DISK, ROOT, Memory, pieces

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    m = Memory()                # stops at a wrong sum
    with open(os.path.join(HERE, 'map.json')) as f:
        items = json.load(f)
    if items != make_map.items(m):
        sys.exit("map.json is not what the original's tables give: run make_map.py")
    size = os.path.getsize(DISK)
    used = {b[0]: bytearray(b[2]) for b in BLOCKS}
    for i in items:
        b = next(x for x in BLOCKS if x[0] == i['block'])
        at = int(i['address'], 16) - b[7]
        if at < 0 or at + i['length'] > b[2]:
            sys.exit(f"{i['id']} is outside its block")
        if sum(p['length'] for p in i['pieces']) != i['length'] or any(p['offset'] + p['length'] > size for p in i['pieces']):
            sys.exit(f"{i['id']}: wrong pieces")
        for n in range(at, at + i['length']):
            used[i['block']][n] = 1
    # every room can be drawn, and every exit leads to a room
    rooms = decode.rooms(m)
    shapes = {}
    for n, r in rooms.items():
        for *_, strip in r['strips']:
            for p, line, _ in strip:
                if p not in shapes:
                    shapes[p] = decode.piece(m, p)[0]
                if not shapes[p] or line + shapes[p][1] > decode.LINES + 8:
                    sys.exit(f'room {n}: piece {p} at line {line}')
        if any(x[2] not in rooms for x in r['out']):
            sys.exit(f'room {n}: an exit to no room')
    out = os.path.join(ROOT, 'build', 'map', 'png')
    os.makedirs(out, exist_ok=True)
    from PIL import Image
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import pics
    pictures = pics.catalogue()
    for p in pictures:
        im = Image.frombytes('L', (p.w * 8, p.h), bytes(255 * p.on(x, y) for y in range(p.h) for x in range(p.w * 8)))
        im.save(os.path.join(out, p.id.replace('/', '-') + '.png'))
    print(len(items), 'items,', len(rooms), 'rooms,', len(pictures), 'pictures')
    for b in BLOCKS:
        u, n = used[b[0]], 0
        while n < len(u):
            if u[n]:
                n += 1
                continue
            e = n
            while e < len(u) and not u[e]:
                e += 1
            if e - n > 3:
                print(f'in no item: {b[0]} {b[7] + n:04X} to {b[7] + e - 1:04X}, {e - n} bytes')
            n = e
    data = sum(b[2] for b in BLOCKS)
    print('blocks:', data, 'bytes. The rest of the image, from docs/map.md, "The disk":', size - data)


if __name__ == '__main__':
    main()
