/* The original's texts, in its own letters, on Layer 2. A place is an address of
 * the Spectrum's screen, because the original's lists have those. */
#include <stdint.h>
#include "game/game.h"
#include "rules/rules.h"
#include "view.h"

#define LETTERS 0xC22D          /* 8 bytes for each code from 0 */

uint8_t text_back;

static void where_to(uint16_t where, uint8_t *x, uint8_t *y)
{
    uint8_t h = where >> 8, l = where;

    *x = l << 3;
    *y = ((h & 0x18) << 3) | (h & 7) | ((l & 0xE0) >> 2);
}

static uint8_t pen_x, pen_y;

/* A letter has 8 pixels, and the next one begins after 6. The comma is in the
 * last two. */
static void letter(uint8_t c, uint8_t ink)
{
    uint16_t at = LETTERS + ((uint16_t)c << 3);
    uint8_t y, b, x, bits[8];
    uint8_t *p;

    for (y = 0; y < 8; ++y)
        bits[y] = orig(at++);
    for (y = 0; y < 8; ++y) {
        MAP3(PAGE_L2 + ((uint8_t)(pen_y + y) >> 5));
        p = IN3 + ((uint16_t)((pen_y + y) & 31) << 8) + pen_x;
        for (x = 8, b = bits[y]; x; --x, b <<= 1, ++p) {
            if (b & 0x80)
                *p = ink;
            else if (text_back && x > 2)
                *p = text_back;
            if ((uint8_t)(uint16_t)p == 0xFF)
                break;          /* the end of the line of pixels */
        }
    }
    pen_x += 6;
}

/* Returns the address after the FF that ends the text. */
uint16_t text_at(uint16_t text, uint16_t where, uint8_t ink)
{
    uint8_t c;

    where_to(where, &pen_x, &pen_y);
    while ((c = orig(text++)) != 0xFF)
        letter(c, ink);
    return text;
}

void text_chars(const uint8_t *s, uint16_t where, uint8_t ink)
{
    where_to(where, &pen_x, &pen_y);
    while (*s != 0xFF)
        letter(*s++, ink);
}

void box(uint8_t x, uint8_t y, uint8_t w, uint8_t h, uint8_t colour)
{
    uint8_t *p, n;

    for (; h; --h, ++y) {
        MAP3(PAGE_L2 + (y >> 5));
        p = IN3 + ((uint16_t)(y & 31) << 8) + x;
        n = w;
        do
            *p++ = colour;
        while (--n);
    }
}

static void edge(uint8_t which, uint8_t x)
{
    uint8_t y, n;
    uint8_t *from, *to;

    art_get(ART_PANEL + 6 + which);
    for (y = 0; y < VIEW_LINES; ++y) {
        MAP2(ART_PAGE);
        MAP3(PAGE_L2 + (y >> 5));
        from = IN2 + art.off + ((uint16_t)y << 4);
        to = IN3 + ((uint16_t)(y & 31) << 8) + x;
        for (n = 16; n; --n, ++to, ++from)
            if (*from)          /* the wall shows where the paper is torn */
                *to = *from;
    }
}

/* The paper of the menus, over the middle of the view. */
void paper_only(void)
{
    text_back = ON_PAPER;
    edge(0, 32);
    box(48, 0, 160, VIEW_LINES, C_PAPER);
    edge(1, 208);
}

void paper(void)
{
    view_flat();
    paper_only();
}

/* For the page of the question, which has no room behind it. */
void *paper_page(void)
{
    paper_only();
    return 0;
}

/* What the rules say, and then a wait for the fire key. */
void *text_box(void *text)
{
    uint16_t t = (uint16_t)text;

    if (t == TXT_PROTECT) {
        paper();
        text_at(t, 0x40C6, C_DARK_GREEN);
    } else {
        paper();
        t = text_at(t, 0x4069, C_DARK_GREEN);
        text_at(t, 0x40A9, C_DARK_GREEN);
    }
    wait_fire();
    view_all();
    return 0;
}
