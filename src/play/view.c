/* The room, the scroll and the sprites. */
#include <stdint.h>
#include <string.h>
#include <intrinsic.h>
#include "copper/copper.h"
#include "dma/dma.h"
#include "sprite/sprite.h"
#include "game/game.h"
#include "rules/rules.h"
#include "view.h"

#define ROOM_ROW 2048           /* bytes in a row of the room */
#define STRIP 7                 /* columns: every piece is inside one strip */

__sfr __banked __at 0x303B spr_select;
__sfr __at 0x57 spr_attr;

/* --- the room -------------------------------------------------------------- */

static uint8_t clip_from, clip_to;      /* columns */

/* Copies n bytes, but not those with the value `clear`. */
static void copy_clear(uint8_t *to, const uint8_t *from, uint16_t n) __naked __z88dk_callee
{
    __asm
    pop hl
    pop de
    ex (sp),hl
    pop af
    pop bc
    push af
    ld a,227
    ldirx
    ret
    __endasm;
    (void)to; (void)from; (void)n;
}

/* Our picture n in the room, at a column and a line. over: what is transparent
 * shows what is there, and otherwise it is black. */
static void room_put(uint16_t n, uint8_t col, uint8_t line, uint8_t over)
{
    uint8_t h, c0 = col, w;
    uint8_t *from, *to;
    uint16_t bytes, wide;

    if (!art_get(n))
        return;
    w = art.w;
    if (col >= clip_to || col + w <= clip_from)
        return;
    wide = (uint16_t)w * 8;
    from = IN2 + art.off;
    if (col < clip_from) {
        c0 = clip_from;
        from += (uint16_t)(clip_from - col) * 8;
        w -= clip_from - col;
    }
    if (c0 + w > clip_to)
        w = clip_to - c0;
    bytes = (uint16_t)w * 8;
    MAP2(ART_PAGE);
    for (h = art.h; h && line < VIEW_LINES; --h, ++line, from += wide) {
        MAP3(PAGE_ROOM + (line >> 2));
        to = IN3 + ((uint16_t)(line & 3) << 11) + (uint16_t)c0 * 8;
        if (over)
            copy_clear(to, from, bytes);
        else if (art.holes) {
            memset(to, 0, bytes);
            copy_clear(to, from, bytes);
        } else
            memcpy(to, from, bytes);
    }
}

static void room_things(void)
{
    uint8_t i, id;
    thing_t *t = things;

    for (i = things_n; i; --i, ++t) {
        if (t->where != room || (t->what & T_HIDDEN))
            continue;
        id = t->what;
        if (id > 56 || !art_get(ART_THINGS + id))
            continue;
        room_put(ART_THINGS + id, t->x, VIEW_LINES - 8 - 8 * t->row - art.h, 1);
    }
}

/* Draws the strips from the one with column `from` to the one with column `to`. */
static void room_draw(uint8_t from, uint8_t to)
{
    uint8_t col, n, line, over, y;
    uint16_t list, own, p;
    uint8_t maze = room >= 55;

    clip_from = from / STRIP * STRIP;
    clip_to = to / STRIP * STRIP + STRIP;
    if (clip_to > room_w)
        clip_to = room_w;
    for (y = 0; y < VIEW_LINES; ++y) {
        MAP3(PAGE_ROOM + (y >> 2));
        memset(IN3 + ((uint16_t)(y & 3) << 11) + (uint16_t)clip_from * 8, 0, (uint16_t)(clip_to - clip_from) * 8);
    }
    own = W4(orig_word(0x73A7 + 2 * room) + 1);
    list = maze ? 0xDFE3 : own;
    for (; (col = B4(list)) != 0xFF; list += 4) {
        p = W4(list + 2);
        if (maze && B4(own) == col) {
            p = W4(own + 2);
            own += 4;
        }
        if (col < clip_from || col >= clip_to)
            continue;
        while ((n = B4(p)) != 0) {
            over = 0;
            if (n == 0xFF) {
                over = 1;
                n = B4(++p);
            }
            line = B4(p + 1);
            p += 2;
            room_put(ART_SCENERY + n, col, line, over);
        }
    }
    room_things();
}

/* --- Layer 2 --------------------------------------------------------------- */

static uint16_t cam;                    /* the pixel of the room at the left edge */
static uint8_t scroll_now;

static uint8_t col_x, col_lines;
static uint16_t col_from;

/* One column of pixels from the room to Layer 2, 104 lines.
 *
 *     for (y = 0; y < 104; ++y)
 *         layer2[y][col_x] = room[y][col_from];
 */
