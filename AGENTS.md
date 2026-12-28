# HeroesOfTheLance

A NEX program for the ZX Spectrum Next, written in C for z88dk with zsdcc. It uses
the framework at `lib/gitinit2gameshit` (the `sp_` functions).

## Where to read

- The framework's `README.md`, then `docs/tools.md` and `docs/getting-started.md`.
- One doc per library folder in the framework's `docs/`. Read a folder's doc
  before you call its functions: it gives each function's arguments, the MMU
  slots and registers it changes, the library functions it calls, and where it
  may be linked.

## How this project is built

- `Makefile` is the hand-written build. It includes `banks.mk`.
- `banks.mk` belongs to `sp.py`. Do not edit it; run `sp.py` to change it.
- `src/main.lst` lists the files compiled into main memory. Each bank has
  `src/<bank>/<bank>.lst`. Paths in a `.lst` are relative to the `.lst`.
  A line `@path.lst` takes in another list; `sp.py lib add` writes one for a
  library function with a list of its own (the framework's docs/tools.md).
- `make` builds `build/debug/HeroesOfTheLance.nex`. `make release` builds `build/release/HeroesOfTheLance.nex`,
  with zsdcc's slower, deeper register allocator search. Each type builds only
  what changed in its own folder: change type without `make clean`.

## Use sp.py, not hand edits

`sp.py` is `lib/gitinit2gameshit/tools/sp.py`. Run it from this directory.

- `sp.py bank add NAME NUMBER` makes a 16K bank and adds it to `banks.mk`.
  `sp.py bank add NAME PAGE --page` makes an 8K page instead.
- `sp.py bank list` shows main memory and the banks, with their files.
- `sp.py lib add FUNCTION BANK` adds a library function, and every library
  function it calls, to a list. `BANK` is a bank name, a bank number, a page
  name, or `main`. Read its warnings: they quote the doc rules about where the
  function may be linked.
- `sp.py core set VERSION` states the core version the project requires, for
  example 3.03.03. A framework folder that needs a newer core stops the build.
- `sp.py check` compiles every framework file.
- `sp.py size` lists the bytes that each bank and page uses and has free, after
  a build. With a bank or page name, or `main`, it lists what is in it.
- `sp.py trk compile SONG.spm --out FILE` compiles a song for the music player,
  the framework's `tracker` folder (`docs/tracker.md`).

Your own `.c` files go in the `.lst` of the bank, or of main memory, where they
belong. Code in a bank runs at 0xC000; call it from main memory with `sp_far16`
or `sp_far16_ptr`. Code in a page runs at 0xC000 too; call it with `sp_far8` or
`sp_far8_ptr` (see the framework's `docs/mem.md`).

## The original game

The program reads its graphics and data from the original files on the SD card.

**Nothing of the original goes into git, the NEX or a release zip**: no code, no
data, no picture made from it. `.gitignore` covers the original files and the
finished PNGs. Masks and palettes are tracked.

- `game.cfg` has the original files, their size and CRC32, the server, the
  start-up screen's text and colours, and the place of the loading screen.
  `tools/config.py` checks it and writes `src/config.h`.
- `src/spooge.h` has the memory plan, the results and the start-up.
- `src/disk/disk.h` is the interface for the game: load a group of pictures and
  its data, load a palette, find a picture, read any bytes of an original file.
- `gfx/pictures.json` has the tables of the pictures and the data.
  `tools/pack.py` writes `src/disk/pics.h` and `src/disk/regions.h` from it.
  `gfx/README.md` describes the tables, the masks and `tools/masks.py`.
- `spooge.mk` has the build rules for all of these. The `Makefile` includes it.

Do not edit `src/config.h`, `src/disk/pics.h` or `src/disk/regions.h`: `make`
writes them. A change to the tables can change the numbers in them.

The pages `boot` (40) and `disk` (41) run at 0xC000. Main memory calls them with
`sp_far8` and `sp_far8_ptr`, and a request or a file name for them is in main
memory. The start-up runs with interrupts off. `src/boot/net.lst` has the
network functions, and `make` leaves it out when no file has an `nbn_path`.

## How this game works

[docs/map.md](docs/map.md) has the original: its disk, formats and rules. [data/README.md](data/README.md) has our pictures. `gfx/pictures.json` stays empty, because everything on the disk is scrambled over whole blocks and most pictures are packed. `tools/pics.py` does for them what `tools/masks.py` does for the loading screen.

**Start.** `load_all` (`src/front/load.c`) reads the blocks of the disk with `orig_read`, undoes the scrambling in RAM, and checks the sums. It reads our masks from the end of the NEX to the pages where the pictures stay, and `compose` puts the original's pixels under them. The original's data keeps its addresses: `orig`, `orig_word` and `orig_bank` read it.

**Files**

| Where | What |
|---|---|
| `src/main.c` | the loop, and how long a pass takes |
| `src/game/` | main memory: the page plan (`game.h`), time, keys, calls from bank to bank |
| `src/rules/` | bank `rules`: what a pass does. `state.c` is in main memory |
| `src/play/` | bank `play`: the view, the sprites, the panel, the texts, the menu, the endings |
| `src/front/` | bank `front`: load, intro, saved games |
| `src/music/` | bank `music`: the player for the original's tune and effects |

**Time.** The rules run once a pass, 13 fiftieths of a second, 9 when the view scrolls, and twice 7 in a run. `view_step` shows the change of one pass as a glide over that time. At 60 Hz a frame counts 5 of the 6 parts of a fiftieth.

**The rules change the state and nothing else.** They call `show_*` in main memory when something has to be seen before the pass goes on. Code in one bank never calls code in another: use `bank_call`, `bank_call_n`, or `ask` for the menu.

**The view.** `room_draw` draws a whole room to 26 pages, 2048 pixels in a row. Layer 2 shows 256 of them. The scroll register moves it, and `column` copies each new column of pixels. The copper sets the scroll back to 0 below line 103, for the panel. A text over the view needs `view_flat` first, and `view_all` after it.

**Sprites** have 4 bits for each pixel. Each figure has its own sprites and patterns (`S_*` and `P_*` in `view.c`), and `pattern_send` loads a picture when it changes.

**MMU.** Code in banks uses MMU2 and MMU3 for everything that it reads and draws. Call `files_on` before a file call. The interrupt changes MMU6 and MMU7 only, and puts them back.

**Sound.** The interrupt runs the player 50 times a second, at 60 Hz too. Switch interrupts off to start an effect, because it changes the same state.

## The compiler

zsdcc can lose what is in HL when it compares something with a variable: it loads the variable's address into HL, and code after that still uses the old value. The two sites with `WORKAROUND(z88dk)` say what to do. So after a change:

- `test/rules/run.sh` compares the compiled rules of `build/debug` and `build/release` with the original, not only the source.
- `test/rules/stale_hl.py NEX MAP` lists the places of that form in the whole program. `shot_seen_cols` and `room_put` are right: both use the same variable again.

The `Makefile` builds with `-SO2`, because the extra peephole rules of `-SO3` change what some code does. It links the 16K banks at 0xC000, so that an array in a bank gives no warning.

## Rules for a change

- `src/rules` also builds on the desktop, and `test/rules` compares it with the original. Keep faults of the original, and say in a comment that they are the original's.
- `src/play`, `src/front` and `src/music` have no such comparison. Run the scenario that shows the change.
- After a new or changed PNG: `tools/pics.py make`, which also writes `data/pictures.json` for the build.
- `tools/map/make_map.py` writes `tools/map/map.json`, and `tools/map/check.py` checks it. Both need the disk image in `original/`.
- [test/README.md](test/README.md) has the tests.
