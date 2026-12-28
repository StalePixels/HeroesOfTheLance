# Heroes of the Lance Enhancer

A mod of the U.S. Gold Spectrum game Heroes of the Lance for the ZX Spectrum Next, with 256-colour pictures, hardware sprites and smooth scrolling. Its start-up is that of [SPO/OGE](https://github.com/StalePixels/SPOOGE). It needs a Next with 2 MB of RAM.

<img src="docs/screenshots/title.png" width="256" height="192" alt="The title screen"> <img src="docs/screenshots/fight.png" width="256" height="192" alt="Goldmoon fights a draconian in a hall of columns"> <img src="docs/screenshots/dragon.png" width="256" height="192" alt="The dragon breathes at Goldmoon">

Eight heroes go down into the ruins of Xak Tsaroth for the Disks of Mishakal. One of them is on the screen at a time, and the first four can use their magic. The dragon Khisanth has the Disks.

## Get the game

The game is on SPUN, the Next's package manager: [Heroes of the Lance Enhancer](https://spun.nextbestnetwork.com/catalogue/iaon3r). On a Next with SPUN:

```
.spun get iaon3r
```

Or download the [zip](https://spun.nextbestnetwork.com/catalogue/iaon3r/download) and copy its files to a folder on the SD card. The game's page is [www.stalepixels.com/dev/spooge/heroes_of_the_lance](https://www.stalepixels.com/dev/spooge/heroes_of_the_lance/).

## The original

The program plays the original disk image, `Heroes Of The Lance.dsk`. The first run downloads it through the Next's WiFi and saves it beside the NEX. Later runs need no network. You can also put the file there yourself. The program checks its size and its CRC32 at each start, and never writes over a file that is on the card.

Open `HeroesOfTheLance.nex` in the NextZXOS Browser.

## Before the game

Any key goes on from the title and from each page. The key 1 on the page of the credits leaves out the pages of the heroes.

Then the game asks for a number from its manual, as the original does: one of the abilities of one of the heroes. Type it and press ENTER.

## Controls

| | Keys | Joystick (Sinclair) |
|---|---|---|
| Left, right | O, P | 6, 7 |
| Up: run, or go into a door behind you | Q | 9 |
| Down: crouch, or go to a door in front of you | A | 8 |
| Fire | K | 0 |
| Menu | SPACE, or any key from SPACE to B | |

- Run and press fire to jump. A chasm in the floor kills the hero that falls into it.
- Hold fire with no run to use the long-range weapon, then press the direction that the hero looks in. Up or down changes the height of the shot.
- In a fight, press the direction that the hero looks in to strike. Up or down changes the height of the blow. The other direction is a step back.
- A letter of the compass blinks when there is a way out in that direction.
- The menu has the order of the heroes, the spells, and the things that they can use, take, give and drop. It also saves and restores a game, in `HeroesOfTheLance.sav` beside the NEX.

## Build

You need Docker, with the image `z88dk/z88dk:latest`, git, and Python 3.9 or later. After a clone, get the framework:

```
git submodule update --init
```

`make` builds `build/debug/HeroesOfTheLance.nex` and `make release` builds `build/release/HeroesOfTheLance.nex`. `make -j4` is faster.

The build does not need the original disk image. [AGENTS.md](AGENTS.md) says how the game works, [docs/map.md](docs/map.md) what is in the original, and [data/README.md](data/README.md) how the pictures get their colours.

## Licence

The framework in the program, Git Init to Games Hit, is Copyright (c) 2026 Xalior/Stale Pixels, under the [MIT licence](https://github.com/StalePixels/gitinit2gameshit/blob/main/LICENSE).
