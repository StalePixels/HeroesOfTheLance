#include "../../src/music/player.h"
uint8_t regs[16]; int writes; void ay_out(uint8_t r,uint8_t v){ regs[r&15]=v; writes++; if(r==13) regs[14]++; }