static void column(void) __naked
{
    __asm
    ld hl,(_col_from)
    ld a,h
    or 0x40
    ld h,a                  ; in MMU2, row 0 of the four in a page
    ld a,(_col_x)
    ld e,a
    ld d,0x60               ; in MMU3
    ld a,160                ; PAGE_ROOM
    ld c,18                 ; PAGE_L2
    ld b,a
column_page:
    ld a,c
    nextreg 0x53,a
column_4:
    ld a,b
    nextreg 0x52,a
    inc b
    ld a,(hl)
    ld (de),a
    inc d
    add hl,2048
    ld a,(hl)
    ld (de),a
    inc d
    add hl,2048
    ld a,(hl)
    ld (de),a
    inc d
    add hl,2048
    ld a,(hl)
    ld (de),a
    inc d
    add hl,-6144
    ld a,b
    cp 186                  ; PAGE_ROOM + 26
    ret z
    bit 7,d                 ; 32 lines in a page
    jr z,column_4
    ld d,0x60
    inc c
    jr column_page
    __endasm;
}

static void copper_scroll(uint8_t x)
{
    static uint16_t list[5];

    scroll_now = x;
    list[0] = SP_COPPER_MOVE(0x16, x);
    list[1] = SP_COPPER_WAIT(VIEW_LINES - 1, 40);
    list[2] = SP_COPPER_MOVE(0x16, 0);
    list[3] = SP_COPPER_HALT;
    sp_copper_load(0, list, 4);
    ZXN_NEXTREGA(0x16, x);
}

static void view_rows(uint8_t scroll)
{
    uint8_t y, x = scroll ? (uint8_t)cam : 0;
    uint16_t at, n = 256 - x;
    uint8_t *to, *from;

    for (y = 0; y < VIEW_LINES; ++y) {
        MAP2(PAGE_ROOM + (y >> 2));
        MAP3(PAGE_L2 + (y >> 5));
        at = (uint16_t)(y & 3) << 11;
        from = IN2 + at + cam;
        to = IN3 + ((uint16_t)(y & 31) << 8);
        sp_dma_copy(from, to + x, n);
        if (x)
            sp_dma_copy(from + n, to, x);
    }
    copper_scroll(x);
}

void view_all(void)
{
    wait_frame();
    view_rows(1);
}

void view_flat(void)
{
    wait_frame();
    sprites_hide();
    view_rows(0);
}

/* --- the sprites ----------------------------------------------------------- *
 *
 * Lowest number on top: the web, the monster, the dragon, the shot, the hero.
 * A thing always has the same sprites and the same patterns. */

#define S_WEB    0
#define S_FOE    4
#define S_BODY   8
#define S_HEAD   14
#define S_SHOT   24
#define S_MAN    28
#define SPRITES  32
#define P_MAN    0              /* patterns of 4 bits */
#define P_FOE    4
#define P_SHOT   8
#define P_HEAD   12
#define P_BODY   22
#define P_WEB    28
#define SLICE_MAN 0
#define SLICE_FOE 1
#define SLICE_SHOT 2
#define SLICE_DRAGON 3

static uint8_t attrs[SPRITES * 5];

/* A figure on the screen: its picture and where it moves in this step. */
typedef struct {
    uint16_t pic;               /* 0: not there */
    int16_t x0, x1;             /* pixels of the room */
    uint8_t y0, y1;
    uint8_t mirror;
    uint8_t first, pattern, slice, most;
    uint8_t wide, high;         /* sprites */
    uint8_t page;               /* patterns to send, or 0 */
    uint16_t off;
    uint16_t sent;              /* the picture that the patterns have */
} figure_t;

static figure_t man_f = { 0, 0, 0, 0, 0, 0, S_MAN, P_MAN, SLICE_MAN, 4 };
static figure_t foe_f = { 0, 0, 0, 0, 0, 0, S_FOE, P_FOE, SLICE_FOE, 4 };
static figure_t shot_f = { 0, 0, 0, 0, 0, 0, S_SHOT, P_SHOT, SLICE_SHOT, 4 };
static figure_t head_f = { 0, 0, 0, 0, 0, 0, S_HEAD, P_HEAD, SLICE_DRAGON, 10 };
static figure_t body_f = { 0, 0, 0, 0, 0, 0, S_BODY, P_BODY, SLICE_DRAGON, 6 };
static figure_t *const figs[] = { &man_f, &foe_f, &shot_f, &head_f, &body_f };
#define FIGS 5

uint16_t drawn, late;           /* for the tests: pictures, and frames with no new one */
static uint8_t man_pal, foe_pal, fresh_view, web_on;

