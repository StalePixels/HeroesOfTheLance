"""The palette of the set `view`: rooms, the things in them, the panel.

A ramp is a row of indexes from dark to light. Levels are 0 to 7 for red, green
and blue. data/README.md has the ranges that each kind of picture may use.
Run this file to write palettes/view.nxp by way of tools/pics.py.
"""
import os
import subprocess
import sys

TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

RAMPS = {}
LEVELS = {0: (0, 0, 0), 227: (7, 0, 7)}


def ramp(name, first, text):
    cols = [tuple(int(c) for c in t) for t in text.split()]
    RAMPS[name] = [first + i for i in range(len(cols))]
    for i, c in enumerate(cols):
        LEVELS[first + i] = c


# Scenery, 1 to 159. In a ramp of 8 for a wall: 1 the joints, 2 the dark edge of a
# block, 3 and 4 its face, 5 the light edge
ramp('temple', 1, '001 111 112 222 223 334 445 556')      # block walls: cool grey stone
ramp('marble', 9, '111 211 322 432 543 654 765 776')      # columns, statues, pediments
ramp('brick', 17, '100 111 211 211 311 321 421 532')      # the old brick inside houses
ramp('street', 25, '100 111 211 221 321 432 543 654')     # house fronts: sandy brick
ramp('rough', 33, '001 011 111 112 122 233 344 455')      # rough walls of the halls: green grey
ramp('sewer', 41, '001 010 011 021 121 132 243 354')      # sewer stone: wet, blue green
ramp('pipe', 49, '000 100 111 211 321 432 543 654')       # sewer pipe: rusty iron
ramp('wood', 57, '100 210 310 320 421 531 642 753')
ramp('iron', 65, '111 222 222 333 444 555 666 777')
ramp('bronze', 73, '100 210 320 420 530 641 752 774')
ramp('moss', 81, '010 020 120 130 230 241 351')
ramp('earth', 88, '100 110 210 211 321 432 543 654')      # rubble, broken blocks, roots
ramp('bone', 96, '110 221 332 443 554 665 776')
ramp('floor', 103, '000 111 221 221 332 443 554 665')     # paving of the temple
ramp('mirror', 111, '001 012 113 224 335 456 567 777')
ramp('red', 119, '200 300 411 522')                       # books
ramp('green', 123, '010 121 131 242')
ramp('blue', 127, '002 113 124 235')
ramp('ember', 131, '200 410 620 740')

# Things that lie on the floor, 160 to 207
ramp('t_steel', 160, '112 223 334 445 556 667 777')
ramp('t_gold', 167, '210 420 530 640 750 762 775')
ramp('t_wood', 174, '100 210 320 431 542 653')
ramp('t_red', 180, '200 400 600 721 744')
ramp('t_blue', 185, '002 013 025 037 257 577')
ramp('t_green', 191, '010 020 130 250 372')
ramp('t_paper', 196, '321 432 543 654 765 776')
ramp('t_violet', 202, '102 203 315 527 747')

# Panel: the frame and the compass, 208 to 226
ramp('p_stone', 208, '000 111 112 112 223 334 445 556')
ramp('p_gold', 216, '100 210 320 430 540 651 763')
ramp('p_shade', 223, '001 011 012 113')

# The faces, 228 to 247
ramp('f_skin', 228, '210 321 431 542 653 764')
ramp('f_fair', 234, '320 530 641 753')
ramp('f_brown', 238, '100 210 320')
ramp('f_grey', 241, '111 222 444 666')
ramp('f_red', 245, '300 510')
ramp('f_back', 247, '012')

# The program
for i, c in enumerate(((0, 0, 0), (7, 7, 7), (7, 6, 4), (6, 5, 3), (4, 0, 0), (0, 0, 4), (0, 3, 0), (1, 7, 1))):
    LEVELS[248 + i] = c


def flat():
    """The palette as Pillow wants it."""
    out = []
    for i in range(256):
        out += [(v * 255 + 3) // 7 for v in LEVELS.get(i, (0, 0, 0))]
    return out


def save(path, w, h, px):
    from PIL import Image
    im = Image.frombytes('P', (w, h), bytes(px))
    im.putpalette(flat())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)


if __name__ == '__main__':
    out = os.path.join(TOP, 'build', 'sheets', 'view-palette.png')
    save(out, 16, 16, range(256))
    sys.exit(subprocess.call([sys.executable, '-B', os.path.join(TOP, 'tools', 'pics.py'), 'palette', 'view', out]))
