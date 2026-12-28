/* The rules of the game: the state, and what one pass does to it. Nothing here
 * draws or plays a sound: the rules leave requests for that. docs/map.md has
 * the rules in words. Also built on the desktop, for the comparison with the
 * original (test/rules). */
#ifndef RULES_H
#define RULES_H

#include <stdint.h>

/* The controls. */
#define K_RIGHT 0x01
#define K_LEFT  0x02
#define K_DOWN  0x04
#define K_UP    0x08
#define K_FIRE  0x10

#define HEROES 8
#define VIEW_COLS 32
#define FLOOR_Y 64              /* the top line of a figure that stands */
#define LAST_ROOM 40            /* the room of the dragon */
#define LAST_LEVEL 8
#define STAFF 79                /* the place of the staff in the list of things */

/* A hero, in the order of the original's records. */
typedef struct {
    uint8_t no;                 /* 1 to 8, and the two bits below */
    uint16_t name;
    uint16_t health;
    uint8_t ability[6];
    uint8_t base[2];
    uint8_t shots;
    uint8_t things;
    uint8_t unused[3];
    uint16_t figures;
    uint16_t moves;             /* the frames of a blow */
    uint8_t hit, hit_far;
    uint8_t armour;
    uint8_t dice, dice_far;
    uint8_t plus;
    uint8_t spell, spell_left;
    uint8_t missile;
    uint16_t health_most;
    uint16_t walk;              /* the frames of a walk */
    uint16_t fight_figures, far_figures, words, dictionary;
}
#ifndef __SDCC
__attribute__((packed))
#endif
hero_t;
#define H_LOST 0x80             /* for good */
#define H_DEAD 0x40             /* the staff can raise him */

typedef struct {
    uint8_t x;                  /* a column of the room */
    uint8_t y;                  /* a line of the view */
    int8_t dir;                 /* 1: right, -1: left */
    uint8_t frame;
} actor_t;

/* The monster. */
extern actor_t foe;
extern uint8_t foe_on;          /* 0, 0xFF, or 0x80 while it dies */
extern uint8_t foe_kind;        /* its figures: page 1, 0xC000 + 0x480 * kind */
extern uint8_t foe_type;
extern uint8_t foe_health;
extern uint8_t foe_cloud;       /* the cloud of a dead one has replaced it */
extern uint8_t foe_web;
#define FOE_HELD 0x80           /* in the frame */

/* The one thing that flies, the dart of a trap, or the mark on a trap. */
extern actor_t shot;
extern uint8_t shot_on;
#define SHOT_FLIES 0xFF
#define SHOT_ENDS  0x80         /* seen for one pass */
#define SHOT_DART  0x40
#define SHOT_MARK  0x20
extern uint16_t shot_look;      /* the original's address of its picture */
extern uint8_t shot_w, shot_h;  /* in characters */
extern uint8_t shot_age, shot_keys, shot_seen;

/* The front hero, who is on the screen. */
extern actor_t man;
extern uint8_t man_col;         /* his column in the view. After a fall it can
                                   differ from man.x - scroll_x */
extern uint8_t man_set;         /* which figures he has */
#define SET_WALK  0
#define SET_FIGHT 1
#define SET_FAR   2
extern uint8_t jump, far_mode, fight;
#define FIGHT_NEAR 0xFF         /* a monster is near, and he cannot fight yet */
#define FIGHT_ON   0x80

extern hero_t heroes[HEROES];
extern uint8_t order[HEROES + 1];       /* the numbers, front first */
#define FRONT (heroes[order[0] - 1])
extern uint8_t kills[12];

/* The things. where: a room, 0 for nowhere, 0xE0 | hero for the weapon that he
 * started with, 0xF0 | hero for what he took. */
typedef struct { uint8_t what, where, x, row; } thing_t;
#define T_HIDDEN 0xC0
#define THINGS 110
extern thing_t things[THINGS];
extern uint8_t things_n;
extern uint8_t things_moved;     /* the room has to be drawn again */

/* The body of a dead hero, by his number, is one of the things. */
#define BODY(n) (things[90 + (n)])

/* The room. */
extern uint8_t room, level, room_w, scroll_x;
extern uint8_t way_up, way_down;        /* the arrows of the compass */
extern uint8_t compass;

extern uint8_t staff, magius;   /* the charges of the two staffs */
extern uint8_t held;            /* passes that a monster stays held, and bits */
extern uint8_t dragon, dragon_frame, breath, thrown, dead_time;
extern uint8_t running;         /* 1 in the pass that has a second half */