/* 16 colours of the page of the index to a part of the sprite palette. */
static void slice_load(uint8_t slice, uint8_t set)
{
    uint8_t i;
    const uint8_t *p;

    MAP2(PAGE_INDEX);
    p = IN2 + ART_SMALL + 32 * set;
    ZXN_NEXTREG(0x43, 0x20);            /* the first sprite palette */
    ZXN_NEXTREGA(0x40, slice << 4);
    for (i = 32; i; --i)
        ZXN_NEXTREGA(0x44, *p++);
}

static void palette_view(void)
{
    uint16_t i;
    const uint8_t *p;

    MAP2(PAGE_INDEX);
    p = IN2 + ART_PALETTES;
    ZXN_NEXTREG(0x43, 0x10);            /* the first palette of Layer 2 */
    ZXN_NEXTREG(0x40, 0);
    for (i = 512; i; --i)
        ZXN_NEXTREGA(0x44, *p++);
}

static void fig_pic(figure_t *f, uint16_t n)
{
    f->page = 0;
    if (!n || !art_get(n)) {
        f->pic = 0;
        return;
    }
    f->pic = n;
    f->wide = (art.w + 1) >> 1;
    f->high = (art.h + 15) >> 4;
    if (f->sent != n) {
        f->page = ART_PAGE;
        f->off = art.off;
        f->sent = n;
    }
}

static void fig_to(figure_t *f, uint16_t n, uint8_t col, uint8_t y, int8_t dir)
{
    uint8_t was = f->pic != 0;

    f->x0 = f->x1;
    f->y0 = f->y1;
    f->x1 = (int16_t)col * 8;
    f->y1 = y;
    fig_pic(f, n);
    /* mirrored: an odd width has an empty half pattern at its right */
    f->mirror = dir == -1 && f->pic && art.w > 1;
    if (f->mirror && (art.w & 1))
        f->x1 -= 8;
    if (!was || fresh_view || f->x1 - f->x0 > 32 || f->x0 - f->x1 > 32) {
        f->x0 = f->x1;
        f->y0 = f->y1;
    }
}

static void put_attr(uint8_t n, uint16_t x, uint8_t y, uint8_t flags, uint8_t pattern)
{
    uint8_t *a = attrs + (n + (n << 2));

    a[0] = x;
    a[1] = y;
    a[2] = flags | ((x >> 8) & 1);
    a[3] = 0xC0 | (pattern >> 1);
    a[4] = 0x80 | ((pattern & 1) << 6);
}

/* This figure's sprites at a point of the view. */
static void fig_place(figure_t *f, int16_t x, uint8_t y)
{
    uint8_t n = f->first, p = f->pattern, i = f->most, tx, ty, flags = f->slice << 4;
    int16_t sx;

    if (f->pic) {
        if (f->mirror)
            flags |= 8;
        x += 32;
        y += 32;
        for (ty = 0; ty < f->high; ++ty, y += 16)
            for (tx = 0; tx < f->wide; ++tx, ++p, ++n, --i) {
                sx = x + 16 * (f->mirror ? f->wide - 1 - tx : tx);
                if (sx > 16 && sx < 288)
                    put_attr(n, sx, y, flags, p);
                else
                    attrs[n * 5 + 3] = 0x40;
            }
    }
    for (; i; --i, ++n)
        attrs[n * 5 + 3] = 0x40;
}

/* All attributes at once. A hidden sprite has five bytes too. */
static void attrs_send(void) __naked
{
    __asm
    xor a
    ld bc,0x303B
    out (c),a
    ld hl,_attrs
    ld bc,0xA057            ; 160 bytes
    otir
    ret
    __endasm;
}

static void pattern_send(figure_t *f)
{
    if (!f->page)
        return;
    MAP2(f->page);
    sp_spr_4bpp_pattern_upload(f->pattern, f->wide * f->high, IN2 + f->off);
    f->page = 0;
}

void sprites_hide(void)
{
    uint8_t i;

    for (i = 0; i < SPRITES; ++i)
        attrs[i * 5 + 3] = 0x40;
    attrs_send();
}

void view_reset(void)
{
    fresh_view = 1;
}

/* --- what the rules say is on the screen ----------------------------------- */

static uint16_t man_pic(void)
{
    uint8_t f = man.frame & 15;

    if (man_set == SET_FIGHT && f >= 5 && f < 10)
        f += 6;
    else if (man_set == SET_FAR && f >= 5 && f < 8)
        f += 11;
    return ART_HEROES + 19 * (order[0] - 1) + f;
}

