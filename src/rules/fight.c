/* Blows, damage and death. */
#include "rules.h"

#define TYPE_AT 0xBE09          /* 3 bytes for a type: to hit, armour, damage */
#define CLOUD_SOUND 6

static uint8_t roll20(void)
{
    uint8_t n;

    do
        n = random_byte() & 0x1F;
    while (n >= 20);
    return n + 1;
}

/* This hero has no health left. His place in the order is known. */
uint8_t hero_die(hero_t *h, uint8_t place)
{
    uint8_t i, n = h->no & 15;

    show_dead(place);
    order_last(place);
    fight_end();
    far_mode = 0;
    jump = 0;
    launch = 0;
    man.frame = 1;
    h->no |= H_DEAD;
    things_moved = 1;
    BODY(n).where = room;
    BODY(n).x = man.x + 1;
    for (i = 0; i < things_n; ++i)
        if (things[i].where == (0xF0 | n)) {
            things[i].where = room;
            things[i].x = man.x;
        }
    if (things[STAFF].where >= 0xE0 && (things[STAFF].where & 15) == n) {
        things[STAFF].where = room;
        things[STAFF].x = man.x - 1;
    }
    set_walk();
    pass_restart();
    return 1;
}

/* Takes n from the health of the front hero. A blow of 6 or more also reaches
 * up to three behind him. */
void hurt_front(uint8_t n)
{
    hero_t *h = &FRONT;
    uint8_t place = 0, more, d;

    if (h->health < n) {
        h->health -= n;
        sound(CLOUD_SOUND);
        hero_die(h, 0);
        return;
    }
    h->health -= n;
    if (n < 6)
        return;
    for (more = 3; more; --more) {
        do {
            if (++place == HEROES)
                return;
            h = &heroes[order[place] - 1];
        } while (h->no & H_LOST);
        d = random_byte() & 3;
        if (h->health < d) {
            h->health -= d;
            hero_die(h, place);
            return;
        }
        h->health -= d;
    }
}

/* The monster strikes the front hero. */
void foe_hits(void)
{
    hero_t *h = &FRONT;
    uint16_t t = TYPE_AT + 3 * foe_type;
    uint8_t a = orig(t), b, most;

    b = a < h->armour ? 0 : a - h->armour;
    if (b >= 18)
        b = 18;
    if (h->spell == 1)
        b += 2;
    else if (h->spell == 5)
        ++b;
    if (roll20() < b)
        return;
    if (foe_type == 5)
        ++h->armour;
    most = orig(t + 2);
    do
        a = random_byte() & 0x7F;
    while (a >= most);
    hit_sound = 6;
    hurt_front(a + 1);
}

static void foe_dies(void)
{
    foes[foe_at] = 0xFF;
    foe_on = 0x80;
    foe.frame = 0xFF;
    foe_cloud = 1;
    ++kills[foe_type];
}

/* The front hero, or what he threw, strikes the monster. */
void hero_hits(uint8_t thrown_at)
{
    hero_t *h = &FRONT;
    uint8_t b, dice, s = h->spell;

    hit_sound = 2;
    /* the warrior does no harm to these two */
    if ((h->no & 15) == 3 && (foe_type == 4 || foe_type == 5))
        goto out;
    if (s >= 7) {
        if (s == 7)
            b = 3;
        else if (s == 11)
            b = (random_byte() & 3) + 2;
        else {
            fight_end();
            goto out;
        }
    } else {
        b = (thrown_at ? h->hit_far : h->hit) - orig(TYPE_AT + 1 + 3 * foe_type);
        if (s == 1)
            b -= 2;
        else if (s == 5)
            --b;
        if (b < 0x80 && roll20() < b)
            goto out;
        dice = thrown_at ? h->dice_far : h->dice;
        /* A shot can land when the knight, who has no dice for shots, has come to
         * the front. The original then never ends its roll. */
        b = 0;
        if (dice)
            do
                b = random_byte() & 15;
            while (b >= dice);
        b += 1 + h->plus;
        if (s == 4)
            b += 3;
    }
    hit_sound = 6;
    if (foe_health < b) {
        foe_health -= b;
        foe_dies();
        fight_end();
    } else
        foe_health -= b;
out:
    sound(hit_sound);
}
