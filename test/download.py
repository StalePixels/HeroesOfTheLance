"""Layer 2 must have the pixels of art/loading/screen.png, in its colours."""
import os
import sys
from PIL import Image
run = sys.argv[1]
want = Image.open('art/loading/screen.png').tobytes()
got = open(os.path.join(run, 'dump-load-ram.bin'), 'rb').read()[:49152]
pal = open(os.path.join(run, 'dump-load-pal.bin'), 'rb').read()
nxp = open('gfx/palettes/loading.nxp', 'rb').read()
wrong = sum(a != b for a, b in zip(want, got))
used = set(want)
colours = sum(pal[2 * i:2 * i + 2] != nxp[2 * i:2 * i + 2] for i in used)
print(f'start: {wrong} pixels differ, {colours} colours differ')
sys.exit(wrong > 0 or colours > 0)
