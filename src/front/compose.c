/* Undoes the disk's scrambling, and puts the original's pixels under our masks. */
#include <stdint.h>
#include <string.h>
#include "game/game.h"
#include "rules/rules.h"
#include "front.h"

static uint8_t temp[1408];      /* pictures by columns, as the original has them */

/* --- the scrambling ------------------------------------------------------- */

static uint8_t *chain_at;
static uint16_t chain_n;
static uint8_t chain_key, chain_b;

/* Each byte becomes byte ^ key ^ b, and b becomes byte ^ key.
 *
 *     while (chain_n--) {
 *         c = *chain_at ^ chain_key;
 *         *chain_at = c ^ chain_b;
 *         chain_b = c;
 *         ++chain_at;                    // --chain_at in chain_down
 *     }
 */
static void chain_up(void) __naked
{
    __asm
    ld hl,(_chain_at)
    ld de,(_chain_n)
    ld a,(_chain_key)
    ld c,a
    ld a,(_chain_b)
    ld b,a
chain_up_1:
    ld a,(hl)
    xor c
    push af
    xor b
    ld (hl),a
    pop af
    ld b,a
    inc hl
    dec de
    ld a,d
    or e
    jr nz,chain_up_1
    ld a,b
    ld (_chain_b),a
    ret
    __endasm;
}

static void chain_down(void) __naked
{
    __asm
    ld hl,(_chain_at)
    ld de,(_chain_n)
    ld a,(_chain_key)
    ld c,a
    ld a,(_chain_b)
    ld b,a
chain_down_1:
    ld a,(hl)
    xor c
    push af
    xor b
    ld (hl),a
    pop af
    ld b,a
    dec hl
    dec de
    ld a,d
    or e
    jr nz,chain_down_1
    ld a,b
    ld (_chain_b),a
    ret
    __endasm;
}

/* Both passes over a block that starts at `off` in `page`. Returns its sum. */
uint16_t unscramble(uint8_t page, uint16_t off, uint16_t len, uint8_t forward, uint8_t backward, uint8_t key)
{
    uint32_t end = (uint32_t)off + len;
    uint8_t p = page + (uint8_t)((end - 1) >> 13);
    uint16_t last = (uint16_t)(end - 1) & 0x1FFF, n, left = len, sum = 0;
    uint8_t *q;

    chain_key = key;
    chain_b = backward;
    while (left) {
        n = last + 1;
        if (n > left)
            n = left;
        MAP2(p);
        chain_at = IN2 + last;
        chain_n = n;
        chain_down();
        left -= n;
        --p;
        last = 0x1FFF;
    }
    chain_b = forward;
    left = len;
    while (left) {
        n = 0x2000 - off;
        if (n > left)
            n = left;
        MAP2(page);
        q = chain_at = IN2 + off;
        chain_n = n;
        chain_up();
        left -= n;
        ++page;
        off = 0;
        while (n--)
            sum += *q++;
    }
    return sum;
}

/* --- the pictures ---------------------------------------------------------- */

static uint8_t *put_from, *put_to;
static uint8_t put_n;
static uint16_t put_next;

/* One column of bits: 8 bytes of a Layer 2 picture for each. put_next goes from
 * the end of the 8 to the next row.
 *
 *     while (put_n--) {
 *         for (bit = 128; bit; bit >>= 1)
 *             *put_to++ ^= *put_from & bit ? 0xFF : 0;
 *         ++put_from;
 *         put_to += put_next;
 *     }
 */
static void put_bytes(void) __naked
{
    __asm
    ld de,(_put_from)
    ld hl,(_put_to)
    ld a,(_put_n)
    ld b,a
put_bytes_1:
    ld a,(de)
    inc de
    ld c,a
    or a
    jr z,put_bytes_3
    push bc
    ld b,8
put_bytes_2:
    rl c
    sbc a,a
    xor (hl)
    ld (hl),a
    inc hl
    djnz put_bytes_2
    pop bc
    jr put_bytes_4
put_bytes_3:
    add hl,8
put_bytes_4:
    push de
    ld de,(_put_next)
    add hl,de
    pop de
    djnz put_bytes_1
    ret
    __endasm;
}

