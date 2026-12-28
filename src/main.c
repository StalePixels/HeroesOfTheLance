/* Start-up, then the game. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>

#include "irq/irq.h"
#include "spooge.h"
#include "game/game.h"
#include "rules/rules.h"

/* The interrupt vectors, on a 32-byte boundary. */
static uint8_t vectors[64];
orig_read_t disk_request;

extern void frame_isr(void);

/* How long a pass takes, in fiftieths of a second, from the original. */
#define STEPS_STILL  13
#define STEPS_SCROLL 9
#define STEPS_RUN    7

static uint8_t scrolled_from;
uint8_t playing;                /* 1 in the game, for the tests */
uint16_t passes;
uint8_t ended;                  /* the last ending, E_LOST and on */

static void glide(uint8_t steps)
{
    uint8_t i;

    for (i = 0; i < sounds_n; ++i) {
        intrinsic_di();         /* the interrupt runs the same player */
        bank_call_n(sound_effect, sounds[i], BANK_SOUND);
        intrinsic_ei();
    }
    sounds_n = 0;
    bank_call(panel_turn, BANK_PLAY);
    bank_call_n(view_step, steps, BANK_PLAY);
    scrolled_from = scroll_x;
}

/* Between the two halves of a run. */
void show_half(void)
{
    glide(STEPS_RUN);
}

static void play(void)
{
    bank_call(far_start, BANK_RULES);
    bank_call(play_start, BANK_PLAY);
    bank_call(view_room, BANK_PLAY);
    playing = 1;
    for (;;) {
        if (restart) {
            if (event >= E_LOST) {
                ended = event;
                bank_call_n(ending_run, event, BANK_PLAY);
                return;
            }
            if (event == E_ROOM)
                bank_call(view_room, BANK_PLAY);
            bank_call(far_begin, BANK_RULES);
            if (restart)
                continue;
        }
        keys = keys_now();
        if (menu_key() && !jump) {
            bank_call(menu_run, BANK_PLAY);
            continue;
        }
        bank_call(far_pass, BANK_RULES);
        ++passes;
        if (event >= E_ROOM)
            continue;
        glide(running ? STEPS_RUN : scroll_x != scrolled_from ? STEPS_SCROLL : STEPS_STILL);
    }
}

int main(void)
{
    intrinsic_di();
    ZXN_NEXTREG(REG_TURBO_MODE, 0x03);      /* 28 MHz */
    sp_far8(boot_run, SPO_PAGE_BOOT);
    bank_call(load_all, BANK_FRONT);
    fast_video = sp_video_is_60hz();
    sp_irq_im2_on((void *)(((uint16_t)vectors + 31) & 0xFFE0), frame_isr);
    if (file_result)
        for (;;)
            ;
    bank_call(intro_run, BANK_FRONT);
    bank_call(sound_reset, BANK_SOUND);
    sound_on = 1;
    for (;;)
        play();
}
