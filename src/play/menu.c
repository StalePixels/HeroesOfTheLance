/* The menu: any key of the row SPACE to B opens it. */
#include <stdint.h>
#include "game/game.h"
#include "rules/rules.h"
#include "view.h"

#define TXT_MENU  0xC942        /* a heading, then lines. A 0 ends each list */
#define TXT_MAGE  0xCA06
#define TXT_STAFF_SPELLS 0xCB3C
#define TXT_EXIT  0xC9AF
#define TXT_USE   0xCBE0
#define TXT_TAKE  0xCBE5
#define TXT_GIVE  0xCC20
#define TXT_DROP  0xCC26
#define TXT_NUMBERS 0xC9BB
#define TXT_SAVED  0xDAF9
#define TXT_LOADED 0xDB08
#define TXT_BAD    0xDB17
#define TXT_SCALE 0xCC2E
#define TXT_DEAD  0xCB2A
#define THING_AT  0xC647
#define REPEAT 9                /* fiftieths between two steps of the cursor */

static uint8_t lines;           /* how many can be chosen */
static uint16_t line_text[13];

static uint16_t line_at(uint8_t n)
{
    n += 2;                     /* the third line of the screen is the first */
    return 0x4009 + ((uint16_t)(n & 0x18) << 8) + ((uint16_t)(n & 7) << 5);
}

static void line_show(uint8_t n, uint8_t ink)
{
    text_at(line_text[n], line_at(n), ink);
}

static void line_add(uint16_t text)
{
    line_text[lines] = text;
    line_show(lines++, C_BLUE);
}

static uint16_t text_after(uint16_t t)
{
    while (orig(t++) != 0xFF)
        ;
    return t;
}

/* The heading, and the lines after it up to a 0, or `most` of them. */
static void list_open(uint16_t text, uint8_t most)
{
    paper();
    lines = 0;
    text = text_at(text, 0x4029, C_DARK_GREEN);
    while (orig(text) && lines < most) {
        line_add(text);
        text = text_after(text);
    }
}

/* Returns the line that the player takes, from 0. */
static uint8_t choose(void)
{
    uint8_t at = 0, k, was;

    line_show(0, C_RED);
    while (keys_now() & K_FIRE)
        wait_frame();
    for (;;) {
        k = keys_now();
        if (k & K_FIRE)
            break;
        was = at;
        if (k & K_UP)
            at = at ? at - 1 : lines - 1;
        else if (k & K_DOWN)
            at = at + 1 == lines ? 0 : at + 1;
        if (at == was) {
            wait_frame();
            continue;
        }
        line_show(was, C_BLUE);
        line_show(at, C_RED);
        wait_steps(REPEAT);
    }
    while (keys_now() & K_FIRE)
        wait_frame();
    return at;
}

static uint8_t chosen;

/* Returns 0 for the line `none`, which goes back. */
static uint8_t choose_line(uint8_t none)
{
    chosen = choose();
    return chosen != none;
}

static void tell(void)
{
    static const uint16_t where[3] = { 0x4069, 0x40A9, 0x40E9 };
    uint8_t i;
    uint16_t t = said;

    if (!t)
        return;
    paper();
    for (i = 0; i < said_lines; ++i)
        t = text_at(t, where[i], C_DARK_GREEN);
    if (t == TXT_NOT_THEM || said == TXT_NOT_THEM)
        text_at(TXT_STAFF, 0x40E9, C_DARK_GREEN);
    said = 0;
    wait_fire();
}

/* --- the page of a hero, and the cursor on the faces ----------------------- */

/* 0 to 20, as ten boxes. The codes are pictures in the original's letters. */
static void meter(uint8_t n, uint16_t where)
{
    static uint8_t t[11];
    uint8_t i;

    if (n > 20)
        n = 20;
    n >>= 1;
    for (i = 0; i < 10; ++i)
        t[i] = i < n ? 0x5D : i == 0 ? 0x5B : i == 9 ? 0x5C : 0x5E;
    t[10] = 0xFF;
    text_back = C_PAPER;
    text_chars(t, where, C_RED);
    text_back = ON_PAPER;
}

static uint16_t line_from(uint8_t row, uint8_t col)
{
    return 0x4000 + ((uint16_t)(row & 0x18) << 8) + ((uint16_t)(row & 7) << 5) + col;
}

