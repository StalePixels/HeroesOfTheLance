/* The panel: the compass, the faces in the order of the party, their health. */
#include <stdint.h>
#include "dma/dma.h"
#include "game/game.h"
#include "rules/rules.h"
#include "view.h"

#define TOP 104                 /* its first line */
#define FACE_X 72
#define FACE_STEP 48
#define FACE_ROW0 8             /* lines in the panel */
#define FACE_ROW1 48
#define BAR_X 62
#define TXT_COMBAT 0xCDE0

static uint8_t bars[HEROES], letters[4], combat_on, blink;

/* Copies a part of our panel to the screen: the part at (fx, fy) of the panel to
 * (x, y) of the screen. every: 1 for each pixel, 2 for each second one. */
static void panel_copy(uint8_t fx, uint8_t fy, uint8_t x, uint8_t y, uint8_t w, uint8_t h, uint8_t dark)
{
    uint8_t n;
    uint8_t *from, *to;

    for (; h; --h, ++fy, ++y) {
        MAP2(PAGE_ART + (fy >> 5));
        MAP3(PAGE_L2 + (y >> 5));
        from = IN2 + ((uint16_t)(fy & 31) << 8) + fx;
        to = IN3 + ((uint16_t)(y & 31) << 8) + x;
        n = 0;
        do {                    /* w: 0 for all 256 */
            *to = dark && ((n ^ h) & 1) ? C_BLACK : *from;
            ++to;
            ++from;
        } while (++n != w);
    }
}

/* The face of the hero at this place. bright: 0 dark, 1 as it is, 2 framed. */
void face(uint8_t place, uint8_t bright)
{
    uint8_t n = order[place] - 1;
    uint8_t x = FACE_X + FACE_STEP * (place & 3), y = TOP + (place & 4 ? FACE_ROW1 : FACE_ROW0);

    panel_copy(FACE_X + FACE_STEP * (n & 3), n & 4 ? FACE_ROW1 : FACE_ROW0, x, y, 32, 32,
               (heroes[n].no & 0xF0) || !bright);
    if (heroes[n].no & 0xF0) {
        text_back = C_BLACK;
        text_at(0x8FFA, 0x5009 + 6 * (place & 3) + (place & 4 ? 0xA0 : 0), C_WHITE);
        text_back = ON_PAPER;
    }
    if (bright == 2) {
        box(x, y, 32, 2, C_RED);
        box(x, y + 30, 32, 2, C_RED);
        box(x, y, 2, 32, C_RED);
        box(x + 30, y, 2, 32, C_RED);
    }
}

void *face_dead(void *place)
{
    uint8_t p = (uint8_t)(uint16_t)place;

    face(p, 0);
    wait_steps(8);
    return 0;
}

/* A bar is the health / 16, in lines from its foot. */
static void bar(uint8_t place)
{
    hero_t *h = &heroes[order[place] - 1];
    uint8_t n = 0, x = BAR_X + FACE_STEP * (place & 3), y = TOP + (place & 4 ? FACE_ROW1 : FACE_ROW0);

    if (!(h->no & 0xF0))
        n = h->health >> 4;
    if (n > 32)
        n = 32;
    if (n + 1 == bars[place])
        return;
    bars[place] = n + 1;
    if (n != 32)
        box(x, y, 4, 32 - n, C_BLACK);
    if (n)
        box(x + 1, y + 32 - n, 2, n, n < 6 ? C_RED : C_GREEN);
}

static const uint8_t letter_x[4] = { 24, 40, 24, 8 }, letter_y[4] = { 24, 40, 56, 40 };

/* N, E, S and W, turned with the room. The one of a way out blinks. */
static void compass_turn(void)
{
    uint8_t i, n, k;
    uint8_t *from, *to;

    for (i = 0; i < 4; ++i) {
        n = ((orig(0x890C + 2 * (compass + i)) - 0x65) >> 3) & 3;
        if (blink && ((i == 0 && way_up) || (i == 2 && way_down)))
            n = 4;
        if (letters[i] == n + 1)
            continue;
        letters[i] = n + 1;
        art_get(ART_PANEL + 1 + n);
        for (k = 0; k < 8; ++k) {
            uint8_t y = TOP + letter_y[i] + k, x;

            MAP2(ART_PAGE);
            MAP3(PAGE_L2 + (y >> 5));
            from = IN2 + art.off + k * 8;
            to = IN3 + ((uint16_t)(y & 31) << 8) + letter_x[i];
            for (x = 8; x; --x)
                *to++ = *from++;
        }
    }
}

void *panel_draw(void)
{
    uint8_t i;

    panel_copy(0, 0, 0, TOP, 0, 88, 0);
    for (i = 0; i < HEROES; ++i) {
        bars[i] = 0;
        face(i, 1);
        bar(i);
    }
    for (i = 0; i < 4; ++i)
        letters[i] = 0;
    combat_on = 0;
    compass_turn();
    return 0;
}

/* Once a pass. */
void *panel_turn(void)
{
    uint8_t i;

    blink ^= 1;
    for (i = 0; i < HEROES; ++i)
        bar(i);
    compass_turn();
    i = fight == FIGHT_ON;
    if (i != combat_on) {
        combat_on = i;
        if (i) {
            text_back = C_BLACK;
            box(8, 176, 40, 8, C_BLACK);
            text_at(TXT_COMBAT, 0x50C1, C_WHITE);
            text_back = ON_PAPER;
        } else
            panel_copy(8, 72, 8, 176, 40, 8, 0);
    }
    return 0;
}
