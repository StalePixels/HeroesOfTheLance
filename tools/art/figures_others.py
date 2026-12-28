"""The designs of the dragon and of what flies. figures.py explains the marks."""

DRAGON = {
    'colours': {1: (0, 0, 1), 2: (1, 1, 2), 4: (2, 3, 4), 5: (4, 5, 6), 6: (2, 0, 2), 7: (3, 1, 3), 8: (4, 2, 5),
                9: (2, 2, 3), 10: (4, 4, 4), 11: (6, 6, 5), 12: (7, 6, 0), 13: (4, 0, 0), 14: (2, 5, 0), 15: (6, 7, 2)},
    'materials': {'scale': (1, 2, 4, 5), 'wing': (6, 7, 8), 'sheen': (2, 4, 5), 'belly': (1, 9, 10), 'horn': (9, 10, 11), 'mouth': (13, 10, 11), 'eye': (12,),
                  'acid': (14, 14, 15), 'spray': (14, 14, 14)},
    'solid': ('wing', 'mouth', 'belly'),
    'base': 'scale',
    'frames': {
        'head1': 'wing 40,5 46,0 56,0 63,8 64,18 40,20 38,17 42,12; mouth 4,16 14,20; sheen 38,22 43,22 49,26 44,28 38,25; horn 23,22 31,27; eye 10,9 13,9; eye 11,10 12,10',
        'head2': 'wing 37,6 38,2 45,0 53,0 60,8 60,18 38,19 36,17 40,11; mouth 3,20 12,24; sheen 38,22 43,22 49,26 44,28 38,25; horn 20,22 30,28; eye 8,13 11,13; eye 9,14 10,14',
        'head3': 'wing 36,6 38,2 44,1 52,1 58,8 59,16 50,20 38,19 35,16 40,10; mouth 2,26 13,30; sheen 38,24 43,24 49,28 44,29 38,26; horn 20,24 28,29; eye 7,19 11,19; eye 9,20 10,20',
        'head4': 'wing 38,5 39,1 46,0 54,0 61,8 61,15 52,18 38,18 36,16 41,9; mouth 2,24 12,28; sheen 38,22 43,22 49,26 44,28 38,25; horn 20,22 28,28; eye 7,17 11,17; eye 8,18 10,18',
        'body': 'belly 24,1 31,1 31,8 26,14 32,19 31,23 22,23 21,14; horn 5,21 22,23',
        'breath0': 'acid 0,0 31,31; spray 0,0 9,31; spray 16,12 31,31',
        'breath1': 'acid 0,0 31,31; spray 0,0 9,31; spray 22,19 31,31',
        'breath2': 'acid 0,0 31,31; spray 0,0 31,24; spray 0,30 31,31',
    }}

SHOTS = {
    'colours': {1: (2, 2, 3), 2: (4, 4, 4), 4: (6, 6, 5), 5: (3, 1, 0), 6: (5, 3, 1), 7: (7, 5, 2), 8: (3, 3, 4), 9: (5, 5, 6), 10: (7, 7, 7),
                11: (1, 3, 0), 12: (3, 6, 0), 13: (6, 7, 3), 14: (6, 1, 0), 15: (7, 6, 0)},
    'materials': {'smoke': (1, 2, 4), 'block': (1, 8, 2), 'wood': (5, 6, 7), 'steel': (8, 9, 10), 'fire': (14, 15, 10), 'stone': (1, 2, 4), 'spit': (11, 12, 13)},
    'solid': ('smoke', 'block', 'fire', 'stone', 'spit', 'steel'),
    'base': 'smoke',
    'frames': {
        'cloud0': 'smoke 0,0 31,31', 'cloud1': 'smoke 0,0 31,31',
        'block0': 'block 0,0 31,7', 'block1': 'block 0,0 31,7',
        'arrow0': 'wood 0,0 12,7; steel 13,0 15,7',
        'spear0': 'wood 0,0 19,7; steel 20,0 23,7',
        **{f'sparkle{i}': 'fire 0,0 15,7' for i in range(6)},
        **{f'stone{i}': 'stone 0,0 7,7' for i in range(4)},
        **{f'spit{i}': 'spit 0,0 7,7' for i in range(4)},
        'axe0': 'wood 0,0 15,15; steel 7,4 13,9',
        'axe1': 'wood 0,0 15,15; steel 6,8 12,13',
        'axe2': 'wood 0,0 15,15; steel 2,6 8,11',
        'axe3': 'wood 0,0 15,15; steel 4,1 9,5',
    }}

DESIGNS = {'dragon': DRAGON, 'shots': SHOTS}
