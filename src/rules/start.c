/* A new game. */
#include "rules.h"
#ifdef __SDCC
#include "game/game.h"
#endif

static void bytes(void *to, uint16_t from, uint16_t n)
{
    uint8_t *p = to;

    while (n--)
        *p++ = orig(from++);
}

void rules_start(void)
{
    uint16_t p = 0xB9D1;

    bytes(heroes, 0xBC10, sizeof heroes);
    bytes(order, 0xBD68, HEROES);
    bytes(kills, 0xBDCF, sizeof kills);
    for (things_n = 0; things_n < THINGS && orig(p + 1) != 0xFF; ++things_n, p += 4)
        bytes(&things[things_n], p, 4);
    foes_start();
    traps_start();
    staff = 0x8C + (random_byte() & 0x3F);
    magius = 0x73 + (random_byte() & 0x1F);
    man_set = SET_WALK;
    jump = far_mode = fight = foe_on = shot_on = held = 0;
    far_keys = fight_keys = launch = foe_wait = 0;
    far_wait = 1;
    dragon_start();
    room = level = 1;
    man.dir = 1;
    set_walk();
    room_enter(6);
}

/* The calls from main memory. */
void *far_start(void)
{
    rules_start();
    return 0;
}

void *far_begin(void)
{
    rules_begin();
    return 0;
}

void *far_pass(void)
{
    rules_pass();
    return 0;
}

/* After a game came from the card: the same room, with nobody near. */
void *far_loaded(void)
{
    jump = far_mode = fight = foe_on = shot_on = held = 0;
    far_keys = fight_keys = launch = foe_wait = 0;
    far_wait = 1;
    set_walk();
    room_enter(man.x);
    return 0;
}

void *far_score(void *bonus)
{
    points = score((uint16_t)bonus);
    return 0;
}

#ifdef __SDCC
void *far_menu(void *op)
{
    uint8_t r = 0;

    switch ((uint8_t)(uint16_t)op) {
    case M_SWAP: menu_swap(menu_a, menu_b); break;
    case M_MAGE: r = mage_ready(); break;
    case M_STAFF: r = staff_ready(); break;
    case M_MAGE_SPELL: mage_spell(menu_a); break;
    case M_STAFF_SPELL: staff_spell(menu_a); break;
    case M_MINE: r = things_mine(menu_list); break;
    case M_HERE: r = things_here(menu_list); break;
    case M_USE: thing_use(menu_a); break;
    case M_TAKE: thing_take(menu_a); break;
    case M_GIVE: thing_give(menu_a, menu_b); break;
    default: thing_drop(menu_a);
    }
    return (void *)(uint16_t)r;
}
#endif
