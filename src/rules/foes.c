/* The monsters and the dragon. */
#include "rules.h"

uint16_t foe_at, foes_here, foe_step, foe_steps;
uint8_t foe_wait, foe_walks, hit_sound;
uint8_t thrown, dead_time;
static uint16_t breath_step, dragon_step;

#define LEVEL_AT  0xBE9B        /* the monsters of a level, at its start */
#define KINDS_AT  0xBE7F        /* their figures and types */
#define HEALTH_AT 0xBE2C
#define SPIDER_STEPS 0x98E9
#define DRAGON_STEPS 0x7912
#define BREATH_STEPS 0x7922

/* --- the lists ----------------------------------------------------------- */

static uint16_t foes_from[LAST_LEVEL + 1];      /* where each list is in foes[] */

static uint16_t level_list(uint8_t lvl)
{
    return orig_word(LEVEL_AT + 4 * lvl);
}

/* The level's monsters as they were at the start of the game. */
void foes_reset(uint8_t lvl)
{
    uint16_t from = orig_word(LEVEL_AT + 2 + 4 * lvl), to = foes_from[lvl];
    uint8_t b;

    while ((b = B4(from++)) != 0xFF)
        foes[to++] = b;
}

/* From an address of the original to a place in foes[]. */
uint16_t foes_find(uint16_t at)
{
    uint8_t l, best = 1;
    uint16_t a = 0, b;

    for (l = 1; l <= LAST_LEVEL; ++l) {
        b = level_list(l);
        if (b <= at && b >= a) {
            a = b;
            best = l;
        }
    }
    return foes_from[best] + at - a;
}

void foes_start(void)
{
    uint8_t l, b;
    uint16_t n = 0, from;

    for (l = 1; l <= LAST_LEVEL; ++l) {
        foes_from[l] = n;
        from = orig_word(LEVEL_AT + 2 + 4 * l);
        do {
            b = B4(from++);
            if (b != 0xFF)
                foes[n++] = b;
        } while (b != 0xFF);
    }
}

/* --- one comes ----------------------------------------------------------- */

static void foe_make(uint16_t at)
{
    uint8_t k = foes[at + 1] & 15;
    uint16_t t = KINDS_AT + 4 * level;
    uint16_t look = orig_word(orig_word(t) + 2 * (k - 1));

    foe_at = at;
    foe.x = foes[at];
    foe.y = FLOOR_Y;
    foe.frame = 3;
    foe_kind = (uint8_t)((look - 0xC000) / 0x480);
    foe_type = orig(orig_word(t + 2) + k - 1);
    foe_health = orig(HEALTH_AT + foe_type);
    foe_cloud = foe_web = 0;
    foe_on = 0xFF;
}

/* A monster at the edge of the view comes in. One that is left behind goes
 * back to the list. */
void foe_come(void)
{
    uint16_t p;
    uint8_t a;

    if (foe_on) {
        a = scroll_x - 5;
        if ((scroll_x < 5 || a < foe.x) && (uint8_t)(scroll_x + 32) >= foe.x)
            return;
        foes[foe_at] = foe.x;
        foe_on = 0;
    }
    foe.dir = 1;
    for (p = foes_here; (a = foes[p]) != 0; p += 2) {
        if (a == 0xFF)
            continue;
        if (a == (uint8_t)(scroll_x + 32))
            foe.dir = -1;
        else if (a != (uint8_t)(scroll_x - 4))
            continue;
        foe_make(p);
        return;
    }
}

/* The first one in view when the hero enters a room. */
void foe_enter(void)
{
    uint16_t p;
    uint8_t a, d;

    foe.dir = 1;
    foe_on = 0;
    for (p = foes_here; (a = foes[p]) != 0; p += 2) {
        if (a == 0xFF || a >= (uint8_t)(scroll_x + 32) || a < (uint8_t)(scroll_x - 4))
            continue;
        foe.x = a;
        d = a - man.x;
        if (a >= man.x)
            foe.dir = -1;
        if (!NEAR(d, 5, 0xFC))
            foe_make(p);
        return;
    }
}

/* --- its turn ------------------------------------------------------------ */

static uint8_t foe_next_frame(void)
{
    uint8_t a;

    if (foe_type == 5) {
        a = orig(foe_walks + SPIDER_STEPS);
        if (a == 0xFF) {
            foe_walks = 0;
            a = orig(SPIDER_STEPS);
        }
        ++foe_walks;
        foe.frame = a;
        return a;
    }
    ++foe.frame;
    if ((foe.frame & 15) >= 6)
        foe.frame &= 0xF0;
    if ((foe.frame & 15) >= 4 && foe_type == 6)
        foe.frame &= 0xF0;
    return foe.frame & 15;
}

static uint8_t foe_wall(uint8_t x)
{
    uint16_t p = W4(orig_word(0x73A7 + 2 * room) + 9);
    uint8_t a;

    while ((a = B4(p++)) != 0)
        if (a == x)
            return 1;
    return 0;
}

static void foe_to(uint8_t x)
{
    if (!foe_wall(x)) {
        foe.x = x;
        foe_next_frame();
    } else if (foe_type != 1)
        foe.dir = -foe.dir;
}

