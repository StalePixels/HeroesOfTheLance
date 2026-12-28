/* What the rules need from the program, for the comparison on the desktop. */
#include <string.h>
#include "../../src/rules/rules.h"
uint8_t mem_main[65536], mem_bank[8][16384];
uint8_t dice[4096]; int dice_n, dice_at, dice_over;
int texts, last_text;
uint8_t orig(uint16_t a) { return mem_main[a]; }
uint16_t orig_word(uint16_t a) { return mem_main[a] | mem_main[(uint16_t)(a + 1)] << 8; }
uint8_t orig_bank(uint8_t b, uint16_t a) { return mem_bank[b][a & 16383]; }
uint8_t random_byte(void) { if (dice_at >= dice_n) { ++dice_over; return 0; } return dice[dice_at++]; }
void show_text(uint16_t t) { ++texts; last_text = t; }
void show_fall(void) {}
void show_dead(uint8_t p) { (void)p; }
void show_flash(uint8_t n) { (void)n; }
void show_order(void) {}
void show_half(void) {}
