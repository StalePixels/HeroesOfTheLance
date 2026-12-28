/* The pass, the hero's moves, the exits and the falls. */
#include <string.h>
#include "rules.h"

uint8_t fight_keys, far_keys, far_wait, jump_left, launch;
uint16_t fight_step, far_step, walk_step, jump_step;
static uint8_t scroll_way, fell_at;
static uint16_t falls_at, exits_at;

#define FOLLOW_RIGHT 0x0F       /* columns of the view: from here on the room scrolls */
#define FOLLOW_LEFT  0x0B
#define EDGE_RIGHT   0x1C
#define EDGE_LEFT    2
#define DRAGON_STOP  0x40       /* no further while the dragon lives */
#define JUMP_LINES   7
#define JUMP_LIST    0xBBDF
#define SHOOT_LIST   0xBBED
#define MAGE  4

void sound(uint8_t n)
{
    if (sounds_n < sizeof sounds)
        sounds[sounds_n++] = n;
}

void pass_restart(void)
{
    restart = 1;
    if (event != E_LOST)
        event = E_RESTART;
}

/* The figures for a walk, and the walk from its start. */
void set_walk(void)
{
    hero_t *h = &FRONT;

    if (h->no & (H_LOST | H_DEAD)) {
        restart = 1;            /* the dead are last, so nobody is left */
        event = E_LOST;
        return;
    }
    man_set = SET_WALK;
    walk_step = h->walk;
    if (h->no == 1 || h->no == MAGE)
        h->shots = 0xFF;        /* these two have no end of shots */
}

void fight_end(void)
{
    fight = 0;
    fight_keys = 0;
    set_walk();
}

/* The hero at this place goes to the end of the order. */
void order_last(uint8_t place)
{
    uint8_t n = order[place];

    for (; place < HEROES - 1; ++place)
        order[place] = order[place + 1];
    order[HEROES - 1] = n;
    show_order();
}

/* --- the room ------------------------------------------------------------ */

void room_enter(uint8_t x)
{
    uint16_t r = orig_word(0x73A7 + 2 * room);

    man.x = x;
    room_w = B4(r);
    falls_at = W4(r + 3);
    exits_at = W4(r + 5);
    foes_here = foes_find(W4(r + 7));
    foe_walks = 0;
    compass = B4(r + 11);
    scroll_x = 0;
    if (x >= 16) {
        if ((uint8_t)(room_w - x) < 16)
            scroll_x = room_w - VIEW_COLS;
        else
            scroll_x = x - 16;
    }
    man.y = FLOOR_Y;
    man.frame = 0;
    foe_enter();
    shot_on = 0;
    event = E_ROOM;
    restart = 1;
}

/* What the dead heroes have stays where they fell, and nothing raises them. */
static void leave_dead(void)
{
    uint8_t i, k, who;
    hero_t *h;

    for (i = 0; i < HEROES; ++i) {
        h = &heroes[i];
        if (!(h->no & H_DEAD))
            continue;
        h->no = (h->no & 0x3F) | H_LOST;
        who = i + 1;
        for (k = 0; order[k] != who; ++k)
            ;
        show_dead(k);
        BODY(who).where = 0;
        for (k = 0; k < things_n; ++k)
            if (things[k].where == (0xE0 | who)) {
                things[k].where = room;
                things[k].x = BODY(who).x;
            }
    }
}

static uint8_t exit_take(uint16_t p, uint8_t to)
{
    uint8_t down = to & 0x80, x;

    if (down)
        way_down = to & 0x7F;
    else
        way_up = to;
    if ((keys & (K_LEFT | K_RIGHT)) || !(keys & (down ? K_DOWN : K_UP)))
        return 0;
    if (jump || far_mode || fight)
        return 0;
    if (foe_on) {
        foes[foe_at] = foe.x;
        foe_on = 0;
    }
    leave_dead();
    room = to & 0x7F;
    x = B4(p + 3);
    /* the end of this record is the first byte that can end the list */
    for (p += 4; B4(p); ++p)
        ;
    if (B4(p + 1) == room) {
        level = B4(p + 2);
        foes_reset(level);
    }
    room_enter(x);
    return 1;
}

