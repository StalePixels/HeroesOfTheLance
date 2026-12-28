/* The pages before the game: the credits, the heroes, and the question about the
 * manual. The title is on the screen when it begins. */
#include <stdint.h>
#include "game/game.h"
#include "rules/rules.h"
#include "front.h"

#define LETTERS 0xA890          /* the intro has letters of its own */
#define TXT_CREDITS 0x9134      /* 23 lines */
#define TXT_ANY_KEY 0x9F87
#define Q_INK 252
#define Q_PAPER 250

__sfr __banked __at 0xF7FE row_1;
__sfr __banked __at 0xEFFE row_0;
__sfr __banked __at 0xBFFE row_enter;
__sfr __banked __at 0xFEFE row_shift;

static uint8_t pen_x, pen_y, pen_wait;

static void letter(uint8_t c, uint8_t ink)
{
    uint16_t at = LETTERS + ((uint16_t)c << 3);
    uint8_t y, b, x;
    uint8_t *p;

    for (y = 0; y < 8; ++y) {
        b = intro_byte(at++);
        MAP3(PAGE_L2 + ((uint8_t)(pen_y + y) >> 5));
        p = IN3 + ((uint16_t)((pen_y + y) & 31) << 8) + pen_x;
        for (x = 8; x; --x, b <<= 1, ++p) {     /* the next one begins after 6 */
            if (b & 0x80)
                *p = ink;
            if ((uint8_t)(uint16_t)p == 0xFF)
                break;
        }
    }
    pen_x += 6;
}

static uint16_t text(uint16_t at, uint8_t x, uint8_t y, uint8_t ink)
{
    uint8_t c;

    pen_x = x;
    pen_y = y;
    while ((c = intro_byte(at++)) != 0xFF)
        letter(c, ink);
    return at;
}

static void area(uint8_t x, uint8_t y, uint8_t w, uint8_t h, uint8_t colour)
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

static void clear(uint8_t colour)
{
    uint8_t p;
    uint16_t n;
    uint8_t *q;

    for (p = 0; p < 6; ++p) {
        MAP3(PAGE_L2 + p);
        q = IN3;
        for (n = 8192; n; --n)
            *q++ = colour;
    }
}

/* n: 0 for the view, 1 to 8 for a hero. */
static void palette(uint8_t n)
{
    uint16_t i;
    const uint8_t *p;

    MAP2(PAGE_INDEX);
    p = IN2 + ART_PALETTES + ((uint16_t)n << 9);
    ZXN_NEXTREG(0x43, 0x10);
    ZXN_NEXTREG(0x40, 0);
    for (i = 512; i; --i)
        ZXN_NEXTREGA(0x44, *p++);
}

static void wait_key(void)
{
    while (any_key())
        wait_frame();
    while (!any_key())
        wait_frame();
}

/* The portraits: the page and the address of the original's, its width, and
 * the place on the screen. Each text has a line of its own for each FF. */
typedef struct { uint8_t page; uint16_t at; uint8_t w, x, text_x; uint16_t text; } hero_page_t;
static const hero_page_t pages[8] = {
    { PAGE_INTRO1, 0x0000, 13, 32, 160, 0x96A3 }, { PAGE_INTRO1, 0x1CB0, 15, 24, 160, 0x9763 },
    { PAGE_INTRO1, 0x0AF8, 21, 0, 160, 0x9859 }, { PAGE_INTRO3, 0x0000, 15, 24, 160, 0x992D },
    { PAGE_INTRO1, 0x2958, 19, 0, 160, 0x9A22 }, { PAGE_INTRO3, 0x0CA8, 17, 0, 160, 0x9B00 },
    { PAGE_INTRO3, 0x1B00, 21, 0, 160, 0x9C14 }, { PAGE_INTRO3, 0x2CB8, 19, 0, 160, 0x9D04 }
};

