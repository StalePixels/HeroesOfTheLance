# The colours of the game's pictures

The original's pictures have one bit for each pixel. `tools/pics.py` unpacks each one from the disk image, and a mask turns it into ours: the index of our pixel XOR 0xFF (0x0F in a sprite) where the original's bit is set. Git has the masks and the palettes. `art/` has the finished PNGs, which show the original's shapes, so git ignores them. `tools/pics.py png` makes them again from the masks and the disk image.

The loading screen goes through `tools/masks.py`, because it is not packed.

## Sets

A set is a palette, `palettes/SET.nxp`, 2 bytes for each colour. A colour has 3 bits each of red, green and blue.

| Set | Pictures | Indexes |
|---|---|---|
| `view` | `scenery/`, `things/`, `panel/` | 256, for Layer 2 during play |
| `hero1` to `hero8`, `foe0` to `foe9` | the figures, 32 x 32 sprites | 16 each |
| `dragon` | the dragon and its breath | 16 |
| `shots` | everything that flies, the stone block of a trap, and the cloud of a dead monster | 16 |
| `intro1` to `intro8` | one hero each, for the pages before the game | 256 each |

In `view`:

| Indexes | For |
|---|---|
| 0 | black |
| 1 to 159 | scenery |
| 160 to 207 | things |
| 208 to 226 | panel: its frame and compass |
| 227 | transparent. No other index has the colour 0xE3 |
| 228 to 247 | the faces in the panel |
| 248 to 255 | the program: texts, the paper of the menu, the bars |

In a set of 16, index 3 is transparent.

## Transparent pixels

`tools/pics.py list` says how the program draws each picture.

- `flat`: covers what is behind. No pixel is transparent.
- `bytes`: some rooms draw it over others, and then a transparent pixel shows what is behind. In the original those are the bytes with 8 clear pixels. In ours each pixel can be transparent, so the outline of a statue or a pipe is exact. A room that draws the piece as it is shows a transparent pixel in black.
- `over`: a clear pixel of the original is transparent.
- `figure`: on each line, what is outside the first and the last pixel of the original is transparent. A large clear area inside, such as the one between a sword and its arm, is transparent too, with a dark line of one pixel left around the figure.

The black and white PNG from `tools/pics.py png` already has the transparent pixels in the right places. Keep them.