/* The same for a sprite: 4 bytes, and 0x0F for each bit. The next row is 8 on. */
static void put_nibbles(void) __naked
{
    __asm
    ld de,(_put_from)
    ld hl,(_put_to)
    ld a,(_put_n)
    ld b,a
put_nib_1:
    push bc
    ld a,(de)
    inc de
    ld c,a
    ld b,4
put_nib_2:
    rl c
    sbc a,a
    and 0xF0
    xor (hl)
    ld (hl),a
    rl c
    sbc a,a
    and 0x0F
    xor (hl)
    ld (hl),a
    inc hl
    djnz put_nib_2
    add hl,4
    pop bc
    djnz put_nib_1
    ret
    __endasm;
}

/* Our picture n of Layer 2, from the columns at `from`. */
static void put_flat(uint16_t n, uint8_t *from)
{
    uint8_t c;

    if (!art_get(n))
        return;
    MAP3(ART_PAGE);
    put_next = (uint16_t)(art.w - 1) * 8;
    put_n = art.h;
    for (c = 0; c < art.w; ++c) {
        put_from = from;
        put_to = IN3 + art.off + c * 8;
        put_bytes();
        from += art.h;
    }
}

/* Our sprite n, from the columns at `from`. */
static void put_sprite(uint16_t n, uint8_t *from)
{
    uint8_t c, y, wide;

    if (!art_get(n))
        return;
    MAP3(ART_PAGE);
    wide = (art.w + 1) >> 1;
    for (c = 0; c < art.w; ++c)
        for (y = 0; y < art.h; y += 16) {
            put_from = from;
            put_n = art.h - y < 16 ? art.h - y : 16;
            from += put_n;
            put_to = IN3 + art.off + (((uint16_t)(y >> 4) * wide + (c >> 1)) << 7) + (c & 1) * 4;
            put_nibbles();
        }
}

/* `len` bytes of the original's main memory. */
static void take(uint16_t at, uint16_t len)
{
    uint8_t *t = temp;

    while (len--)
        *t++ = orig(at++);
}

static void scenery(void)
{
    uint8_t n, bank, mark, c, k, a, b;
    uint16_t p, left;
    uint8_t *t;

    for (n = 1; n < 0x8C; ++n) {
        if (!art_get(ART_SCENERY + n))
            continue;
        left = (uint16_t)art.w * art.h;
        bank = n > 0x56 ? 7 : 6;
        mark = orig(0x7450 + n);
        p = orig_word(0x74DA + 2 * n);
        t = temp;
        while (left) {
            c = orig_bank(bank, p++);
            if (c != mark) {
                *t++ = c;
                --left;
                continue;
            }
            k = orig_bank(bank, p);
            a = orig_bank(bank, p + 1);
            b = orig_bank(bank, p + 2);
            p += 3;
            for (; k && left; --k) {
                *t++ = a;
                if (--left) {
                    *t++ = b;
                    --left;
                }
            }
        }
        put_flat(ART_SCENERY + n, temp);
    }
}

/* --- the heroes are packed with a dictionary ------------------------------- */

static uint8_t *un_to, *un_end;
static uint16_t un_words;
static uint8_t un_zero, un_next[256];

static void un_put(uint8_t c)
{
    if (un_to != un_end)
        *un_to++ = c;
}

static void un_zeros(uint8_t n)
{
    while (n--)
        un_put(0);
}

static void un_tokens(uint16_t p)
{
    uint8_t first, a, b;

    memset(un_next, 0, 256);
    un_zero = orig_bank(3, p++);
    first = a = orig_bank(3, p++);
    do {
        b = orig_bank(3, p++);
        un_next[a] = b;         /* no token is 0 */
        a = b;
    } while (b != first);
}

static void unpack(uint16_t p, uint16_t len)
{
    uint8_t c, stop;
    uint16_t q;

    un_to = temp;
    un_end = temp + len;
    while (un_to != un_end) {
        c = orig_bank(3, p++);
        if (c == un_zero)
            un_zeros(orig_bank(3, p++));
        else if (!(stop = un_next[c]))
            un_put(c);
        else {
            for (q = un_words; orig_bank(3, q) != c; ++q)
                ;
            while ((c = orig_bank(3, ++q)) != stop)
                if (c == un_zero)
                    un_zeros(orig_bank(3, ++q));
                else
                    un_put(c);
        }
    }
}

