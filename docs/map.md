# Map of the original

The original is one disk image, `Heroes Of The Lance.dsk`, 194816 bytes. `tools/map/original.py` makes the memory of the running game from it, and `tools/map/decode.py` decodes every picture and list. `tools/map/map.json` lists the items, and `tools/map/check.py` checks them. Addresses here are those of the running game, in hexadecimal.

## The disk

40 tracks, one side. Tracks 0 and 1 have a boot sector and a small file system. Track 2 has empty sectors of 256 bytes and is the disk's protection. From track 3 on, each track has 9 sectors of 512 bytes. The rest after track 35 sector 3 is empty.

The data is in blocks, one after the other, each from the start of a sector. Every block is changed in its place. To undo it, with key K:

1. From the last byte to the first: c = byte XOR K, new byte = c XOR b, then b = c. b starts as the backward seed.
2. From the first byte to the last: the same, with the forward seed.

The 16-bit sum of the bytes must then be the sum in the loader's table. `BLOCKS` in `original.py` has the places, seeds, keys and sums.

| Block | Runs at | What |
|---|---|---|
| p1 | bank 1, C000 | monsters, the panel |
| p3 | bank 3, C000 | the heroes, packed |
| p4 | bank 4, C000 | rooms, the lists of each level |
| p6, p7 | banks 6 and 7, C000 | scenery pieces |
| low | 66B0 | objects, tables of rooms and pieces, the dragon |
| code | 8000 | code, tables, texts, small font. The disk loads it at 87F0 and moves it |
| high | D800 | save and load |
| screen | 4000 | the loading screen, a Spectrum screen |
| intro | 6800 | the program before the game: title, credits, heroes, question |
| intro1, intro3 | banks 1 and 3, C000 | the portraits of the intro |
| boot, loader | 5B80, bank 6 F618 | loads the game after the intro |

## The screen

The view is the top 13 rows of characters, 256 x 104 pixels. The panel is below it, from row 13: the compass at the left, then the faces of the heroes in two rows of four, in their order, each with a bar for its health at its right. All the game is in columns of 8 pixels. A room is 35 to 210 columns wide, and the view shows 32 of them from the scroll column S.

The panel is a Spectrum screen from bank 1 ED00, by columns: for each of the 32 columns, 88 lines from line 104. The colours of the game are white on black. A menu gives the 24 columns in the middle of the view yellow paper (attribute 30), with a torn edge at both sides, the left one from C18D and the right one from C25D.

## Rooms

The table of rooms is at 73A7, one address in bank 4 for each room. Room numbers go from 1 to 84. 17 and 37 are not in use. A room has 12 bytes:

| Offset | What |
|---|---|
| 0 | width in columns |
| 1 | the strips of scenery |
| 3 | falls |
| 5 | exits |
| 7 | monsters |
| 9 | the columns where monsters turn |
| 11 | compass: 0 or 1, north up (east at the right), and 2 or 3 for the other sides, from the table at 890C |

**Scenery.** A list of 4 bytes: column, a byte without use, address of the pieces. FF ends it. The columns are 7 apart. The pieces of a strip are pairs: number of the piece, line. A FF before the number draws the piece over the others, and then its empty bytes do not cover. 0 ends the pieces.

**The maze**, rooms 55 to 84. The strips are those at DFE3, and the room's list has only the strips that differ, by their column.

**Pieces.** Piece n has its width in bytes and its height in characters at 7291 + 2(n - 1), its marker at 7451 + n - 1, and its address at 74DC + 2(n - 1). Pieces 1 to 86 are in bank 6, the rest in bank 7. The bytes go down each column of 8 pixels, then to the next column. The marker byte, then count, a, b, means the pair a b that many times. The address 75F2 means that there is no such piece.

**Exits.** 4 bytes: first column, last column, room with bit 7 for down, column in the new room. 0 ends the list. After the 0 come a room and a level: a hero that goes from here to that room changes the level.

An exit works when the front hero's column plus 1 is in its range, both ends in it. Then the compass shows an arrow at its top or its bottom. The key up, or down for bit 7, takes it, when left and right are not pressed, and the hero does not jump, does not use a long-range weapon and does not fight. A monster that is there keeps its column. The lost heroes that wait (bit 6 of the state) are dead for good, and what they had stays in the room.

The view in the new room: with the hero at column X, S = 0 when X is below 16. Else S = W - 32 when W - X is below 16, and X - 16 in all other cases.

