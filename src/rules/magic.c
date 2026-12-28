/* What the menu does: spells, and the things that the heroes carry. */
#include "rules.h"

#define THING_AT 0xC647         /* 6 bytes: name, picture, width, height */
#define MAGE_NO 4
#define TXT_NO_MAGE   0xCA7B
#define TXT_NO_CHARGE 0xCAAD
#define TXT_TOO_FEW   0xCAF8
#define TXT_BURNS     0xB675
#define TXT_FULL      0xCBF4
#define TXT_WAND      0xC8B2
#define TXT_HEALS     0xC8C5
#define TXT_STRONG    0xC8DC
#define TXT_BREATH    0xC8EE
#define TXT_ARMOUR    0xC901

static void say(uint16_t text, uint8_t lines)
{
    said = text;
    said_lines = lines;
}

static uint8_t in_front(uint8_t no)
{
    uint8_t i;

    for (i = 0; i < 4; ++i)
        if (order[i] == no)
            return 1;
    return 0;
}

void menu_swap(uint8_t a, uint8_t b)
{
    uint8_t n = order[a], m = order[b];

    if ((heroes[n - 1].no & 0xF0) || (heroes[m - 1].no & 0xF0))
        return;
    order[a] = m;
    order[b] = n;
    show_order();
    fight_end();
}

/* --- the mage ------------------------------------------------------------ */

uint8_t mage_ready(void)
{
    if (heroes[MAGE_NO - 1].no != MAGE_NO || !in_front(MAGE_NO)) {
        say(TXT_NO_MAGE, 3);
        return 0;
    }
    if (!magius) {
        say(TXT_NO_CHARGE, 2);
        return 0;
    }
    return 1;
}

void mage_spell(uint8_t n)
{
    uint8_t s = n + 6, i, clear, a;
    hero_t *h = &heroes[MAGE_NO - 1];

    h->spell = s;
    h->spell_left = 0;
    if (s == 12 || s == 13) {
        clear = s == 12 ? 0xBF : 0x7F;
        --magius;
        for (i = 0; i < things_n; ++i)
            if (things[i].where == room) {
                a = things[i].what & clear;
                if (a != things[i].what)
                    things[i].what = a & 0x3F;
            }
        return;
    }
    if (s < 8 || s >= 11)
        return;
    --magius;
    held = s == 10 ? 0x43 : 3;
}

/* --- the blue staff ------------------------------------------------------ */

/* The cleric has all of its spells, and the others the first four. */
uint8_t staff_ready(void)
{
    uint8_t w = things[STAFF].where, no = w & 15;

    if (w >= 0xE0 && heroes[no - 1].no == no && in_front(no))
        return no == 1 ? 9 : 4;
    say(TXT_NOT_THEM, 2);
    return 0;
}

static uint8_t staff_pays(uint8_t n)
{
    if (staff < n) {
        staff = 0;
        say(TXT_TOO_FEW, 3);
        return 0;
    }
    staff -= n;
    return 1;
}

static void heal(hero_t *h, uint8_t n)
{
    h->health += n;
    if (h->health >= h->health_most)
        h->health = h->health_most;
}

static void staff_lasts(hero_t *h, uint8_t spell, uint8_t left, uint8_t cost)
{
    if (!staff_pays(cost))
        return;
    h->spell = spell;
    h->spell_left = left;
}

/* A dead hero who lies here lives again, at the head of the order. */
static void staff_raises(void)
{
    uint8_t n, i, x;
    hero_t *h;

    if (!staff_pays(5))
        return;
    for (n = 1; n <= HEROES; ++n) {
        x = BODY(n).x;
        if (BODY(n).where == room && (uint8_t)(man.x + 2) >= x
            && (uint8_t)(man.x + 1) < (uint8_t)(x + 2))
            break;
    }
    if (n > HEROES)
        return;
    BODY(n).where = 0;
    h = &heroes[n - 1];
    h->no &= ~H_DEAD;
    h->health = h->health_most >> 2;
    for (i = 0; order[i] != h->no; ++i)
        ;
    for (; i; --i)
        order[i] = order[i - 1];
    order[0] = h->no;
    show_order();
    set_walk();
}

void staff_spell(uint8_t n)
{
    hero_t *h = &FRONT;
    uint8_t a;

    h->spell = 0;
    switch (n) {
    case 1:
        a = (random_byte() & 0x3F) + 10;
        if (staff_pays(1))
            heal(h, a);
        break;
    case 2:
        staff_lasts(h, 2, 250, 2);
        break;
    case 3:
        do
            a = random_byte();
        while (a < 50);
        if (staff_pays(5))
            heal(h, a);
        break;
    case 4:
        staff_lasts(h, 6, 150, 10);
        break;
    case 5:
        staff_lasts(h, 1, 255, 1);
        break;
    case 6:
        staff_pays(2);          /* with too few charges it still holds */
        held = 0x83;
        break;
    case 7:
        staff_lasts(h, 4, 150, 2);
        break;
    case 8:
        staff_lasts(h, 5, 80, 3);
        break;
    default:
        staff_raises();
    }
}