static void exits_test(void)
{
    uint8_t at = man_col + scroll_x + 1;
    uint16_t p = exits_at;
    uint8_t first;

    way_up = way_down = 0;
    for (; (first = B4(p)) != 0 && first <= at; p += 4)
        if (B4(p + 1) >= at && exit_take(p, B4(p + 2)))
            return;
}

static void falls_test(void)
{
    uint16_t p = falls_at;
    uint8_t a, b, i;
    hero_t *h;

    for (;; p += 2) {
        a = B4(p);
        if (!a || a > man.x)
            return;
        b = B4(p + 1);
        if (a == man.x || b == man.x) {
            fell_at = man.x;    /* an edge: the next one starts from here */
            return;
        }
        if (b > man.x)
            break;
    }
    if (jump)
        return;
    h = &FRONT;
    for (i = 0; i < 5; ++i) {
        man.y += 8;
        man.frame = h->no == MAGE ? 8 : 9;
        show_fall();
    }
    show_dead(0);
    order_last(0);
    h->no |= H_LOST;
    h->health = 0;
    set_walk();
    man.x = fell_at;
    man.y = FLOOR_Y;
    man.frame = 1;
    keys = 0;
    pass_restart();
}

/* --- the hero ------------------------------------------------------------ */

static uint8_t man_near(void)
{
    return NEAR(man.x - foe.x, 3, 0xFE);
}

static void step_walk(void)
{
    uint8_t a = orig(walk_step++);

    if (a & 0x40)
        walk_step = FRONT.walk;
    man.frame = a & 0x1F;
}

static void step_back(void)
{
    uint8_t a = orig(walk_step--);

    if (a & 0x80)
        walk_step = FRONT.walk + 5;
    man.frame = a & 0x1F;
}

static void step_jump(void)
{
    uint8_t a;

    if (FRONT.no == MAGE) {
        man.frame = 8;
        if (!--jump_left) {
            jump = 0;
            man.frame = 1;
        }
        return;
    }
    a = orig(++jump_step);
    if (a & 0x80)
        jump = 0;
    if (a & 0x40)
        man.y -= JUMP_LINES;
    if (a & 0x20)
        man.y += JUMP_LINES;
    man.frame = a & 0x0F;
}

/* The frame after a step of one column. */
static void step_frame(void)
{
    if (jump) {
        step_jump();
        return;
    }
    if (FRONT.no == MAGE) {
        if ((keys & (K_UP | K_FIRE)) == (K_UP | K_FIRE)) {
            man.frame = 8;
            jump = keys;
            jump_left = 13;
        } else
            step_walk();
        return;
    }
    if (!(keys & K_UP)) {
        step_walk();
        return;
    }
    if (keys & K_FIRE) {
        man.frame = 8;
        jump = keys;
        jump_step = JUMP_LIST;
        return;
    }
    ++man.frame;
    if (man.frame < 5 || man.frame >= 8)
        man.frame = 5;
}

static uint8_t dragon_stops(void)
{
    return room == LAST_ROOM && dragon && man.x == DRAGON_STOP;
}

/* WORKAROUND(z88dk): the plain form is ++man.x and --man.x in man_walk. There
 * zsdcc keeps the address of man in HL, loads HL with another address for a
 * compare, and then changes the wrong variable. */
static void man_step(int8_t way)
{
    man.x += way;
}

static void man_walk(void)
{
    uint8_t k = keys, v = man_col;

    if (jump)
        k = fight && man_near() ? 0 : jump;
    if (k & K_RIGHT) {
        man.dir = 1;
        if (!dragon_stops()) {
            if (v >= FOLLOW_RIGHT && scroll_x != (uint8_t)(room_w - VIEW_COLS)) {
                scroll_way = 1;
                man_step(1);
                step_frame();
                return;
            }
            if (v < FOLLOW_RIGHT || v < EDGE_RIGHT) {
                man_step(1);
                ++man_col;
                step_frame();
                return;
            }
        }
    } else if (k & K_LEFT) {
        man.dir = -1;
        if (v < FOLLOW_LEFT && scroll_x) {
            scroll_way = 2;
            man_step(-1);
            step_frame();
            return;
        }
        if (v >= EDGE_LEFT) {
            man_step(-1);
            --man_col;
            step_frame();
            return;
        }
    }
    if ((keys & K_FIRE) && !jump) {
        far_mode = 0xFF;
        man_set = SET_FAR;
    }
    man.frame = 1;
    if (jump)
        step_jump();
}

