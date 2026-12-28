/* What flies, the darts of the traps, and the mark that shows a trap. */
#include "rules.h"


#define MISSILES 0xBEB9         /* 6 bytes: picture, width, height, sound, - */
#define STAFF_LOOK 0xBEC5
#define SPEAR_LOOK 0xBEED
#define AXE_LOOK 0xBF65
#define MARK_LOOK 0xBF05
#define DART_LOOK 0xC125
#define DART_END_LOOK 0xC145
#define SHOT_Y (FLOOR_Y + 8)
#define NO_X 0xF8               /* from here on it is out of the room */
#define TRAPS_AT 0xBDDB
#define MAGE 4
#define KENDER 6

void traps_start(void)
{
    uint8_t i;

    for (i = 0; i <= TRAPS; ++i)
        traps_gone[i] = 0;
}

/* How many of its columns are in the view. */
uint8_t shot_seen_cols(void)
{
    uint8_t d;

    if (shot.x < scroll_x) {
        d = scroll_x - shot.x;
        return d >= shot_w ? 0 : shot_w - d;
    }
    d = shot.x - scroll_x + shot_w;
    if (d <= VIEW_COLS)
        return shot_w;
    d -= VIEW_COLS;
    return d >= shot_w ? 0 : shot_w - d;
}

static void shot_picture(uint16_t t)
{
    shot_look = orig_word(t);
    shot_w = orig(t + 2);
    shot_h = orig(t + 3);
    shot.frame = 0;
}

/* Something that a monster throws. It shows for one pass, before the hero. */
void foe_shot(uint16_t look, uint8_t w, uint8_t h, uint8_t steps)
{
    if (shot_on)
        return;
    shot_on = SHOT_ENDS;
    shot_look = look;
    shot_w = w;
    shot_h = h;
    shot.frame = 0;
    shot.dir = foe.dir;
    shot.x = foe.x + (foe.dir == 1 ? steps : -steps);
    shot.y = SHOT_Y;
    shot_seen = shot_seen_cols();
}

/* Its line depends on the keys that threw it: straight, up or down. */
static void shot_place(void)
{
    shot_seen = 0;
    if (shot.x >= NO_X)
        return;
    shot.y = SHOT_Y;
    if (shot_age >= 2) {
        if (shot_keys & K_UP)
            shot.y -= 8;
        if (shot_keys & K_DOWN)
            shot.y += 8;
        if (shot_age >= 5) {
            if (shot_keys & K_UP)
                shot.y -= 8;
            if (shot_keys & K_DOWN)
                shot.y += 8;
        }
    }
    if (shot_look == AXE_LOOK) {
        shot.y -= 8;
        shot.frame = (shot.frame + 1) & 3;
    }
    shot_seen = shot_seen_cols();
}

/* A spear or an axe lies on the floor where its flight ended. */
static void shot_lands(void)
{
    uint8_t i, who, x;
    thing_t *t = things;

    if (shot_look == SPEAR_LOOK)
        who = 0xE3;
    else if (shot_h == 2)
        who = 0xE8;
    else
        return;
    for (i = 0; t->where != who; ++i, ++t)
        if (i == things_n)
            return;
    things_moved = 1;
    t->where = room;
    t->x = 0;
    x = shot.x;
    shot.x = 0;
    if (x < NO_X) {
        shot.x = x;
        t->x = x - 1;
        if ((uint8_t)(room_w - 4) < t->x) {
            t->x = room_w - 4;
            shot.x = t->x;
        }
    }
    shot_keys = K_DOWN;
    shot_age = 10;
}

/* The end of all when the mage breaks his staff. */
void last_blast(void)
{
    event = level == LAST_LEVEL ? E_WON : E_LOST;
    restart = 1;
}

void shot_new(void)
{
    hero_t *h;
    uint16_t t;
    uint8_t s;

    if (shot_on && shot_on != SHOT_MARK) {
        if (shot_on == SHOT_DART)
            return;
        if (shot_on == SHOT_FLIES && shot_seen) {
            launch = 0;
            return;
        }
        shot_lands();
        shot_on = 0;
    }
    if (!launch)
        return;
    shot_keys = launch;
    shot_age = 0;
    launch = 0;
    shot.x = man.x + man.dir;
    if (room_w < shot.x)
        return;
    shot.dir = man.dir;
    h = &FRONT;
    if (room == LAST_ROOM) {
        if (!thrown)
            thrown = 0xFF;
        if (things[STAFF].where >= 0xE0 && (things[STAFF].where & 15) == order[0]) {
            if (thrown == 0xFF)
                return;
            thrown = 0;
            things[STAFF].where = 0;
            staff = 0;
            shot_picture(STAFF_LOOK);
            shot_on = SHOT_FLIES;
            sound(orig(STAFF_LOOK + 4));
            return;
        }
    }
    t = MISSILES + 6 * h->missile;
    shot_picture(t);
    if (h->no == 1) {
        if (!staff)
            return;
        --staff;
    }
    s = h->spell;
    if (s >= 7) {
        if (s == 12 || s == 13)
            return;
        if (s == 14) {
            if (magius < 5)
                return;
            last_blast();
            return;
        }
        if (!magius)
            return;
        --magius;
    }
    shot_on = SHOT_FLIES;
    sound(orig(t + 4));
}