**Falls.** Pairs of columns, in order. At one of the two columns the hero stands at the edge, and the game keeps that column. Between them he falls, unless he jumps, and he is lost for good. The next hero starts from the kept column, also when that was the edge of another fall, and before the first edge it is 0. The view does not move with him then. If all are lost, the game ends.

**Monsters.** Pairs: column, then a byte with the kind of the level in its low four bits and the first frame in the high four. FF as the column is a dead one. The list changes during the game: the column of a monster that is left behind is written back.

**Level.** At BE9B + 4 x level: an address in bank 4 and an address of a list that ends with FF. The list is copied there at the start of the level, and it puts the monsters back. At BE7F + 4 x level: the addresses of two lists. The first has the pictures of the kinds, the second their types.

The game starts in room 1 at column 6, level 1.

## Heroes

8 records of 43 bytes at BC10. In the order of the records: the cleric, the knight, the warrior, the mage, the half-elf, the kender, the plainsman, the dwarf. The order of the party is 8 bytes at BD68. The first four that are alive are the front row, and the first of these is on the screen.

| Offset | What |
|---|---|
| 0 | number, 1 to 8. Bit 7: lost for good. Bit 6: dead, and his things are where he fell |
| 1 | name |
| 3 | health. The bar has a line for each 16 |
| 5 to 10 | strength, intelligence, wisdom, dexterity, constitution, charisma |
| 11, 12 | base values, not used in play |
| 13 | shots left |
| 14 | number of things that he has, 9 at most |
| 18 | main figures in bank 3, 1408 bytes when unpacked: 11 frames |
| 20 | sequence of his moves in a fight |
| 22, 23 | number to hit: in a fight, and from far. A smaller one is better |
| 24 | armour class, which can go below 0. A smaller one is better |
| 25, 26 | dice for damage: in a fight, and from far |
| 27 | plus to damage |
| 28, 29 | the spell on him, and its passes left. FF: no end |
| 30 | missile, from the table at BEB9 |
| 31 | health at the start, the most that he can have |
| 33 | sequence of his walk |
| 35, 37 | figures for a fight, 5 frames, and for shots, 3 frames. The knight has no shots |
| 39, 41 | words for unpacking, and the dictionary |

**Frames.** A figure is 4 characters wide and 4 high, 128 bytes, by columns. 0 to 4 walk, 5 to 7 run, 8 jump, 9 fall, 10 crouch. The sets for a fight and for shots replace the frames from 5 on, for as long as they last. A figure looks to the right, and it is mirrored for the left. What is behind it is hidden from the first to the last pixel of each line.

**Unpacking.** The first byte at offset 39 is the zero marker, and the bytes after it, up to the one that comes again, are the tokens. In the figure, the zero marker and n are n zeros. A token stands for the bytes in the dictionary after it, up to the next token. In these the zero marker works too. All other bytes are themselves.

## A pass

The game does its work once a pass. A pass of the original takes 13 frames of 1/50 s when the view stands still, and 9 when it scrolls. A run does two half passes of 7 frames each.

In a pass, in this order: keys, menu, exits, compass, start and end of a fight, health bars, the plainsman's help, spells, falls, dragon, a new monster, a new missile, traps, the hero, the scroll, missile, dragon, monster. The second half pass of a run has only: falls, compass, a new monster, a new missile, the hero, the scroll, missile and the figure of the monster.

**Controls.** Q up, A down, O left, P right, K fire. Also 9, 8, 6, 7 and 0, a Sinclair joystick. Any key of the row SPACE to B opens the menu, except during a jump.

**Random numbers.** The state is a word at 8F86. A new value: H = R + H + L, then add 3DB5, then L = L + H. R is the refresh register. The result is H. A roll of 20 takes the low five bits of a number until they are below 20, and adds 1.

## The hero

- Left and right move him one column in a pass. He walks with the frames of the list at offset 33: bit 6 is its end.
- With up he runs: a column in each half pass, so two in a pass. The frame goes from 5 to 7 and again. The mage cannot run.
- The scroll follows him: to the right when he is 15 columns or more into the view, to the left when he is at 11 or less, while the room has more. At the end of a room he goes on to column 28 of the view, and to column 2 at the left.
- Fire during a run is a jump. The list at BBDF has its frames, one for each half pass: bit 6 is 7 lines up, bit 5 is 7 lines down, and bit 7 is the end. He goes on in the direction of the start. Near a monster in a fight he does not move on.
- The mage jumps from a walk, with up and fire together. He floats for 13 half passes and his height does not change.
- **Long-range weapon.** Fire without a run brings the figures for shots, for as long as it is held. Then a key in the direction that he looks is a shot, when he has one left. The other direction is a step back, and he does not turn. Down is a crouch, but not for the mage. The list at BBED has the frames of a shot, and bit 7 lets the missile go. After a shot he waits 5 passes. The cleric and the mage always have shots, but each one of the cleric takes a charge of the blue staff.
- The missile goes 3 columns in a pass. With up or down it changes its line by 8 after 2 passes, and again after 5. An axe or a spear stays on the floor at its end, one column back, and its owner has to take it and use it before he can throw again.