static void hero_set(uint16_t n, uint16_t p, uint8_t count)
{
    uint8_t *t = temp;

    if (!p)
        return;
    unpack(p, (uint16_t)count << 7);
    for (; count; --count, t += 128)
        put_sprite(n++, t);
}

static void figures(void)
{
    uint8_t i, k;
    uint16_t r, n, p;

    for (i = 0; i < HEROES; ++i) {
        r = 0xBC10 + 43 * i;
        n = ART_HEROES + 19 * i;
        un_tokens(orig_word(r + 39));
        un_words = orig_word(r + 41);
        hero_set(n, orig_word(r + 18), 11);
        hero_set(n + 11, orig_word(r + 35), 5);
        hero_set(n + 16, orig_word(r + 37), 3);
    }
    p = 0xC000;
    for (n = ART_FOES; n < ART_FOES + 90; ++n) {
        for (k = 0; k < 128; ++k)
            temp[k] = orig_bank(1, p++);
        put_sprite(n, temp);
    }
}

/* The rest is plain: where it is, and how many follow one another. */
typedef struct { uint16_t n, at; uint8_t count; } plain_t;
static const plain_t sprites[] = {
    { ART_DRAGON, 0x792A, 4 }, { ART_DRAGON + 4, 0x7DAA, 1 }, { ART_DRAGON + 5, 0x75F4, 3 },
    { ART_CLOUD, 0xC005, 2 }, { ART_BLOCK, 0xC125, 2 }, { ART_ARROW, 0xBEDD, 1 }, { ART_SPEAR, 0xBEED, 1 },
    { ART_SPARKLE, 0xBF05, 6 }, { ART_STONE, 0xBFE5, 4 }, { ART_AXE, 0xBF65, 4 }, { ART_SPIT, 0xC105, 4 }
};

static void rest(void)
{
    uint8_t i, k, c, y;
    uint16_t n, p, len;
    const plain_t *s;

    for (s = sprites, i = sizeof sprites / sizeof *sprites; i; --i, ++s) {
        p = s->at;
        for (n = s->n, k = s->count; k; --k, ++n) {
            art_get(n);
            len = (uint16_t)art.w * art.h;
            take(p, len);
            p += len;
            put_sprite(n, temp);
        }
    }
    for (i = 1; i < 57; ++i)
        if (art_get(ART_THINGS + i)) {
            take(orig_word(0xC649 + 6 * i), (uint16_t)art.w * art.h);
            put_flat(ART_THINGS + i, temp);
        }
    take(0xC165, 40);
    for (i = 0; i < 5; ++i)
        put_flat(ART_PANEL + 1 + i, temp + 8 * i);
    /* the edges of the paper: cell after cell, and inverted */
    for (k = 0; k < 2; ++k) {
        take(k ? 0xC25D : 0xC18D, 208);
        for (i = 0; i < 208; ++i)
            temp[208 + ((i & 8) ? 104 : 0) + ((i >> 4) << 3) + (i & 7)] = ~temp[i];
        put_flat(ART_PANEL + 6 + k, temp + 208);
    }
    /* the panel: 32 lines in a page */
    p = 0xED00;
    for (c = 0; c < 32; ++c)
        for (y = 0; y < 88; y += 32) {
            put_n = y == 64 ? 24 : 32;
            for (k = 0; k < put_n; ++k)
                temp[k] = orig_bank(1, p++);
            MAP3(PAGE_ART + (y >> 5));
            put_next = 248;
            put_from = temp;
            put_to = IN3 + c * 8;
            put_bytes();
        }
}

void *compose(void)
{
    scenery();
    figures();
    rest();
    return 0;
}

/* A portrait: its rows are whole, w bytes each, from `at` in the pages of an
 * intro block. rows: how many of ours are in a page. */
void compose_portrait(uint8_t page, uint16_t at, uint8_t w)
{
    uint8_t y, k, rows = 8192 / (w * 8), p = PAGE_PORTRAIT, row = 0;

    put_n = w;
    put_next = 0;
    for (y = 0; y < 192; ++y) {
        for (k = 0; k < w; ++k, ++at) {
            MAP2(page + (uint8_t)(at >> 13));
            temp[k] = IN2[at & 0x1FFF];
        }
        MAP3(p);
        put_from = temp;
        put_to = IN3 + (uint16_t)row * w * 8;
        put_bytes();
        if (++row == rows) {
            row = 0;
            ++p;
        }
    }
}
