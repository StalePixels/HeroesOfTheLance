/* The sound of the program: the player, and the chip. */
#include <stdint.h>
#include "game/game.h"
#include "rules/rules.h"
#include "player.h"

__sfr __banked __at 0xFFFD ay_select;
__sfr __banked __at 0xBFFD ay_data;

void ay_out(uint8_t reg, uint8_t value)
{
    ay_select = reg;
    ay_data = value;
}

void *sound_reset(void)
{
    uint16_t i;

    for (i = 0; i < SND_BYTES; ++i)
        snd[i] = orig(0xA000 + i);
    player_reset();
    return 0;
}

void *tune_start(void)
{
    sound_reset();
    player_tune(0);
    return 0;
}

void *sound_effect(void *n)
{
    player_effect((uint8_t)(uint16_t)n);
    return 0;
}

/* From the interrupt. */
void *sound_tick(void)
{
    static uint8_t sixth;

    if (fast_video && ++sixth == 6) {
        sixth = 0;
        return 0;
    }
    player_turn();
    return 0;
}