## Traps

Pairs at BDDB: room, column. A trap starts when the hero looks to the right and is 2 or 3 columns before it, or looks to the left and is at it or 1 before it. A jump saves him. Each trap works once. If the kender leads, a text says that he took it away. In other cases a dart comes down 16 lines in each pass and half pass. At the fourth step it hits a hero from 3 columns before it to 4 after it. The key up saves all but the mage. It takes 100 from his health.

The staff's second spell shows the first trap in the 20 columns before the hero.

## Fights

A fight starts when a monster is within 3 columns to the right or the left. It waits for the end of a jump or a shot. The word COMBAT shows below the compass. When both look in the same direction, they turn to each other. The fight ends when they are farther apart.

**The hero in a fight.** A key in the direction that he looks is a blow, and the other direction is a step back. The sequence at offset 20 has a byte for each pass: the frame in its low four bits, bit 7 for a step on, when the monster is 3 columns away or more, bit 6 for the moment of the hit, and bit 5 for a frame that changes with the height of the blow: one more for down, one less for up. A monster of type 6 is hit only with down.

**A blow at a monster.** The table at BE09 has 3 bytes for a type: its number to hit, its armour class, and its largest damage. N is the hero's number to hit (offset 22 in a fight, 23 from far) less the armour class. Spell 1 makes N lower by 2, spell 5 by 1. Below 0 it always hits. In other cases a roll of 20 below N misses. Damage: a random number from 1 to the dice at offset 25 or 26, plus offset 27, and 3 more with spell 4. The warrior does no harm to types 4 and 5. With a spell of the mage there is no roll: spell 7 does 3 and spell 11 does 2 to 5, and any other ends the fight with no damage.

**Health of monsters** at BE2C, by type. One that goes below 0 is dead. A cloud takes its place for 2 passes, its column in the list becomes FF, and the count of its type at BDCF goes up.

**A monster's blow at the hero.** N is the number to hit of the type less the hero's armour class, 0 at least and 18 at most. Spell 1 adds 2 and spell 5 adds 1. A roll of 20 below N misses. Damage: a random number from 1 to the largest of the type. 6 or more also takes 0 to 3 from each of the next three heroes. Type 5 also makes his armour class 1 worse for good.

A hero with less than 0 is dead. He goes to the end of the order, what he took stays on the floor, and so does the blue staff. His own weapon stays there when the others leave the room.

**The help of the plainsman.** When the cleric leads, the low byte of her health is below 50 and a fight is on, the plainsman changes places with her, if he lives. The original looks at the low byte only, so this also happens at 256 to 305.

**What a monster does** outside a fight, by its type:

| Type | |
|---|---|
| 1 | Goes to 7 or 8 columns from the hero, and back when it is nearer. There, or by chance 1 in 8 on its way, it stops for 4 passes and casts a spell that hits as a blow does. Each cast gives 2 charges to the staff of the hero who leads: to the mage's up to 99, to the blue one up to 199 |
| 7 | The same at 5 or 6 columns, with acid. Spell 6 saves the hero |
| 4, 5, 8, 9 | Walks, and turns by chance 1 in 8 in each pass |
| the others | Walks |

All turn at the ends of the room and at the columns in the room's list. Type 1 only stops there. In a fight each follows a list of steps, 06 06 07 08 with its hit for most, and lists of their own for types 2, 5 and 6 (from BBAE on). The list repeats. Type 7 never fights in this way.

A monster comes into play when its column is 4 before S or 32 after it. It leaves when it is 5 before S or more than 32 after it. In a new room the first one in view comes, unless it is nearer than 5 columns.

## The menu

The entries, in the order of the texts at C942: change the order, spells of the mage, spells of the staff, use, take, give, drop, save, load, back. The texts end with FF. The chosen line is red, the others are blue.

