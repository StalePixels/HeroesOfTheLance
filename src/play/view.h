#ifndef VIEW_H
#define VIEW_H
#include <stdint.h>

/* The colours of the program in the set `view`. */
#define C_BLACK 248
#define C_WHITE 249
#define C_PAPER 250
#define C_SHADE 251
#define C_RED   252
#define C_BLUE  253
#define C_DARK_GREEN 254
#define C_GREEN 255
#define C_CLEAR 227

#define VIEW_LINES 104

/* view.c */
void view_all(void);            /* the view again, from the room */
void view_flat(void);           /* the same with no scroll, for a text over it */
void sprites_hide(void);
void view_reset(void);          /* the next step does not glide */

/* text.c: a text of the original at a Spectrum screen address */
#define ON_PAPER 0              /* what is behind stays */
uint16_t text_at(uint16_t text, uint16_t where, uint8_t ink);
void text_chars(const uint8_t *s, uint16_t where, uint8_t ink);
void box(uint8_t x, uint8_t y, uint8_t w, uint8_t h, uint8_t colour);
void paper_only(void);          /* the paper, over whatever is there */
void paper(void);               /* the menu's paper over the view */
extern uint8_t text_back;       /* a colour behind the letters, or ON_PAPER */

/* panel.c */
void face(uint8_t place, uint8_t bright);
#endif