/* The staff reached the dragon. */
static uint8_t dragon_test(void)
{
    if (room != LAST_ROOM || !dragon || shot.x < 0x44)
        return 0;
    shot_on = SHOT_ENDS;
    if (FRONT.spell == 14) {
        last_blast();
        return 1;
    }
    if (thrown)
        return 0;
    shot_on = 0;
    dragon = 0;
    sound(10);
    show_flash(3);
    pass_restart();
    return 1;
}

static void dart_turn(void)
{
    hero_t *h = &FRONT;

    shot_age += 2;
    if (shot_age == 9) {
        if (NEAR(man.x - shot.x, 5, 0xFD) && ((h->no == MAGE) || !(keys & K_UP))) {
            if (h->health < 100) {
                h->health -= 100;
                hero_die(h, 0);
                return;
            }
            h->health -= 100;
        }
    } else if (shot_age == 13) {
        shot_age = 11;
        sound(0);
        shot_look = DART_END_LOOK;
        shot_on = SHOT_ENDS;
    }
    shot.y = shot_age * 8;
    shot_seen = shot_seen_cols();
}

void shot_turn(uint8_t second)
{
    uint8_t d;

    if (!shot_on)
        return;
    if (shot_on == SHOT_DART) {
        dart_turn();
        return;
    }
    if (shot_on == SHOT_MARK) {
        ++shot_age;
        shot.frame = shot_age & 1 ? 3 : 0;
        shot.y = FLOOR_Y + 16;
        shot_seen = shot_seen_cols();
        return;
    }
    if (!second) {
        ++shot_age;
        if (dragon_test())
            return;
        shot.x += 3 * shot.dir;
        d = shot.x - foe.x;
        if (foe_on && NEAR(d, 6, 0xFE)
            && (foe_type != 6 || ((shot_keys & K_DOWN) && shot_age >= 5))) {
            shot_on = SHOT_ENDS;
            hero_hits(1);
        }
    }
    shot_place();
}

/* --- traps --------------------------------------------------------------- */

/* The column of trap i when it is in this room and still works, or 0.
 *
 * WORKAROUND(z88dk): the plain form keeps the address of the pair for the second
 * read. zsdcc loses what is in HL when it loads the address of `room` for the
 * compare, so nothing may be in it then. */
static uint8_t trap_here(uint8_t i)
{
    if (traps_gone[i] || orig(TRAPS_AT + 2 * i) != room)
        return 0;
    return orig(TRAPS_AT + 1 + 2 * i);
}

void trap_test(void)
{
    uint8_t i, x = 0;

    for (i = 0; i < TRAPS; ++i) {
        x = trap_here(i);
        if (!x)
            continue;
        if (man.dir == 1) {
            if ((uint8_t)(man.x + 2) == x || (uint8_t)(man.x + 3) == x)
                break;
        } else if (man.x == x || (uint8_t)(man.x + 1) == x)
            break;
    }
    if (i == TRAPS || jump || (shot_on && shot_on != SHOT_MARK))
        return;
    traps_gone[i] = 1;
    shot.x = x - 1;
    if (order[0] == KENDER) {
        show_text(TXT_TRAP);
        pass_restart();
        return;
    }
    shot_look = DART_LOOK;
    shot_w = 4;
    shot_h = 1;
    shot.frame = 0;
    shot.dir = 0;
    shot_age = 1;
    shot_on = SHOT_DART;
    sound(4);
}

/* The spell that shows traps: a mark on the first one in front of him. */
void trap_marks(void)
{
    uint8_t i, x, a, b;

    if (shot_on && shot_on != SHOT_MARK)
        return;
    if (FRONT.spell == 2) {
        /* from a on, and before b */
        a = man.x;
        b = a + 20;
        if (man.dir != 1) {
            b = a;
            a = b > 20 ? b - 20 : 0;
        }
        for (i = 0; i < TRAPS; ++i) {
            x = trap_here(i);
            if (!x || x < a || x >= b)
                continue;
            if (shot_on && shot.x == x)
                return;
            shot_on = SHOT_MARK;
            shot_look = MARK_LOOK;
            shot_w = 2;
            shot_h = 1;
            shot.x = x;
            shot.frame = 0;
            shot.dir = 0;
            shot_age = 0;
            return;
        }
    }
    shot_on = 0;
}