extern uint8_t keys;

/* What the pass asks for. */
#define E_NONE    0
#define E_RESTART 1             /* the pass ended early: start the next one */
#define E_ROOM    2             /* a new room: draw it */
#define E_LOST    3             /* the end: nobody is left */
#define E_DISKS   4             /* the end: they have the Disks */
#define E_WON     5             /* the end: the dragon is dead */
extern uint8_t event;

extern uint8_t sounds[4], sounds_n;
void sound(uint8_t n);

/* For the program to show. Each may take its time. */
#define TXT_TRAP    0xC916      /* the original's addresses of the texts */
#define TXT_PROTECT 0x95AE
extern void show_text(uint16_t text);
extern void show_fall(void);            /* one step of the front hero's fall */
extern void show_dead(uint8_t place);   /* the face at this place */
extern void show_flash(uint8_t times);
extern void show_order(void);           /* the faces have new places */

/* A half of the pass is ready: the second half of a run follows it. */
extern void show_half(void);

/* Reads the original's memory: in the program's own, or in a 16K bank. */
extern uint8_t orig(uint16_t at);
extern uint16_t orig_word(uint16_t at);
extern uint8_t orig_bank(uint8_t bank, uint16_t at);
extern uint8_t random_byte(void);

void rules_start(void);         /* a new game */
void room_enter(uint8_t x);
void rules_begin(void);         /* after a restart, before the next pass */
void rules_pass(void);
void pass_restart(void);
void set_walk(void);

/* fight.c */
uint8_t hero_die(hero_t *h, uint8_t place);
void hero_hits(uint8_t thrown_at);
void foe_hits(void);
void hurt_front(uint8_t n);
void fight_end(void);
void order_last(uint8_t place);

/* foes.c */
void foe_come(void);
void foe_turn(uint8_t half);
void foe_enter(void);
void dragon_turn(void);
void breath_test(void);
uint8_t shot_seen_cols(void);

/* shots.c */
void shot_new(void);
void shot_turn(uint8_t half);
void trap_test(void);
void trap_marks(void);
void foe_shot(uint16_t look, uint8_t w, uint8_t h, uint8_t steps);

#define TRAPS 24
extern uint8_t traps_gone[TRAPS + 1];
void traps_start(void);

/* magic.c: what the menu does */
extern uint16_t said;           /* the original's address of a text to show, or 0 */
extern uint8_t said_lines;      /* texts that follow one another */
#define TXT_STAFF 0xC79D        /* after TXT_NOT_THEM: the name of the staff */
#define TXT_NOT_THEM 0xCAD6
void menu_swap(uint8_t a, uint8_t b);   /* places, from 0 */
uint8_t mage_ready(void);
uint8_t staff_ready(void);      /* how many spells, 0: said has the reason */
void mage_spell(uint8_t n);     /* from 1 */
void staff_spell(uint8_t n);
#define LIST_MAX 9
uint8_t things_mine(uint8_t *list);
uint8_t things_here(uint8_t *list);
void thing_use(uint8_t i);
void thing_take(uint8_t i);
void thing_give(uint8_t i, uint8_t place);
void thing_drop(uint8_t i);
uint16_t score(uint16_t bonus);
extern uint16_t points;

/* The monsters' lists of every level: pairs of column and kind. The game writes
 * them back when a monster is left behind or dies. */
#define FOES_BYTES 320
extern uint8_t foes[FOES_BYTES];
extern uint16_t foe_at;         /* the pair of the monster that is here */
extern uint16_t foes_here;      /* the list of this room */
void foes_reset(uint8_t lvl);
uint16_t foes_find(uint16_t at);

extern uint8_t restart;         /* the pass is over */
extern uint8_t fight_keys, far_keys, far_wait;
extern uint16_t fight_step, far_step, walk_step, jump_step, foe_step, foe_steps;
extern uint8_t jump_left, foe_wait, launch, foe_walks, hit_sound;
void foes_start(void);
void dragon_start(void);
void last_blast(void);

/* The lists of a room, in bank 4. */
#define B4(a) orig_bank(4, (a))
#define W4(a) (B4(a) | (uint16_t)B4((a) + 1) << 8)

#define NEAR(d, below, from) ((uint8_t)(d) < (below) || (uint8_t)(d) >= (from))

#endif