static void far_shoot(void)
{
    hero_t *h = &FRONT;

    if (far_wait != 1) {
        man.frame = 1;
        return;
    }
    if (room == LAST_ROOM && things[STAFF].where >= 0xE0
        && (things[STAFF].where & 15) == order[0]) {
        launch = keys;
        return;
    }
    if (!h->shots) {
        man.frame = 1;
        return;
    }
    --h->shots;
    man.frame = orig(SHOOT_LIST);
    far_step = SHOOT_LIST + 1;
    far_keys = keys;
}

/* Returns 0 when he goes back to a walk. */
static uint8_t man_far(void)
{
    uint8_t a, v = man_col;

    if (!far_keys && !(keys & K_FIRE)) {
        set_walk();
        far_mode = 0;
        far_wait = 1;
        return 0;
    }
    if (far_keys) {
        a = orig(far_step);
        if (a) {
            ++far_step;
            if (a & 0x80)
                launch = far_keys;
            man.frame = a & 0x0F;
            return 1;
        }
        far_keys = 0;
        far_wait = 6;
    }
    if (far_wait != 1)
        --far_wait;
    if (keys & K_RIGHT) {
        if (man.dir == 1) {
            far_shoot();
            return 1;
        }
        if (!dragon_stops() && v < EDGE_RIGHT) {
            ++man.x;
            ++man_col;
            step_back();
            return 1;
        }
    } else if (keys & K_LEFT) {
        if (man.dir == -1) {
            far_shoot();
            return 1;
        }
        if (v >= EDGE_LEFT) {
            --man.x;
            --man_col;
            step_back();
            return 1;
        }
    } else if ((keys & K_DOWN) && FRONT.no != MAGE) {
        man.frame = 10;
        return 1;
    }
    man.frame = 1;
    return 1;
}

static void fight_blow(void)
{
    uint16_t p = FRONT.moves;

    man.frame = orig(p);
    fight_step = p + 1;
    fight_keys = keys;
}

static void man_fight(void)
{
    uint8_t a, v = man_col;

    if (fight_keys) {
        a = orig(fight_step);
        if (a) {
            ++fight_step;
            if ((a & 0x80) && v < EDGE_RIGHT && v >= EDGE_LEFT && !man_near()) {
                man.x += man.dir;
                man_col += man.dir;
            }
            if ((a & 0x40) && man_near() && (foe_type != 6 || (fight_keys & K_DOWN)))
                hero_hits(0);
            if (a & 0x20) {
                if (fight_keys & K_UP)
                    --a;
                if (fight_keys & K_DOWN)
                    ++a;
            }
            man.frame = a & 0x0F;
            return;
        }
        fight_keys = 0;
    }
    if (keys & K_RIGHT) {
        if (man.dir == 1) {
            fight_blow();
            return;
        }
        if (v < EDGE_RIGHT) {
            ++man.x;
            ++man_col;
            step_back();
            return;
        }
    } else if (keys & K_LEFT) {
        if (man.dir == -1) {
            fight_blow();
            return;
        }
        if (v >= EDGE_LEFT) {
            --man.x;
            --man_col;
            step_back();
            return;
        }
    } else if ((keys & K_DOWN) && FRONT.no != MAGE) {
        man.frame = 10;
        return;
    }
    man.frame = orig(FRONT.moves);
}

static void man_turn(void)
{
    scroll_way = 0;
    if (far_mode) {
        if (man_far())
            return;
    } else if (fight == FIGHT_ON) {
        man_fight();
        return;
    }
    man_walk();
}

static void scroll_turn(void)
{
    if (scroll_way == 1 && scroll_x != (uint8_t)(room_w - VIEW_COLS))
        ++scroll_x;
    else if (scroll_way == 2 && scroll_x)
        --scroll_x;
}

