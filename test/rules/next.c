/* The part of a ZX Spectrum Next that runs our compiled rules: the pages, the
 * NextRegs of the MMU, and the Next's own instructions that zsdcc uses. */
#include <string.h>
#include "z80.c"
uint8_t pages[256][8192], mmu[8], regs[256];
static z80 c;
uint8_t dice[4096]; int dice_n, dice_at, dice_over, dice_pc = -1, steps_max = 4000000;
static uint8_t rd8(void *u, uint16_t a) { (void)u; return pages[mmu[a >> 13]][a & 8191]; }
static void wr8(void *u, uint16_t a, uint8_t v) { (void)u; pages[mmu[a >> 13]][a & 8191] = v; }
static uint8_t in8(z80 *z, uint8_t p) { (void)z; (void)p; return 0xFF; }
static uint8_t sel;
int result;
static void nextreg(uint8_t r, uint8_t v) { regs[r] = v; if (r >= 0x50 && r < 0x58) mmu[r & 7] = v; }
static uint8_t in16(z80 *z, uint8_t lo) { (void)lo; return z->b == 0x25 ? (sel >= 0x50 && sel < 0x58 ? mmu[sel & 7] : regs[sel]) : 0xFF; }
static void out8(z80 *z, uint8_t p, uint8_t v) { if (p == 0x3B) { if (z->b == 0x24) sel = v; else if (z->b == 0x25) nextreg(sel, v); } }
static uint16_t hl(void) { return c.h << 8 | c.l; }
static void set(uint8_t *h, uint8_t *l, uint16_t v) { *h = v >> 8; *l = v; }
/* Returns the address of an instruction that this does not know, or 0. */
int next_call(int pc, const uint8_t *args, int n_args)
{
    memset(&c, 0, sizeof c); z80_init(&c);
    c.read_byte = rd8; c.write_byte = wr8; c.port_in = in16; c.port_out = out8; (void)in8;
    c.sp = 0xBFDE - n_args - 2; wr8(0, c.sp, 0); wr8(0, c.sp + 1, 0); c.pc = pc; result = 0;
    for (int i = 0; i < n_args; ++i) wr8(0, c.sp + 2 + i, args[i]);
    for (int n = 0; c.pc != 0; ++n) {
        if (n > steps_max) return -1;
        if (c.pc == dice_pc) {
            if (dice_at < dice_n) c.l = dice[dice_at++]; else { ++dice_over; c.l = 0; }
            c.pc = rd8(0, c.sp) | rd8(0, c.sp + 1) << 8; c.sp += 2; continue;
        }
        if (rd8(0, c.pc) == 0xED) {
            uint8_t op = rd8(0, c.pc + 1), a = rd8(0, c.pc + 2), b = rd8(0, c.pc + 3); uint16_t v; int len = 2;
            switch (op) {
            case 0x91: nextreg(a, b); len = 4; break;
            case 0x92: nextreg(a, c.a); len = 3; break;
            case 0x23: c.a = c.a << 4 | c.a >> 4; break;
            case 0x27: v = c.a & a; c.zf = !v; c.sf = v >> 7; c.cf = 0; len = 3; break;
            case 0x28: set(&c.d, &c.e, (c.b & 31) > 15 ? 0 : (c.d << 8 | c.e) << (c.b & 31)); break;
            case 0x2A: set(&c.d, &c.e, (c.b & 31) > 15 ? 0 : (uint16_t)(c.d << 8 | c.e) >> (c.b & 31)); break;
            case 0x30: set(&c.d, &c.e, c.d * c.e); break;
            case 0x31: set(&c.h, &c.l, hl() + c.a); break;
            case 0x32: set(&c.d, &c.e, (c.d << 8 | c.e) + c.a); break;
            case 0x33: set(&c.b, &c.c, (c.b << 8 | c.c) + c.a); break;
            case 0x34: set(&c.h, &c.l, hl() + (b << 8 | a)); len = 4; break;
            case 0x35: set(&c.d, &c.e, (c.d << 8 | c.e) + (b << 8 | a)); len = 4; break;
            case 0x36: set(&c.b, &c.c, (c.b << 8 | c.c) + (b << 8 | a)); len = 4; break;
            case 0x8A: c.sp -= 2; wr8(0, c.sp, b); wr8(0, c.sp + 1, a); len = 4; break;
            default: len = 0;
                if (!((op >= 0x40 && op < 0x7E) || (op & 0xE4) == 0xA0)) return c.pc;
            }
            if (len) { c.pc += len; continue; }
        }
        z80_step(&c);
    }
    result = hl();
    return 0;
}