static void hero_show(uint8_t n)
{
    const hero_page_t *h = &pages[n];
    uint8_t y, k, w = h->w * 8, rows = 8192 / w, row = 0, p = PAGE_PORTRAIT;
    uint8_t *from, *to;
    uint16_t t = h->text;

    portrait_load(n);
    compose_portrait(h->page, h->at, h->w);
    wait_frame();
    ZXN_NEXTREG(0x69, 0);
    clear(248);
    palette(n + 1);
    for (y = 0; y < 192; ++y) {
        MAP2(p);
        MAP3(PAGE_L2 + (y >> 5));
        from = IN2 + (uint16_t)row * w;
        to = IN3 + ((uint16_t)(y & 31) << 8) + h->x;
        for (k = w; k; --k)
            *to++ = *from++;
        if (++row == rows) {
            row = 0;
            ++p;
        }
    }
    for (y = 0; intro_byte(t) != 0xFF; y += 8)
        t = text(t, h->text_x, y, 250);
    text(TXT_ANY_KEY, 168, 176, 251);
    wait_frame();
    ZXN_NEXTREG(0x69, 0x80);
}

/* --- the question ---------------------------------------------------------- */

static uint8_t digit(void)
{
    uint8_t r = ~row_1 & 0x1F, i;

    for (i = 0; i < 5; ++i)
        if (r & (1 << i))
            return i + 1;
    r = ~row_0 & 0x1F;
    if ((r & 1) && !(row_shift & 1))
        return 11;              /* DELETE */
    for (i = 0; i < 5; ++i)
        if (r & (1 << i))
            return i ? 10 - i : 0;
    return (row_enter & 1) ? 0xFF : 10;
}

static uint8_t key_digit(void)
{
    uint8_t d;

    while (digit() != 0xFF)
        wait_frame();
    while ((d = digit()) == 0xFF)
        wait_frame();
    return d;
}

static uint8_t dice(uint8_t below)
{
    uint8_t r;

    do
        r = random_byte() & 7;
    while (r >= below);
    return r;
}

uint8_t answer;                 /* two digits */

/* Returns 1 for the right answer. */
static uint8_t question(void)
{
    uint8_t number = dice(5), who = dice(8), n = 0, d, got = 0;
    uint16_t at;

    answer = intro_byte(0x9444 + 5 * who + number);
    bank_call(far_start, BANK_RULES);         /* the panel shows the heroes */
    palette(0);
    clear(248);
    bank_call(panel_draw, BANK_PLAY);
    bank_call(paper_page, BANK_PLAY);
    text(0x9359, 72, 16, 254);
    at = intro_byte(0x942A + 2 * number) | (uint16_t)intro_byte(0x942B + 2 * number) << 8;
    text(at, 72, 32, 254);
    text(0x9366, 72, 48, 254);
    at = intro_byte(0x9434 + 2 * who) | (uint16_t)intro_byte(0x9435 + 2 * who) << 8;
    text(at, 72, 64, 254);
    text(0x9350, 72, 88, Q_INK);
    ZXN_NEXTREG(0x69, 0x80);
    for (;;) {
        d = key_digit();
        if (d < 10 && n < 2) {
            got = (got << 4) | d;
            pen_x = 120 + 6 * n;
            pen_y = 88;
            letter('0' + d, Q_INK);
            ++n;
        } else if (d == 11 && n) {
            got >>= 4;
            --n;
            area(120 + 6 * n, 88, 6, 8, Q_PAPER);
        } else if (d == 10 && n)
            break;
    }
    if (got == answer)
        return 1;
    bank_call(paper_page, BANK_PLAY);
    text(0x9379, 80, 24, 254);
    text(0x938A, 88, 48, Q_INK);
    return 0;
}

void *intro_run(void)
{
    uint8_t i;
    uint16_t t = TXT_CREDITS;

    bank_call(tune_start, BANK_SOUND);
    sound_on = 1;
    wait_key();
    ZXN_NEXTREG(0x69, 0);
    clear(248);
    palette(1);
    for (i = 0; i < 23; ++i)
        t = text(t, 0, i * 8, 250);
    ZXN_NEXTREG(0x69, 0x80);
    wait_steps(20);
    wait_key();
    sound_on = 0;
    bank_call(sound_reset, BANK_SOUND);
    if (row_1 & 1)              /* the key 1 leaves the heroes out */
        for (i = 0; i < 8; ++i) {
            hero_show(i);
            wait_steps(10);
            wait_key();
        }
    ZXN_NEXTREG(0x69, 0);
    if (!question())
        for (;;)
            wait_frame();
    return 0;
}
