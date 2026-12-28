/* What stays in main memory: the original's bytes, time, keys, and the calls
 * from one bank to another. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>
#include <z80.h>
#include "game.h"
#include "rules/rules.h"

__sfr __banked __at 0xFEFE row_shift;
__sfr __banked __at 0xFDFE row_a;
__sfr __banked __at 0xFBFE row_q;
__sfr __banked __at 0xF7FE row_1;
__sfr __banked __at 0xEFFE row_0;
__sfr __banked __at 0xDFFE row_p;
__sfr __banked __at 0xBFFE row_enter;
__sfr __banked __at 0x7FFE row_space;

volatile uint8_t ticks, frames;
uint8_t fast_video, file_result, sound_on;
art_t art;
static uint16_t dice = 0x0571;

void files_on(void)
{
    ZXN_NEXTREG(0x52, 10);
    ZXN_NEXTREG(0x53, 11);
}

/* --- the original's memory ------------------------------------------------ */

uint8_t orig(uint16_t at)
{
    MAP2(PAGE_MAIN - 3 + (uint8_t)(at >> 13));
    return IN2[at & 0x1FFF];
}

uint16_t orig_word(uint16_t at)
{
    uint8_t low = orig(at);

    return low | (uint16_t)orig(at + 1) << 8;
}

uint8_t orig_bank(uint8_t bank, uint16_t at)
{
    static const uint8_t first[8] = { 0, PAGE_P1, 0, PAGE_P3, PAGE_P4, 0, PAGE_P6, PAGE_P7 };

    MAP2(first[bank] + ((uint8_t)(at >> 13) & 1));
    return IN2[at & 0x1FFF];
}

uint8_t intro_byte(uint16_t at)
{
    MAP2(PAGE_INTRO - 3 + (uint8_t)(at >> 13));
    return IN2[at & 0x1FFF];
}

uint8_t art_get(uint16_t n)
{
    MAP2(PAGE_INDEX);
    art = ((art_t *)IN2)[n];
    return art.page;
}

/* The original's formula. It has the refresh register in it.
 *
 *     h = R + (dice >> 8) + (uint8_t)dice;
 *     dice = (h << 8 | (uint8_t)dice) + 0x3DB5;
 *     dice = (dice & 0xFF00) | (uint8_t)(dice + h);
 *     return dice >> 8;
 */
uint8_t random_byte(void) __naked
{
    __asm
    ld de,(_dice)
    ld a,e
    add a,d
    ld d,a
    ld a,r
    add a,d
    ld h,a
    ld l,e
    ld bc,0x3DB5
    add hl,bc
    add a,l
    ld d,h
    ld e,a
    ld (_dice),de
    ld l,h
    ret
    __endasm;
}

/* --- time ----------------------------------------------------------------- */

/* From the frame interrupt. */
void frame_isr(void)
{
    ++frames;
    ticks += fast_video ? 5 : 6;
    if (sound_on)
        sp_far16(sound_tick, BANK_SOUND);
}

void wait_frame(void)
{
    uint8_t f = frames;

    while (f == frames)
        intrinsic_halt();
}

void wait_steps(uint16_t n)
{
    uint16_t t = 0;
    uint8_t last = ticks, now;

    n *= 6;
    while (t < n) {
        wait_frame();
        now = ticks;
        t += (uint8_t)(now - last);
        last = now;
    }
}

/* --- keys ----------------------------------------------------------------- */

uint8_t keys_now(void)
{
    uint8_t k = 0, r;

    r = row_0;                  /* 0, 9, 8, 7, 6: a Sinclair joystick */
    if (!(r & 1)) k |= K_FIRE;
    if (!(r & 2)) k |= K_UP;
    if (!(r & 4)) k |= K_DOWN;
    if (!(r & 8)) k |= K_RIGHT;
    if (!(r & 16)) k |= K_LEFT;
    if (!(row_q & 1)) k |= K_UP;
    if (!(row_a & 1)) k |= K_DOWN;
    r = row_p;
    if (!(r & 1)) k |= K_RIGHT;
    if (!(r & 2)) k |= K_LEFT;
    if (!(row_enter & 4)) k |= K_FIRE;
    return k;
}

uint8_t menu_key(void)
{
    return ~row_space & 0x1F;
}

uint8_t any_key(void)
{
    return ~(row_shift & row_a & row_q & row_1 & row_0 & row_p & row_enter & row_space) & 0x1F;
}

void wait_fire(void)
{
    while (keys_now() & K_FIRE)
        wait_frame();
    while (!(keys_now() & K_FIRE))
        wait_frame();
}

/* --- from bank to bank ---------------------------------------------------- */

void bank_call(void *(*fn)(void), uint8_t page)
{
    sp_far16(fn, page);
}

void bank_call_n(void *(*fn)(void *), uint16_t n, uint8_t page)
{
    sp_far16_ptr(fn, (void *)n, page);
}

uint8_t menu_a, menu_b, menu_list[10];

uint8_t ask(uint8_t op, uint8_t a, uint8_t b)
{
    menu_a = a;
    menu_b = b;
    return (uint8_t)(uint16_t)sp_far16_ptr(far_menu, (void *)(uint16_t)op, BANK_RULES);
}

/* What the rules ask for while a pass runs. */
void show_text(uint16_t text)
{
    bank_call_n(text_box, text, BANK_PLAY);
}

void show_fall(void)
{
    bank_call(fall_step, BANK_PLAY);
}

void show_dead(uint8_t place)
{
    bank_call_n(face_dead, place, BANK_PLAY);
}

void show_flash(uint8_t times)
{
    bank_call_n(flash_view, times, BANK_PLAY);
}

void show_order(void)
{
    bank_call(panel_draw, BANK_PLAY);
}
