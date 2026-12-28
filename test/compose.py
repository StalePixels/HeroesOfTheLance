"""The pages in RAM must have the pixels of the PNGs in art/."""
import os
import struct
import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['tools']
import pack_art
import pics
from PIL import Image

got = open(os.path.join(os.environ['HOTL_RUNS'], 'compose', 'pages.bin'), 'rb').read()
index, pages = got[:8192], got[8192:]
bad = n = 0
for p in pics.catalogue():
    if p.id.startswith('intro/'):
        continue
    page, off, w, h, _ = struct.unpack_from('<BHBBB', index, 6 * pack_art.number(p.id))
    px = Image.open(pics.path('png', p.id)).tobytes()
    want = pack_art.tiles(p, px) if p.deep == 4 else px
    at = (page - 1) * 8192 + off
    n += 1
    if pages[at:at + len(want)] != want:
        bad += 1
        if bad < 9:
            print('compose:', p.id, 'differs in', sum(a != b for a, b in zip(want, pages[at:at + len(want)])), 'bytes of', len(want))
print(f'compose: {n - bad} of {n} pictures are right')
sys.exit(bad > 0)