static void foe_fights(void)
{
    uint8_t a = orig(foe_step), d;

    if (a == 0xFF) {
        foe_step = foe_steps;
        a = orig(foe_step);
    }
    ++foe_step;
    if (a & 0x80) {
        d = foe.x - man.x;
        if (foe_type == 5 || foe_type == 6 || foe_type == 8 || foe_type == 9) {
            if (!NEAR(d, 2, 0xFF))
                foe.x += foe.dir;
        } else if (!NEAR(d, 3, 0xFE))
            foe.x += foe.dir;
    }
    if ((a & 0x40) && NEAR(foe.x - man.x, 3, 0xFE)) {
        hit_sound = 2;
        foe_hits();
        if (restart)
            return;
        sound(hit_sound);
    }
    foe.frame = a & 15;
}

/* A winged one keeps its distance and casts a spell. */
static void foe_casts(void)
{
    uint8_t d, now = 0;

    if (foe_wait) {
        if (foe_wait != 1) {
            --foe_wait;
            return;
        }
        ++foe.frame;
        if (foe.frame < 9)
            return;
        if (foe.frame == 9) {
            foe.frame = 6;
            foe_shot(0xBF35, 2, 1, foe.dir == -1 ? 3 : 5);
            foe_hits();
            if (restart)
                return;
            sound(9);
            if (FRONT.no == 4 && magius < 98)
                magius += 2;
            if (things[STAFF].where >= 0xE0 && (things[STAFF].where & 15) == order[0] && staff < 198)
                staff += 2;
        }
        foe_wait = 0;
    }
    d = foe.x - man.x;
    if (d == 0xF9 || d == 8)
        now = 1;
    else if (d < 0xF9 && d > 8) {
        if (random_byte() & 7) {
            foe_to(foe.x + foe.dir);
            return;
        }
        now = 1;
    }
    if (!now) {
        foe_to(foe.x - foe.dir);
        return;
    }
    foe_wait = 4;
    foe.frame = 6;
}

static void foe_spits(void)
{
    uint8_t d;

    if (foe_wait) {
        if (foe_wait != 1) {
            --foe_wait;
            foe_to(foe.x - foe.dir);
            return;
        }
        foe_wait = 0;
    }
    d = foe.x - man.x;
    if (d < 0xFB && d > 6) {
        foe_to(foe.x + foe.dir);
        return;
    }
    if (d != 0xFB && d != 6) {
        foe_to(foe.x - foe.dir);
        return;
    }
    foe_wait = 6;
    foe.frame = 6;
    if (FRONT.spell != 6) {
        foe_hits();
        if (restart)
            return;
    }
    sound(8);
    foe_shot(0xC105, 4, 1, 4);
}

void foe_turn(uint8_t second)
{
    uint8_t a;

    if (!foe_on)
        return;
    if (foe_on == 0x80) {
        a = foe_next_frame();
        if (a)
            sound(10);
        if (a == 2)
            foe_on = 0;
        return;
    }
    if (second || (foe.frame & FOE_HELD))
        return;
    if (foe_type != 7 && fight) {
        foe_fights();
        return;
    }
    if (foe.x == (uint8_t)(room_w - 4) || !foe.x)
        foe.dir = -foe.dir;
    if (foe_type == 1) {
        foe_casts();
        return;
    }
    if (foe_type == 7) {
        foe_spits();
        return;
    }
    if ((foe_type == 4 || foe_type == 5 || foe_type == 8 || foe_type == 9) && random_byte() < 0x20)
        foe.dir = -foe.dir;
    foe_to(foe.x + foe.dir);
}

/* --- the dragon ---------------------------------------------------------- */

void dragon_turn(void)
{
    uint8_t a;

    if (!dragon) {
        if (++dead_time == 100) {
            sound(5);
            event = E_WON;
            restart = 1;
        }
        return;
    }
    dead_time = 0;
    if (scroll_x < 0x23)
        return;
    foe.dir = 1;
    if (orig(dragon_step) & 0x80) {
        foe.x = 0x42;
        breath_step = BREATH_STEPS;
        breath = 1;
        sound(8);
    }
    if (breath) {
        if (man.x < foe.x) {
            foe.x -= 2 * foe.dir;
            a = orig(++breath_step);
            if (a == 0xFF) {
                breath_step = BREATH_STEPS + 1;
                a = orig(breath_step);
            }
            if (a & 0x80)
                foe.dir = -1;
            foe.frame = a & 7;
        } else {
            breath = 0;
            if (FRONT.spell != 6) {
                hurt_front(100);
                if (restart)
                    return;
            }
        }
    }
    a = orig(++dragon_step);
    if (a == 0xFF) {
        dragon_step = DRAGON_STEPS;
        a = orig(dragon_step);
    }
    dragon_frame = a & 7;
}

/* The breath ends when the view leaves the dragon. */
void breath_test(void)
{
    if (room == LAST_ROOM && scroll_x < 0x24)
        breath = 0;
}

void dragon_start(void)
{
    dragon = thrown = 10;
    dragon_step = orig_word(0x7910);
    breath = dead_time = 0;
}