/* Two heroes stand a column aside in one frame, because a weapon sticks out. */
static int8_t man_aside(void)
{
    uint8_t no = order[0];

    if (no == 8 && ((far_mode && man.frame == 5) || (!far_mode && fight == FIGHT_ON && man.frame == 8)))
        return man.dir == -1 ? 1 : -1;
    if (no == 5 && !far_mode && fight != FIGHT_ON && man.frame == 7)
        return man.dir == 1 ? 1 : -1;
    return 0;
}

static const struct { uint16_t look, pic; } looks[] = {
    { 0xBEDD, ART_ARROW }, { 0xBEED, ART_SPEAR }, { 0xBFE5, ART_STONE }, { 0xBF65, ART_AXE },
    { 0xBF05, ART_SPARKLE }, { 0xBF35, ART_SPARKLE + 3 }, { 0xC105, ART_SPIT }, { 0xC125, ART_BLOCK }, { 0xC145, ART_BLOCK + 1 }
};

static void figures_now(void)
{
    uint8_t i;
    uint16_t n;

    if (man_pal != order[0]) {
        man_pal = order[0];
        slice_load(SLICE_MAN, man_pal - 1);
    }
    fig_to(&man_f, man_pic(), scroll_x + man_col + man_aside(), man.y, man.dir);
    n = 0;
    if (foe_on) {
        if (foe_cloud) {
            n = ART_CLOUD + ((foe.frame & 15) == 1);
            if (foe_pal != 0xFF)
                slice_load(SLICE_FOE, PAL_SHOTS);
            foe_pal = 0xFF;
        } else {
            n = ART_FOES + 9 * foe_kind + (foe.frame & 15);
            if (foe_pal != foe_kind + 1) {
                foe_pal = foe_kind + 1;
                slice_load(SLICE_FOE, PAL_FOE + foe_kind);
            }
        }
    } else if (room == LAST_ROOM && breath) {
        n = ART_DRAGON + 5 + (foe.frame & 7);
        if (foe_pal != 0xFE)
            slice_load(SLICE_FOE, PAL_DRAGON);
        foe_pal = 0xFE;
    }
    fig_to(&foe_f, n, foe.x, FLOOR_Y, foe.dir);
    web_on = foe_on && foe_web && !foe_cloud;
    n = 0;
    if (shot_on)
        for (i = 0; i < sizeof looks / sizeof *looks; ++i)
            if (looks[i].look == shot_look) {
                n = looks[i].pic + shot.frame;
                break;
            }
    fig_to(&shot_f, n, shot.x, shot.y, shot.dir);
    n = room == LAST_ROOM && dragon && scroll_x >= 0x23;
    fig_to(&head_f, n ? ART_DRAGON - 1 + (dragon_frame ? dragon_frame : 1) : 0, 0x44, 40, 1);
    fig_to(&body_f, n ? ART_DRAGON + 4 : 0, 0x47, 72, 1);
}

static int16_t between(int16_t a, int16_t b, uint8_t now, uint8_t all)
{
    int16_t d = b - a;

    if (!d || now >= all)
        return b;
    return a + d * now / all;
}

static void place_all(uint8_t now, uint8_t all)
{
    uint8_t i, k;
    figure_t *f;
    int16_t x;

    for (i = 0; i < FIGS; ++i) {
        f = figs[i];
        x = 0;
        if (f->pic)
            x = between(f->x0, f->x1, now, all) - cam;
        fig_place(f, x, (uint8_t)between(f->y0, f->y1, now, all));
        if (f != &foe_f)
            continue;
        for (k = 0; k < 4; ++k)
            if (web_on && x > -32 && x < 256)
                put_attr(S_WEB + k, x + 32 + 16 * (k & 1), FLOOR_Y + 32 + 8 * (k & 2), SLICE_SHOT << 4, P_WEB);
            else
                attrs[(S_WEB + k) * 5 + 3] = 0x40;
    }
}

/* Shows what the last pass did, in `steps` fiftieths of a second: the view and
 * the figures glide from where they were. */
