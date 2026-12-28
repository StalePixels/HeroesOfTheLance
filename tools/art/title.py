#!/usr/bin/env python3
"""Paints the loading and title screen: art/loading/screen.png.

usage: title.py

The shapes and the Spectrum's colours come from the player's disk image. The
colours say what is sky, land, skin or shadow; the polygons below say which
thing a shadow is. Then, in the folder of the game: tools/masks.py palette
loading art/loading/screen.png, and tools/masks.py make loading. The sheet is
build/sheets/title.png.
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import tones  # noqa: E402
from tones import TOP, blur, closed, light, shift, window  # noqa: E402

BLACK, RED, GREEN, CYAN, YELLOW, WHITE = 0, 2, 4, 5, 6, 7
W, H = 256, 192
RAMPS = dict(
    sky='013 024 035 146 157 267 377 577 677 776',
    cliff='011 012 122 123 133 244 355',
    far='023 134 144 245 256 367',
    grass='010 020 120 130 231 241 352 453 564',
    stone='111 222 332 443 554 665 776',
    dragon='000 001 001 112 113 223 335 446 557 667',
    belly='100 210 310 421 532 643 754',
    wing='100 200 201 301 401 412 523 634',
    skin='200 210 310 421 532 643 754 765',
    hair='000 100 200 210 310 421 532',
    fair='210 310 420 530 641 752 763',
    leather='100 200 210 310 420 531 642',
    red='100 200 300 400 500 610 621 732',
    cloak='001 002 012 013 024 135 246 357',
    wood='100 210 320 431 542 653 764',
    steel='012 123 234 345 456 567 777',
    fire='300 400 510 620 730 750 763 775',
    letter='200 300 400 510 620 730 740 752 763 775',
    gold='100 210 310 420 530 641 752 763 775',
    night='001 002 003 013 024 035 146 257',
    ivory='110 221 332 443 554 665 776',
    frame='100 200 201 300 400')


def drawing():
    """The bits, and the Spectrum colour of each pixel, 0 to 7."""
    import original
    s = np.frombuffer(original.read('screen'), np.uint8)
    y = np.arange(H)
    rows = (y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2
    bits = np.unpackbits(np.stack([s[r:r + 32] for r in rows]), axis=1)
    cell = np.repeat(np.repeat(s[6144:6912].reshape(24, 32), 8, 0), 8, 1)
    return bits, np.where(bits, cell & 7, cell >> 3 & 7)


def ridge(x, y, bends):
    """A line of hills: y at each x, from points."""
    return np.interp(x, [b[0] for b in bends], [b[1] for b in bends]) - y


def paint(bits, colour):
    c = tones.Canvas(colour != BLACK, RAMPS, (1, -1), 2)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    scene = (xx >= 32) & (xx < 224) & (yy >= 8) & (yy < 184)
    dark = (colour == BLACK) & scene
    shut = light(dark)

    def black(polygon, r=1):
        """The drawing's black in a polygon, with its dithers."""
        m = c.mask(polygon) & scene
        return m & closed(dark & m, r)

    def ink(polygon, *colours):
        return c.mask(polygon) & scene & np.isin(colour, colours)

    # --- the sky, from deep blue to the light at the horizon, and its clouds
    blue = scene & (window(np.isin(colour, (CYAN, RED)), 1) > .5) & (xx > 92) & (yy < 82)
    wave = 1.6 * np.sin(xx / 11) + 1.2 * np.sin(xx / 5.3 + 1)
    v = (yy - 8 + wave) / 80
    c.put('sky', scene, v)
    for x, y, rx, ry in ((206, 38, 22, 2.6), (196, 41, 30, 2), (126, 34, 16, 2.4), (134, 37, 20, 1.6), (180, 66, 34, 2.4), (150, 71, 30, 2), (212, 25, 14, 1.8)):
        m = blue & (((xx - x) / rx) ** 2 + ((yy - y - .5 * np.sin(xx / 3)) / ry) ** 2 < 1)
        c.val[m] += np.where(yy[m] < y, .22, .1)

    # --- the land: a cliff at the left, hills behind hills, the valley
    land = scene & ~blue
    rock = land & (xx < 110)
    fold = lambda t: np.abs(t % 2 - 1)
    slope = .2 + .34 * fold((xx + .3 * yy) / 7) + .22 * fold((xx - 1.1 * yy) / 12) + (xx - 84) / 110
    c.put('cliff', rock, np.clip(slope, .12, 1))
    hills = (('far', .95, ((0, 66), (104, 62), (124, 70), (150, 74), (176, 73), (200, 66), (216, 48), (224, 40))),
             ('far', .7, ((0, 84), (100, 84), (118, 78), (140, 82), (164, 77), (186, 80), (206, 72), (224, 66))),
             ('grass', .92, ((0, 96), (90, 98), (116, 90), (142, 88), (160, 93), (190, 87), (224, 80))),
             ('grass', .78, ((0, 106), (100, 108), (128, 101), (150, 103), (176, 98), (204, 101), (224, 95))),
             ('grass', .66, ((0, 120), (84, 116), (110, 122), (140, 117), (170, 121), (200, 114), (224, 116))),
             ('grass', .6, ((0, 134), (90, 139), (124, 136), (160, 143), (196, 138), (224, 143))),
             ('grass', .52, ((0, 160), (80, 156), (110, 162), (150, 157), (190, 161), (224, 158))))
    for name, top, bends in hills:
        below = -ridge(xx, yy, bends) + .8 * np.sin(xx / 4.1 + top * 9)
        c.put(name, land & (below >= 0) & ((xx >= 96) | (yy > 96)), top - np.clip(below, 0, 16) * .022)
    water = scene & (window(colour == CYAN, 1) > .4) & (xx > 134) & (yy > 76) & (yy < 100)
    c.put('sky', closed(water, 1), .5 + .14 * (np.sin(yy * 1.6) > .3))
    # marks on the ground: stones and tufts
    ground = black([(64, 148), (223, 148), (223, 183), (56, 183)])
    c.put('grass', ground, .28 - .2 * shut)
    c.val[shift(ground, 0, 1) & land & ~ground & (yy > 150)] += .16

    # --- the ruins
    pillars = scene & (xx < 57) & (yy < 150)
    flutes = tones.along(light(colour != BLACK), 90, 8)
    c.put('stone', pillars, .16 + .5 * flutes + .012 * (xx - 32) + .1 * np.sin((xx - 33) / 3.6))
    for y, x0, x1 in ((22, 32, 40), (46, 41, 48), (63, 32, 40), (88, 41, 48), (97, 32, 40), (104, 49, 56), (78, 49, 56)):
        m = pillars & (yy == y) & (xx >= x0) & (xx <= x1)
        c.val[m] -= .16
        c.val[shift(m, 0, -1)] += .08
    c.val[pillars & dark & ~tones.dithered(dark)] = .1
    rubble = c.mask([(32, 126), (40, 146), (50, 142), (56, 176), (68, 183), (32, 183)]) & scene & np.isin(colour, (BLACK, CYAN, WHITE)) & (yy > 124)
    rubble &= (yy > 146) | closed(dark, 1)
    lit = light((colour != BLACK) & scene)
    c.put('stone', rubble, .2 + .5 * lit + .3 * c.round(rubble & (lit < .3), 3))
    c.shade([(32, 134), (40, 148), (44, 160), (38, 168), (32, 160)], .1)
    c.shade([(40, 148), (46, 150), (44, 164), (56, 182), (62, 183), (48, 170), (38, 160)], .08)
    c.shade([(34, 146), (36, 146), (42, 162), (40, 163)], -.12)
    c.shade([(48, 164), (49, 164), (58, 178), (57, 179)], -.12)

    # a stone under the dragon's foot
    foot = c.mask([(81, 169), (84, 163), (88, 160), (95, 160), (98, 164), (97, 169)])
    c.put('stone', foot, .45 + .8 * c.round(foot, 2))

    # --- the dragon: the wings first, then the body
    left = black([(40, 8), (72, 8), (84, 22), (81, 50), (92, 48), (98, 58), (86, 64), (78, 92), (74, 92), (40, 66)])
    left &= (xx > 56) | c.mask([(57, 30), (41, 42), (41, 60), (57, 78)])
    left |= c.mask([(45, 45), (54, 40), (54, 71), (49, 68), (42, 60)]) & scene
    right = black([(97, 58), (106, 47), (124, 38), (143, 33), (143, 36), (124, 45), (112, 58)], 2)
    for wing in (left, right):
        c.put('wing', wing, .62 - .5 * np.clip(shut * 2 - 1, 0, 1) + .5 * c.round(wing, 3))
        bone = wing & (blur(dark * wing, 1.0) > .82)
        bone &= ~c.mask([(54, 32), (66, 27), (80, 24), (80, 48), (72, 42), (60, 46), (56, 60), (53, 52)])
        c.put('dragon', bone, .3 + .8 * c.round(bone, 2))
    body = black([(76, 92), (80, 70), (94, 56), (112, 58), (120, 53), (132, 62), (131, 72), (128, 79), (130, 98), (120, 88), (114, 98), (112, 84), (98, 74), (100, 108), (142, 148), (140, 151), (126, 144), (110, 128), (122, 142), (118, 149), (112, 147), (114, 153), (122, 161), (114, 166), (102, 164), (96, 168), (91, 162), (92, 150), (94, 140), (82, 118), (66, 120), (64, 110), (80, 106)])
    c.put('dragon', body, .36 + .85 * c.round(body, 4) + .25 * c.round(body, 1.5))
    # its scales, in rows
    neck = body & (blur(body.astype(float), 2) > .9)
    row = np.floor(yy / 3)
    scale = (yy % 3 == 0) & ((xx + 2 * (row % 2)) % 4 != 0) | (yy % 3 == 1) & ((xx + 2 * (row % 2)) % 4 == 0)
    c.val[neck & scale] -= .11
    ribs = c.mask([(86, 100), (86, 84), (92, 76), (100, 72), (110, 73), (110, 77), (99, 79), (97, 96), (103, 108), (109, 124), (109, 136), (106, 147), (99, 155), (103, 138), (99, 122), (90, 108)]) & scene
    c.put('belly', ribs & (blur(ribs.astype(float), 1) > .4), .25 + .62 * tones.along(lit, 0, 2) + .3 * c.round(ribs, 3))
    for m in (black([(84, 112), (92, 118), (100, 138), (99, 146), (88, 132)]), black([(108, 120), (118, 122), (126, 142), (116, 146), (110, 134)])):
        m &= shut < .8
        c.put('wing', m, .5 + .3 * c.round(m, 2))
    # the crest and its horns, the eye and the fire
    crest = c.mask([(113, 60), (124, 59), (129, 71), (127, 80), (121, 81), (117, 70)]) & scene
    c.put('wing', crest, .3 + .3 * (shut < .5))
    horn = black([(112, 60), (118, 54), (128, 58), (132, 72), (128, 80), (118, 78), (118, 66)])
    horn &= c.mask([(112, 60), (118, 54), (128, 58), (132, 72), (129, 72), (124, 62), (114, 61)])
    c.put('ivory', horn, .5 + .7 * c.round(horn, 1.5))
    eye = ink([(118, 81), (125, 81), (125, 87), (118, 87)], RED)
    c.put('fire', eye, .8)
    fire = ink([(112, 86), (122, 87), (138, 97), (138, 113), (112, 106)], RED)
    c.put('fire', closed(fire, 1), .3 + .75 * blur(fire.astype(float), 1.6))

    # --- the hero with the sword
    sword = ink([(44, 134), (54, 134), (65, 178), (58, 178), (50, 150)], CYAN) & ((yy > 142) | (xx > 47))
    sword &= c.mask([(48, 140), (52, 139), (64, 177), (59, 178)])
    c.put('steel', sword, .72 + .5 * c.round(sword, 1.5))
    man = ink([(46, 108), (82, 108), (84, 170), (46, 170)], YELLOW)
    c.put('skin', closed(man, 1) & ~dark, .55 + .8 * c.round(man, 2.5))
    hair = c.mask([(56, 110), (66, 110), (66, 129), (61, 128), (57, 120)]) & closed(man, 2)
    c.put('fair', hair, .5 + .8 * c.round(hair, 2))
    vest = black([(70, 126), (82, 120), (81, 142), (74, 150), (63, 146), (63, 137)])
    c.put('leather', vest, .4 + .6 * c.round(vest, 2))
    boots = c.mask([(63, 168), (80, 166), (80, 178), (63, 179)]) & closed(dark, 2) & scene
    c.put('leather', boots, .75 - .5 * shut + .4 * c.round(boots, 2))

    # --- the rock in front
    stone = black([(151, 183), (158, 170), (160, 163), (166, 159), (178, 160), (182, 168), (190, 180), (192, 183)], 2) | c.mask([(164, 163), (174, 162), (180, 183), (160, 183)])
    c.put('stone', stone, .3 + .2 * (1 - shut) + .8 * c.round(stone, 3))
    c.shade([(164, 163), (174, 161), (178, 170), (168, 172)], .16)
    c.shade([(168, 172), (178, 170), (184, 183), (170, 183)], .06)
    c.shade([(158, 171), (167, 172), (169, 183), (156, 183)], -.05)

    # --- the archer
    cape = black([(191, 101), (198, 102), (202, 112), (212, 118), (223, 132), (223, 160), (196, 154), (190, 130)])
    c.put('cloak', cape, .36 + .7 * c.round(cape, 4))
    for x0, x1, by in ((199, 197, .16), (204, 205, -.14), (209, 213, .16), (213, 220, -.12), (216, 224, .12)):
        c.shade([(x0, 126), (x0 + 1, 126), (x1 + 3, 156), (x1, 156)], by)
    tunic = ink([(150, 118), (194, 118), (200, 168), (180, 170), (150, 140)], RED)
    c.put('red', tunic, .52 + .8 * c.round(tunic, 3))
    for a, b, by in (((180, 141), (186, 164), .14), ((184, 141), (191, 165), -.14), ((189, 141), (194, 162), .12), ((166, 124), (176, 122), .1)):
        c.shade([a, (a[0] + 1, a[1]), (b[0] + 1, b[1]), b], by)
    bare = ink([(158, 98), (194, 98), (194, 164), (158, 164)], YELLOW)
    c.put('skin', bare, .58 + .8 * c.round(bare, 2))
    leg = ink([(204, 148), (224, 148), (224, 178), (204, 178)], YELLOW)
    c.put('skin', leg, .58 + .8 * c.round(leg, 2.5))
    bow = ink([(165, 80), (197, 80), (197, 98), (194, 121), (176, 121), (168, 100)], YELLOW)
    c.put('wood', bow, .62 + .7 * c.round(bow, 1.5))
    c.put('ivory', ink([(176, 117), (178, 117), (178, 121), (168, 137), (165, 137), (172, 128)], YELLOW), .85)
    c.put('gold', ink([(180, 124), (185, 124), (191, 158), (187, 158)], YELLOW), .7)
    head = ink([(193, 98), (209, 98), (209, 113), (193, 113)], YELLOW) | black([(193, 102), (202, 102), (202, 112), (196, 112)])
    head = closed(head, 1)
    c.put('fair', head, .52 + .8 * c.round(head, 2.5))
    quiver = black([(190, 126), (208, 110), (214, 103), (220, 109), (212, 118), (196, 132)])
    c.put('leather', quiver, .72 - .35 * shut + .5 * c.round(quiver, 2))

    # --- the kneeling hero
    clothes = black([(143, 130), (150, 128), (160, 128), (164, 146), (160, 152), (166, 160), (160, 172), (150, 170), (141, 160), (141, 178), (124, 180), (120, 176), (130, 172), (128, 152), (142, 148)])
    c.put('leather', clothes, .5 - .28 * (shut > .8) + .85 * c.round(clothes, 3))
    mane = black([(128, 108), (150, 108), (157, 118), (154, 122), (149, 128), (146, 131), (132, 131), (128, 122)])
    c.put('hair', mane, .26 + .6 * c.round(mane, 4) + .09 * np.sin((xx - 142) / 1.7 + (yy - 110) / 6))
    face = ink([(149, 119), (160, 119), (160, 129), (149, 129)], YELLOW)
    c.put('skin', face, .86 - .035 * (yy - 120))
    c.dab('hair', 0, (156, 122), (157, 122))
    c.stroke('skin', 1, (156, 127), (158, 127))

    # --- the title
    letters = (colour == RED) & scene & (xx > 104) & (yy < 71) & (xx < 216)
    soft = closed(letters, 1) & letters
    top = np.where(yy < 40, np.where((yy > 31) & (xx > 141), 32, 8), 42)
    tall = np.where((yy > 31) & (yy < 41) & (xx > 141), 8, 27)
    v = .92 - .62 * (yy - top) / tall
    v += .16 * (soft & ~shift(letters, 0, -1)) + .08 * (soft & ~shift(letters, -1, 0)) - .16 * (soft & ~shift(letters, 0, 1)) - .08 * (soft & ~shift(letters, 1, 0))
    shadow = (shift(letters, -1, -1) | shift(letters, -1, 0) | shift(letters, 0, -1)) & ~letters & blue
    c.val[shadow] = 0
    c.put('letter', letters, np.clip(v, .12, 1))

    # --- the frame
    out = ~scene
    c.put('frame', out, .3)
    on = bits.astype(bool)
    for x0 in (5, 229):
        side = (xx >= x0) & (xx < x0 + 22) & (yy >= 5) & (yy < 187)
        far = np.minimum(np.minimum(xx - x0, x0 + 21 - xx), np.minimum(yy - 5, 186 - yy))
        lit_side = (yy - 5 == far) | (x0 + 21 - xx == far)
        c.put('gold', side, np.where(far < 2, np.where(lit_side, .5, .3), np.where(lit_side, .95, .62)))
        inner = side & (far >= 4 - (x0 > 200) * 0)
        c.put('night', inner, .14)
        knot = inner & on & ((yy < 34) | (yy > 157))
        c.put('ivory', knot, .78 + .22 * ~shift(knot, 0, -1) - .3 * ~shift(knot, 0, 1) - .1 * ~shift(knot, -1, 0))
        t = (xx - x0 - 11) / 6.5
        post = inner & (np.abs(t) <= 1) & (yy > 34) & (yy < 157)
        c.put('night', post, np.clip(.86 - .75 * (t - .3) ** 2, .2, 1))
        for y in (35, 36, 37, 154, 155, 156):
            c.put('gold', post & (yy == y), .9 - .6 * (t - .3) ** 2 - .1 * (y in (37, 156)))
    rim = np.minimum(np.minimum(xx - 30, 225 - xx), np.minimum(yy - 6, 185 - yy))
    edge = (rim >= 0) & (rim < 2)
    sunny = (yy - 6 == rim) | (225 - xx == rim)
    c.put('gold', edge, np.where(rim == 0, np.where(sunny, .95, .6), np.where(sunny, .6, .35)))
    return c




def main():
    bits, colour = drawing()
    c = paint(bits, colour)
    c.bits = c.bits & (c.mat < 0)
    px, pal = c.finish(), c.palette()
    tones.save(os.path.join(TOP, 'art', 'loading', 'screen.png'), px, pal)
    tones.sheet(os.path.join(TOP, 'build', 'sheets', 'title.png'), bits, px, pal, 4)


if __name__ == '__main__':
    main()
