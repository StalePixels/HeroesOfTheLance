/* The whole program: the pages, and what lives in main memory. */
#ifndef GAME_H
#define GAME_H

#include <stdint.h>
#include <arch/zxn.h>
#include "mem/mem.h"
#include "spooge.h"
#include "game/art.h"

/* --- 8K pages above the program's banks ------------------------------------
 * 32, 33 bank rules; 34, 35 bank play; 36, 37 bank front; 38, 39 bank music */
#define PAGE_MAIN   48          /* the original's 0x6000 to 0xDFFF */
#define PAGE_P1     52          /* and its 16K banks */
#define PAGE_P3     54
#define PAGE_P4     56
#define PAGE_P6     58
#define PAGE_P7     60
#define PAGE_INTRO  62          /* the intro's 0x6000 to 0xBFFF */
#define PAGE_INTRO1 66
#define PAGE_INTRO3 68
#define PAGE_INDEX  44          /* the index of our pictures, and the palettes */
#define PAGE_TEMP   45
#define PAGE_ART    96          /* our pictures, ART_PAGES */
#define PAGE_ROOM   160         /* the room, 26 pages: 104 rows of 2048 pixels */
#define PAGE_PORTRAIT 186       /* 4 pages */
#define PAGE_L2     18

#define BANK_RULES 32
#define BANK_PLAY  34
#define BANK_FRONT 36
#define BANK_SOUND 38          /* bank music */

/* Code in banks works through MMU2 (0x4000) and MMU3 (0x6000). File calls need
 * the pages that a NEX starts with there: files_on() before them. */
#define IN2 ((uint8_t *)0x4000)
#define IN3 ((uint8_t *)0x6000)
#define MAP2(p) ZXN_NEXTREGA(0x52, (p))
#define MAP3(p) ZXN_NEXTREGA(0x53, (p))
void files_on(void);

/* A record of the index. page: 0 for no picture, else 1 more than its place. */
typedef struct {
    uint8_t page;
    uint16_t off;
    uint8_t w;                  /* bytes of the original, 8 pixels each */
    uint8_t h;
    uint8_t holes;              /* has transparent pixels */
} art_t;
extern art_t art;
uint8_t art_get(uint16_t n);    /* fills art. 0: no picture */
#define ART_PAGE ((uint8_t)(PAGE_ART - 1 + art.page))

/* The original's memory. orig, orig_word and orig_bank are in rules.h. */
uint8_t intro_byte(uint16_t at);

/* --- time and keys --------------------------------------------------------- */
extern volatile uint8_t ticks;          /* 1/300 s: 6 a frame at 50 Hz, 5 at 60 */
extern volatile uint8_t frames;
extern uint8_t fast_video;              /* 60 Hz */
void wait_frame(void);
void wait_steps(uint16_t n);            /* fiftieths of a second */
uint8_t keys_now(void);                 /* K_* */
uint8_t menu_key(void);                 /* the row SPACE to B */
uint8_t any_key(void);
void wait_fire(void);                   /* until it is up, then down */

/* --- calls into the banks -------------------------------------------------- */
void bank_call(void *(*fn)(void), uint8_t page);
void bank_call_n(void *(*fn)(void *), uint16_t n, uint8_t page);

/* bank front */
void *load_all(void);
extern orig_read_t disk_request;
void *intro_run(void);
void *ending_run(void *event);
void *game_save(void);
void *game_load(void);
extern uint8_t file_result;

/* bank play */
void *play_start(void);
void *view_room(void);
void *view_step(void *steps);
void *view_things(void);
void *paper_page(void);
void *panel_draw(void);
void *panel_turn(void);
void *menu_run(void);
void *text_box(void *text);
void *fall_step(void);
void *face_dead(void *place);
void *flash_view(void *times);

/* bank rules */
void *far_start(void);
void *far_begin(void);
void *far_pass(void);
void *far_loaded(void);
void *far_menu(void *op);
/* What the menu asks of the rules. menu_a and menu_b are the arguments, and
 * menu_list the places in things[] that a list has. */
#define M_SWAP  0
#define M_MAGE  1               /* may he cast? */
#define M_STAFF 2               /* how many spells of the staff */
#define M_MAGE_SPELL 3
#define M_STAFF_SPELL 4
#define M_MINE  5
#define M_HERE  6
#define M_USE   7
#define M_TAKE  8
#define M_GIVE  9
#define M_DROP  10
extern uint8_t menu_a, menu_b, menu_list[10];
uint8_t ask(uint8_t op, uint8_t a, uint8_t b);
void *far_score(void *bonus);

/* bank music */
void *sound_reset(void);
void *sound_effect(void *n);
void *tune_start(void);
void *sound_tick(void);
extern uint8_t sound_on;

#endif
