#ifndef FRONT_H
#define FRONT_H
#include <stdint.h>
uint16_t unscramble(uint8_t page, uint16_t off, uint16_t len, uint8_t forward, uint8_t backward, uint8_t key);
void *compose(void);
void compose_portrait(uint8_t page, uint16_t at, uint8_t w);
uint8_t portrait_load(uint8_t n);       /* our mask of portrait n, from the NEX */
#endif
