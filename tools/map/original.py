"""The memory of the running game, made from the player's disk image.

Every block on the disk is changed in place by two chained XOR passes, one
from its end and one from its start. read() undoes them and checks the sums
that the original's own loaders check.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DISK = os.path.join(ROOT, 'original', 'Heroes Of The Lance.dsk')
SECTOR = 512

# name, first sector (track * 9 + sector - 1), length, forward seed, backward
# seed, key, sum, address in the running program, 16K bank at 0xC000 or None
BLOCKS = [
    ('p1', 27, 0x3D10, 0xE5, 0x15, 0xDF, 0x78C4, 0xC000, 1),
    ('p3', 58, 0x28C0, 0x25, 0xD2, 0xFB, 0x3679, 0xC000, 3),
    ('p4', 79, 0x3930, 0x50, 0xF6, 0x76, 0x6094, 0xC000, 4),
    ('p6', 108, 0x3230, 0x48, 0x33, 0x36, 0x1BE9, 0xC000, 6),
    ('p7', 134, 0x2220, 0x0C, 0x37, 0x36, 0x5B76, 0xC000, 7),
    ('low', 152, 0x17D0, 0xE4, 0x97, 0x6C, 0xE1D2, 0x66B0, None),
    ('code', 164, 0x5000, 0xFE, 0x7D, 0x26, 0xD9B1, 0x8000, None),
    ('high', 204, 0x0360, 0xDF, 0xBB, 0x7D, 0x8B42, 0xD800, None),
    ('screen', 206, 0x1B00, 0x17, 0x3B, 0xC5, 0x4835, 0x4000, None),
    ('intro1', 220, 0x3960, 0x97, 0x4C, 0xF7, 0xE203, 0xC000, 1),
    ('intro3', 249, 0x3CC0, 0x4B, 0xA2, 0x27, 0xA396, 0xC000, 3),
    ('loader', 280, 0x02F4, 0xF4, 0x1A, 0xDA, 0x4625, 0xF618, 6),
    ('boot', 282, 0x0200, 0xA9, 0x9F, 0x8F, 0xC72A, 0x5B80, None),
    ('intro', 283, 0x44B0, 0xDA, 0x3A, 0x88, 0xC714, 0x6800, None),
]


def pieces(first, length):
    """The [offset, length] pieces of a block in the disk image."""
    out = []
    n = first
    while length > 0:
        track, sector = divmod(n, 9)
        offset = 256 + track * 0x1300 + 256 + sector * SECTOR
        size = min(length, SECTOR, )
        if out and sum(out[-1]) == offset:
            out[-1][1] += size
        else:
            out.append([offset, size])
        length -= size
        n += 1
    return out


def unscramble(raw, forward, backward, key):
    m = bytearray(raw)
    b = backward
    for i in range(len(m) - 1, -1, -1):
        c = m[i] ^ key
        m[i] = c ^ b
        b = c
    b = forward
    for i in range(len(m)):
        c = m[i] ^ key
        m[i] = c ^ b
        b = c
    return bytes(m)


def raw(name, disk=None):
    disk = disk or open(DISK, 'rb').read()
    b = next(x for x in BLOCKS if x[0] == name)
    return b''.join(disk[o:o + n] for o, n in pieces(b[1], b[2]))


def read(name, disk=None):
    b = next(x for x in BLOCKS if x[0] == name)
    out = unscramble(raw(name, disk), b[3], b[4], b[5])
    if sum(out) & 0xFFFF != b[6]:
        sys.exit(f'{name}: the sum is wrong')
    return out


class Memory:
    """The game's memory: m[address] below 0xC000 and in bank 0, bank(n)."""

    def __init__(self):
        disk = open(DISK, 'rb').read()
        self.block = {b[0]: read(b[0], disk) for b in BLOCKS}
        self.main = bytearray(65536)
        for b in BLOCKS[5:8]:
            self.main[b[7]:b[7] + b[2]] = self.block[b[0]]
        self.banks = {b[8]: self.block[b[0]] for b in BLOCKS[:5]}

    def __getitem__(self, a):
        return bytes(self.main[a]) if isinstance(a, slice) else self.main[a]

    def word(self, a):
        return self.main[a] | self.main[a + 1] << 8

    def b(self, bank, a, n=1):
        d = self.banks[bank][a - 0xC000:a - 0xC000 + n]
        return d[0] if n == 1 else d

    def bword(self, bank, a):
        return self.b(bank, a) | self.b(bank, a + 1) << 8


if __name__ == '__main__':
    for b in BLOCKS:
        read(b[0])
        print(f'{b[0]:8} {b[2]:6} bytes at {b[7]:04X}', *pieces(b[1], b[2]))