/* --- the fight begins and ends ------------------------------------------- */

static void fight_test(void)
{
    uint8_t d = man.x - foe.x;

    if (fight == FIGHT_ON) {
        if (!NEAR(d, 4, 0xFD) )
            fight_end();
        return;
    }
    if (!fight) {
        if (!foe_on || foe_on == 0x80 || (foe.frame & 0xC0) || !NEAR(d, 4, 0xFD))
            return;
        fight = FIGHT_NEAR;
        foe_steps = foe_type == 2 ? 0xBBB7 : foe_type == 5 ? 0xBBC0
                  : foe_type == 6 ? 0xBBC7 : 0xBBAE;
        foe_step = foe_steps;
    }
    if (far_keys)
        return;
    far_mode = 0;
    if (jump)
        return;
    fight = FIGHT_ON;
    if (man.dir == foe.dir) {
        man.dir = man.x < foe.x ? 1 : -1;
        foe.dir = -man.dir;
    }
    man_set = SET_FIGHT;
}

/* The plainsman takes the place of the cleric when she is hurt in a fight. The
 * original looks at the low byte of her health only. */
static void protect(void)
{
    uint8_t i;

    if (order[0] != 1 || (heroes[0].no & 0xC0) || (heroes[6].no & 0xC0)
        || (uint8_t)heroes[0].health >= 50 || fight != FIGHT_ON)
        return;
    order[0] = 7;
    for (i = 1; order[i] != 7; ++i)
        ;
    order[i] = 1;
    fight_end();
    show_order();
    show_text(TXT_PROTECT);
    pass_restart();
}

/* Spells that last. */
static void spells_turn(void)
{
    uint8_t i, s;
    hero_t *h;

    if (held & 0x3F) {
        sound(9);
        --held;
        if (!(held & 0x3F) && foe_on) {
            do
                s = random_byte() & 31;
            while (s >= 20);
            if (s + 1 < 12 && (!(held & 0x80) || foe_type == 10 || foe_type < 4)) {
                if (held & 0x40) {
                    foe.frame = 1;
                    foe_web = 1;
                }
                foe.frame |= FOE_HELD;
            }
        }
    }
    for (i = 0; i < HEROES; ++i) {
        h = &heroes[i];
        if (!h->spell_left || --h->spell_left)
            continue;
        s = h->spell;
        h->spell = 0;
        if (s == 0xFF)
            h->plus -= 6;
        else if (s == 0xFE)
            h->armour += 2;
    }
}

/* --- the pass ------------------------------------------------------------ */

static void half(uint8_t second)
{
    man_turn();
    if (restart)
        return;
    scroll_turn();
    shot_turn(second);
    if (restart)
        return;
    if (room == LAST_ROOM) {
        dragon_turn();
        if (restart)
            return;
    }
    foe_turn(second);
}

void rules_begin(void)
{
    uint8_t d;

    do {
        restart = 0;
        man.frame = 0;
        d = man.x < scroll_x ? 0 : man.x - scroll_x;
        man_col = d & 31;
        man.y = FLOOR_Y + (d >> 5);     /* the original's sum of an address */
        if (room == LAST_ROOM)
            dragon_turn();
    } while (restart && event == E_RESTART);
}

void rules_pass(void)
{
    restart = 0;
    event = E_NONE;
    sounds_n = 0;
    running = 0;

    exits_test();
    if (restart)
        return;
    fight_test();
    protect();
    if (restart)
        return;
    spells_turn();
    falls_test();
    if (restart)
        return;
    breath_test();
    foe_come();
    shot_new();
    if (restart)
        return;
    trap_test();
    if (restart)
        return;
    trap_marks();
    half(0);
    if (restart || FRONT.no == MAGE || far_mode || fight || !(keys & (K_LEFT | K_RIGHT)) || !(keys & K_UP))
        return;

    running = 1;
    show_half();
    falls_test();
    if (restart)
        return;
    breath_test();
    foe_come();
    shot_new();
    if (restart)
        return;
    half(1);
}