- **Order.** The cursor goes over the faces. The first choice and the second change places, when both are alive. A page shows the numbers of the hero under the cursor.
- **Spells of the mage**, when he lives, is one of the first four, and his staff has a charge (CC2D). The entries are spells 7 to 14 on him. 7, 11 and 14 only change what his next shots do, and each shot takes a charge. 8 and 9 try to hold the monster after 3 passes, and 10 with a web. 12 and 13 show hidden things of the room: bit 6 and bit 7 of their number. 14 is the end for all: with 5 charges, a shot kills everybody, and in the dragon's level that wins.
- **Spells of the staff**, when the hero that has the blue staff is alive and one of the first four. All but the cleric see only the first four. CC2C has the charges. They work on the front hero, and his old spell ends:

| Entry | Charges | What it does |
|---|---|---|
| 1 | 1 | health, 10 to 73 more |
| 2 | 2 | shows traps, 250 passes |
| 3 | 5 | health, 50 to 255 more |
| 4 | 10 | spell 6, against breath and acid, 150 passes |
| 5 | 1 | spell 1, 255 passes |
| 6 | 2 | tries to hold a monster of type 1, 2, 3 or 10 after 3 passes |
| 7 | 2 | spell 4, 150 passes |
| 8 | 3 | spell 5, 80 passes |
| 9 | 5 | a dead hero who lies here lives again with a quarter of his health, and leads |

  With too few charges the staff loses them all and does nothing, except entry 6, which still works.
- **To hold a monster:** when the passes at 9147 are over, a roll of 20 below 12 does it. A held monster stands still until it is dead or left behind.
- **Use.** The spear (9) for the warrior and the axe (11) for the dwarf go back to the hand. The quivers (14: 12 shots, 15: 20) are for the half-elf and the plainsman, and the pouch (16: 20 shots) for the kender. They stay in the list and are not counted any more. The wand and the scrolls (45, 46, 54) give the mage's staff 10 charges. Of the potions, 47 gives 20 to 199 health and 50 twice a number of that range in one byte, 48 is 6 more damage for 255 passes, 49 is spell 6 for 255, and 51 makes the armour class 2 better for 255 passes. The rings do that for good, 52 by 1 and 53 by 3.
- **Take, give, drop.** A thing is 4 bytes at B9D1: number with bits 6 and 7 for hidden, room or F0 and the hero (E0 for the weapon of the start), column, height in characters. A hero has 9 at most. The blue staff (1) burns all but the cleric, the knight, the warrior and the plainsman, and the mage's staff (2) burns everybody: 50 from the health, and never below 1. The Disks (55) end the game when somebody takes them.
- **Save and restore.** Not in the dragon's level.

## The end

Room 40 has the dragon. Its head is at column 68 and its body at 71, and it shows when S is 35 or more. The hero cannot pass column 64 while it lives. By its list at 7912 it breathes: the breath starts at column 66 and goes 2 columns in a pass, and there and back. At the hero it takes 100, unless he has spell 6. Only the blue staff kills it: the hero that has it holds fire and presses the direction, and the staff flies to the dragon and is gone. 100 turns later the game ends.

There are three endings: all are lost (0 points), the dragon is dead or the mage broke his staff in its level (2000), somebody took the Disks (12000). Each dead monster adds the points of its type from B9B6. The original also goes through the things that the living have, but it compares the wrong bits, so they add nothing.

## Before the game

The title, with the tune. A key shows the credits (9134). After the next key come the pages of the eight heroes, unless that key is 1. A page has a portrait and a text. The portraits are rows of bytes from the top, then the colour cells. Then a question: a random one of the first five numbers of a random hero, as the manual has them. The table of answers is at 9444, two digits in a byte, 5 for each hero. A wrong answer stops the program.

The intro has a second copy of the title at 6800 and of the panel at 8494.

## Sound

The player is at A000, and the interrupt calls A003 50 times a second. The intro has the same player and data.

**Effects.** A007 starts effect A, 0 to 10. A8D9 has 13 bytes for each: an instrument, the period of the tone, and the length in fiftieths. An effect takes voice 0, and a new one replaces it.

**Instruments**, 10 bytes: attack, decay, level, release and peak of the volume in eighths of a step, the wait before the pitch moves (FF: never), the steps between two turns of the pitch, the change of the period for each step (2 bytes), and flags: 1 tone, 2 noise, 4 the envelope of the chip.

**The tune.** A875 has the address of the order for each of the three voices. In an order: 0 to 7F is a pattern, 80 to BF repeats the next one, C0 to C7 and a byte set an instrument, FE and a byte set the pitch, and FF is the end. In a pattern: a note and its length, 7F and a length for a rest, 7E, a period and a length, 80 to 87 an instrument, 88 to BF a chord, FF the end. The periods are at A331.
