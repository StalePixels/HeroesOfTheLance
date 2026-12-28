# Tests

## Against the original, on the desktop

`test/rules/run.sh [GAMES]` runs our rules and the original side by side. A small ZX Spectrum +3 (`p3.c`) runs the original from its disk image. Both get the same keys and the same random numbers, and after each pass the test compares positions, frames, health, things, spells, and the state of fights and missiles.

| Part | What it does |
|---|---|
| `walk` | A random hero in a random room, with keys that move, jump, shoot and fight |
| `menu` | Spells, the order, and using, taking, giving and dropping things |
| `sound` | The registers of the sound chip after each interrupt, for each effect and the tune |

When `build/debug` or `build/release` has a NEX, the test runs its compiled rules too (`next.c`), because zsdcc can change what the source says. `stale_hl.py` lists the places in the whole program that have the form of one such fault. Look at each in the source.

It needs a C compiler and:

| Variable | What it is |
|---|---|
| `PLUS3_ROMS` | a folder with `plus3-0.rom` to `plus3-3.rom` |
| `Z80_CORE` | a clone of https://github.com/superzazu/z80 |

The disk image is in `original/`. To run one game, use `test/rules/many.py SEED SEED+1 PASSES walk` after `run.sh`.

## On the Next, in the emulator

`test/run.sh NAME...` runs scenarios at the same time, each on an SD card of its own. `BUILD_TYPE` is `release` unless it is set.

| Variable | What it is |
|---|---|
| `HOTL_DSK` | the disk image, under a name with no spaces |
| `HOTL_RUNS` | a folder for the results |
| `PINESY_HARNESS` | the folder of pinesy-harness |
| `PINESY_HARNESS_IMAGES` | a folder for the copies of the SD card |

| Scenario | What it checks |
|---|---|
| `start` | Layer 2 has the loading screen, pixel for pixel, in its colours |
| `download` | The first start with no original on the card. It runs in real time and needs the network |
| `compose` | Every picture in RAM is that of its PNG in `art/` |
| `walk`, `fight`, `shoot`, `door`, `menu`, `order` | Each goes through the intro, answers the question, and plays. `play.txt` has a line for each pass, with the pictures that were shown and the frames with no new one |
| `busy` | The dragon breathes while the hero runs, scrolls and throws: the most that can be on the screen |
| `hz60` | `walk` on a 60 Hz machine. A pass has to take the same time |
| `dragon`, `lost`, `disks` | Each restores a saved game (`make_save.py`) and goes to one of the three endings |

`lib.lua` finds the program's variables by their names in the link map.