void *view_step(void *steps)
{
    static uint8_t last, over;  /* the end of the last glide, and the time after it */
    uint16_t all = (uint8_t)(uint16_t)steps * 6, t, want, to = (uint16_t)scroll_x * 8, from = cam;
    uint8_t now, i;

    if (things_moved) {
        i = man.x > 2 ? man.x - 2 : 0;
        room_draw(i, i + 8 < room_w ? i + 8 : room_w - 1);
        if (shot.x < room_w && shot.x > 1)
            room_draw(shot.x - 1, shot.x + 3 < room_w ? shot.x + 3 : room_w - 1);
        things_moved = 0;
        view_all();
    }
    figures_now();
    if (fresh_view)
        from = to;
    /* A pass at 60 Hz does not end with a frame: the next one begins with the rest.
     * After a longer stop, such as the menu, the clock starts again. */
    now = ticks;
    if (fresh_view || (uint8_t)(now - last) > 30) {
        last = now;
        over = 0;
    }
    t = over;
    do {
        want = between(from, to, t, all);
        place_all(t, all);
        wait_frame();
        attrs_send();
        while (cam < want) {
            col_from = cam + 256;
            col_x = cam;
            column();
            ++cam;
        }
        while (cam > want) {
            --cam;
            col_from = cam;
            col_x = cam;
            column();
        }
        if ((uint8_t)cam != scroll_now)
            copper_scroll(cam);
        for (i = 0; i < FIGS; ++i)
            pattern_send(figs[i]);
        now = ticks;
        ++drawn;
        if ((uint8_t)(now - last) > 6)
            ++late;
        t += (uint8_t)(now - last);
        last = now;
    } while (t < all);
    over = t - all;
    fresh_view = 0;
    return 0;
}

void *view_things(void)
{
    room_draw(0, room_w - 1);
    things_moved = 0;
    view_all();
    return 0;
}

/* A new room. */
void *view_room(void)
{
    sprites_hide();
    room_draw(0, room_w - 1);
    cam = (uint16_t)scroll_x * 8;
    view_all();
    things_moved = 0;
    fresh_view = 1;
    return 0;
}

void *fall_step(void)
{
    uint8_t y = man.y;

    ZXN_NEXTREG(0x1C, 0x02);            /* he goes behind the floor */
    ZXN_NEXTREG(0x19, 0);
    ZXN_NEXTREG(0x19, 255);
    ZXN_NEXTREG(0x19, 0);
    ZXN_NEXTREG(0x19, 95);
    view_step((void *)9);
    if (y >= FLOOR_Y + 40) {
        fig_pic(&man_f, 0);
        place_all(1, 1);
        wait_frame();
        attrs_send();
        ZXN_NEXTREG(0x1C, 0x02);
        ZXN_NEXTREG(0x19, 0);
        ZXN_NEXTREG(0x19, 255);
        ZXN_NEXTREG(0x19, 0);
        ZXN_NEXTREG(0x19, 103);
    }
    return 0;
}

void *flash_view(void *times)
{
    uint8_t n = (uint8_t)(uint16_t)times;

    for (; n; --n) {
        wait_steps(12);
        ZXN_NEXTREG(0x69, 0x00);
        wait_steps(2);
        ZXN_NEXTREG(0x69, 0x80);
    }
    return 0;
}

/* The web of a spell is a pattern of 8 x 8 in the original. */
static void web_make(void)
{
    static uint8_t p[128];
    uint8_t x, y, b;

    for (y = 0; y < 16; ++y) {
        b = orig(0x913F + (y & 7));
        for (x = 0; x < 16; ++x)
            if (b & (0x80 >> (x & 7)))
                p[y * 8 + (x >> 1)] |= x & 1 ? 0x0F : 0xF0;
            else
                p[y * 8 + (x >> 1)] |= x & 1 ? 0x03 : 0x30;
    }
    sp_spr_4bpp_pattern_upload(P_WEB, 1, p);
}

/* The hardware for play. The panel is drawn, and the view is still empty. */
void *play_start(void)
{
    uint8_t i;

    ZXN_NEXTREG(0x69, 0x00);
    sprites_hide();
    palette_view();
    ZXN_NEXTREG(0x4B, 3);
    slice_load(SLICE_SHOT, PAL_SHOTS);
    slice_load(SLICE_DRAGON, PAL_DRAGON);
    web_make();
    man_pal = foe_pal = 0;
    for (i = 0; i < FIGS; ++i)
        figs[i]->sent = figs[i]->pic = 0;
    ZXN_NEXTREG(0x1C, 0x02);
    ZXN_NEXTREG(0x19, 0);
    ZXN_NEXTREG(0x19, 255);
    ZXN_NEXTREG(0x19, 0);
    ZXN_NEXTREG(0x19, 103);
    ZXN_NEXTREG(0x15, 0x41);            /* sprites on, the lowest number on top, SLU */
    sp_copper_mode(SP_COPPER_STOP);
    copper_scroll(0);
    sp_copper_mode(SP_COPPER_FRAME);
    panel_draw();
    ZXN_NEXTREG(0x69, 0x80);
    return 0;
}
