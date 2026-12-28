#ifndef PLAYER_H
#define PLAYER_H
#include <stdint.h>
#define SND_BYTES 0x9A0
extern uint8_t snd[SND_BYTES];
void ay_out(uint8_t reg, uint8_t value);
void player_reset(void);
void player_effect(uint8_t n);
void player_tune(uint8_t n);
void player_turn(void);
#endif