/* --- the things ---------------------------------------------------------- */

/* What the front hero carries: places in things[]. A quiver that he used is still
 * there and is not counted, so there can be one more than LIST_MAX. */
uint8_t things_mine(uint8_t *list)
{
    uint8_t i, n = 0, who = 0xF0 + FRONT.no;

    for (i = 0; i < things_n && n <= LIST_MAX; ++i)
        if (things[i].where == who)
            list[n++] = i;
    return n;
}

/* What lies at the hero's feet. */
uint8_t things_here(uint8_t *list)
{
    uint8_t i, n = 0, x;
    uint16_t t;

    for (i = 0; i < things_n && n < LIST_MAX; ++i) {
        if (things[i].where != room)
            continue;
        t = THING_AT + 6 * (things[i].what & 0x3F);
        x = things[i].x;
        if ((uint8_t)(man.x + 2) < x || (uint8_t)(man.x + 1) >= (uint8_t)(x + orig(t + 4)))
            continue;
        if (orig_word(t))
            list[n++] = i;
    }
    return n;
}

static void burns(void)
{
    hero_t *h = &FRONT;

    if (h->health < 50)
        h->health = 1;
    else
        h->health -= 50;
    say(TXT_BURNS, 2);
}

/* The blue staff burns those who may not have it. */
static uint8_t burns_him(thing_t *t, uint8_t no)
{
    if ((t->what & 0x3F) != 1 || no < 4 || no == 7)
        return 0;
    burns();
    return 1;
}

void thing_take(uint8_t i)
{
    hero_t *h = &FRONT;
    thing_t *t = &things[i];
    uint8_t what = t->what & 0x3F;

    if (h->things == LIST_MAX) {
        say(TXT_FULL, 3);
        return;
    }
    if (what == 2) {
        burns();
        return;
    }
    if (what == 0x37) {
        event = E_DISKS;
        restart = 1;
        return;
    }
    if (burns_him(t, h->no))
        return;
    ++h->things;
    t->where = 0xF0 + h->no;
    t->row = 0;
}

void thing_give(uint8_t i, uint8_t place)
{
    hero_t *to = &heroes[order[place] - 1];
    thing_t *t = &things[i];

    if (!place)
        return;
    if (to->things == LIST_MAX) {
        say(TXT_FULL, 3);
        return;
    }
    if ((to->no & 0xF0) || burns_him(t, to->no))
        return;
    t->where = 0xF0 + to->no;
    ++to->things;
    --FRONT.things;
}

void thing_drop(uint8_t i)
{
    things[i].where = room;
    things[i].x = man.x + 1;
    --FRONT.things;
}

void thing_use(uint8_t i)
{
    hero_t *h = &FRONT;
    thing_t *t = &things[i];
    uint8_t what = t->what &= 0x3F, n = 0;

    /* a weapon to throw, or shots for one */
    if (h->no == 3 && what == 9) {
        t->where = 0xE3;
        n = 1;
    } else if (h->no == 8 && what == 11) {
        t->where = 0xE8;
        n = 1;
    } else if (h->no == 6 && what == 16)
        n = 20;
    else if ((h->no == 5 || h->no == 7) && (what == 14 || what == 15))
        n = what == 14 ? 12 : 20;
    if (n) {
        h->shots = n;
        --h->things;            /* the original leaves the quiver in the list */
        return;
    }
    if (what < 0x2D)
        return;
    if (what == 0x36 || what < 0x2F) {
        if (h->no != MAGE_NO)
            return;
        magius += 10;
        say(TXT_WAND, 1);
    } else if (what == 0x2F || what == 0x32) {
        do
            n = random_byte();
        while (n >= 180);
        n += 20;
        if (what != 0x2F)
            n <<= 1;
        heal(h, n);
        say(TXT_HEALS, 1);
    } else if (what == 0x30) {
        h->spell = h->spell_left = 0xFF;
        h->plus += 6;
        say(TXT_STRONG, 1);
    } else if (what == 0x31) {
        h->spell = 6;
        h->spell_left = 0xFF;
        say(TXT_BREATH, 1);
    } else {
        --h->armour;
        if (what != 0x34) {
            h->armour -= 2;
            if (what != 0x35) {
                ++h->armour;
                h->spell = 0xFE;
                h->spell_left = 0xFF;
            }
        }
        say(TXT_ARMOUR, 1);
    }
    t->where = 0;
    --h->things;
}

/* The points at the end: the monsters by their types. The original also goes
 * through the things of the living, and by a fault none of them counts. */
uint16_t score(uint16_t bonus)
{
    uint8_t t, k;
    uint16_t v;

    for (t = 1; t < 12; ++t) {
        v = orig_word(0xB9B6 + 2 * (t - 1));
        for (k = kills[t]; k; --k)
            bonus += v;
    }
    return bonus;
}
