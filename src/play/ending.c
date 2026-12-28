/* The three endings. */
#include <stdint.h>
#include "game/game.h"
#include "rules/rules.h"
#include "view.h"

#define TXT_TOTAL  0xCF7A
#define TXT_ZEROS  0xCF8D
#define TXT_FIGURES 0x4854

void *ending_run(void *what)
{
    static const uint16_t texts[3] = { 0xCF36, 0xCF0E, 0xCF57 };
    static const uint16_t bonus[3] = { 0, 12000, 2000 };
    static uint8_t digits[6];
    uint8_t n = (uint8_t)(uint16_t)what - E_LOST, i;
    uint16_t v, t;

    bank_call_n(far_score, bonus[n], BANK_RULES);
    v = points;
    paper();
    t = text_at(texts[n], 0x4049, C_DARK_GREEN);
    text_at(t, 0x4089, C_DARK_GREEN);
    text_at(TXT_TOTAL, 0x40C9, C_DARK_GREEN);
    text_at(TXT_ZEROS, 0x4849, C_RED);
    for (i = 5; i; --i) {
        digits[i - 1] = '0' + v % 10;
        v /= 10;
    }
    digits[5] = 0xFF;
    text_back = C_PAPER;
    text_chars(digits, TXT_FIGURES, C_RED);
    text_back = ON_PAPER;
    wait_steps(60);
    wait_fire();
    return 0;
}
