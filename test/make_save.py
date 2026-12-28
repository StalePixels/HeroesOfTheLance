#!/usr/bin/env python3
"""Makes a saved game: make_save.py OUT ROOM LEVEL COLUMN [WHAT]

The parts are those of src/front/save.c, with the start values of the original.
WHAT: weak    only the last hero is alive, with little health
      disks   the Disks lie at the column"""
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'map'))
from original import Memory

m = Memory()
out, room, level, x = sys.argv[1], *map(int, sys.argv[2:5])
what = sys.argv[5] if len(sys.argv) > 5 else ''
heroes = bytearray(m[0xBC10:0xBC10 + 344])
order = bytearray(m[0xBD68:0xBD70])
things = bytearray(m[0xB9D1:0xB9D1 + 440])
n = next(i for i in range(110) if things[4 * i + 1] == 0xFF)
things[4 * n:] = bytes(440 - 4 * n)
foes = bytearray()
for l in range(1, 9):
    a = m.word(0xBE9B + 4 * l + 2)
    while m.b(4, a) != 0xFF:
        foes.append(m.b(4, a))
        a += 1
if what == 'weak':
    for i in range(7):
        heroes[43 * i] |= 0x80
    order = bytearray([8, 1, 2, 3, 4, 5, 6, 7])
    heroes[43 * 7 + 3:43 * 7 + 5] = bytes([20, 0])
if what == 'disks':
    i = next(i for i in range(n) if things[4 * i] & 0x3F == 0x37)
    things[4 * i:4 * i + 3] = bytes([0x37, room, x])
with open(out, 'wb') as f:
    f.write(b'\x48\x4c' + heroes + order + m[0xBDCF:0xBDCF + 12] + things + foes.ljust(320, b'\0') + bytes(25)
            + bytes([room, level, x, 160, 120, 10, 1]))