static void hero_page(uint8_t place)
{
    hero_t *h = &heroes[order[place] - 1];
    uint8_t i, live = !(h->no & 0xF0);

    box(48, 8, 160, 8, C_PAPER);
    text_at(live ? h->name : TXT_DEAD, 0x402A, live ? C_DARK_GREEN : C_BLUE);
    for (i = 0; i < 6; ++i)
        meter(live ? h->ability[i] : 0, line_from(3 + i, 18));
    meter(live ? (uint8_t)((h->health * 20) / h->health_most) : 0, line_from(10, 18));
}

static uint8_t face_move(uint8_t at, uint8_t k)
{
    if (k & (K_UP | K_DOWN))
        at ^= 4;
    if (k & K_LEFT)
        at = (at & 4) | ((at - 1) & 3);
    if (k & K_RIGHT)
        at = (at & 4) | ((at + 1) & 3);
    return at;
}

/* Returns the place of the face that the player takes. page: show his numbers. */
static uint8_t choose_face(uint8_t at, uint8_t page, uint8_t keep)
{
    uint8_t k, was;

    face(at, 2);
    if (page)
        hero_page(at);
    while (keys_now() & K_FIRE)
        wait_frame();
    while (!((k = keys_now()) & K_FIRE)) {
        was = at;
        at = face_move(at, k);
        if (was == at) {
            wait_frame();
            continue;
        }
        face(was, was == keep ? 0 : 1);
        face(at, 2);
        if (page)
            hero_page(at);
        wait_steps(REPEAT);
    }
    return at;
}

static void change_order(void)
{
    uint16_t t = TXT_NUMBERS + 1;
    uint8_t row = 3, a, b;

    paper();
    text_at(TXT_SCALE, 0x4052, C_BLUE);
    for (; orig(t); t = text_after(t), ++row)
        text_at(t, line_from(row, 7), C_BLUE);
    a = choose_face(0, 1, 0xFF);
    face(a, 0);
    b = choose_face(0, 1, a);
    face(a, 1);
    face(b, 1);
    ask(M_SWAP, a, b);
}

/* --- spells and things ----------------------------------------------------- */

static void mage_list(void)
{
    uint8_t n;

    if (ask(M_MAGE, 0, 0)) {
        list_open(TXT_MAGE, 9);
        n = choose();
        if (n != 8) {
            ask(M_MAGE_SPELL, n + 1, 0);
            if (n == 5 || n == 6)
                things_moved = 1;
        }
    }
    tell();
}

static void staff_list(void)
{
    uint8_t n = ask(M_STAFF, 0, 0);

    if (n) {
        list_open(TXT_STAFF_SPELLS, n);
        line_add(TXT_EXIT);
        if (choose_line(n))
            ask(M_STAFF_SPELL, chosen + 1, 0);
    }
    tell();
}

static void thing_list(uint8_t what)
{
    static const uint16_t heads[4] = { TXT_USE, TXT_TAKE, TXT_GIVE, TXT_DROP };
    uint8_t n, i;

    n = ask(what == 1 ? M_HERE : M_MINE, 0, 0);
    list_open(heads[what], 0);
    for (i = 0; i < n; ++i)
        line_add(orig_word(THING_AT + 6 * (things[menu_list[i]].what & 0x3F)));
    line_add(TXT_EXIT);
    if (!choose_line(n))
        return;
    i = menu_list[chosen];
    if (what == 0)
        ask(M_USE, i, 0);
    else if (what == 1)
        ask(M_TAKE, i, 0);
    else if (what == 2) {
        n = choose_face(0, 0, 0xFF);
        face(n, 1);
        ask(M_GIVE, i, n);
    } else
        ask(M_DROP, i, 0);
    things_moved = 1;
    tell();
}

/* Save and restore. The original has neither in the dragon's level. */
static void card(uint8_t load)
{
    if (level == LAST_LEVEL)
        return;
    if (load)
        bank_call(game_load, BANK_FRONT);
    else
        bank_call(game_save, BANK_FRONT);
    paper();
    text_at(file_result ? TXT_BAD : load ? TXT_LOADED : TXT_SAVED, 0x4069, C_DARK_GREEN);
    wait_fire();
    if (load && !file_result)
        bank_call(far_loaded, BANK_RULES);
}

void *menu_run(void)
{
    uint8_t n;

    said = 0;
    do {
        list_open(TXT_MENU, 10);
        n = choose();
        switch (n) {
        case 0: change_order(); break;
        case 1: mage_list(); break;
        case 2: staff_list(); break;
        case 7: card(0); break;
        case 8: card(1); break;
        case 9: break;
        default: thing_list(n - 3);
        }
    } while (n != 9 && !restart);
    if (things_moved)
        view_things();
    else
        view_all();
    return 0;
}
