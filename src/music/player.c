/* Plays the original's tune and effects, from its own data. It runs 50 times a
 * second, from the interrupt. Also built on the desktop, where test/sound
 * compares the registers with the original's. */
#include <stdint.h>
#include <string.h>
#include "player.h"

/* The original's player and its data are at 0xA000. The data is copied here,
 * because an interrupt must not change the pages of the program. */
uint8_t snd[SND_BYTES];
#define S(a) snd[(uint16_t)(a) - 0xA000]
#define SW(a) (S(a) | (uint16_t)S((a) + 1) << 8)

#define VOICES   0xA3DC         /* 18 bytes each: masks for the mixer */
#define PARTS    0xA039         /* 21 bytes each: the first is a base */
#define EFFECTS  0xA8D9         /* 13 bytes: an instrument, a period, a length */
#define TONES    0xA887         /* the instruments of the tune, 10 bytes */
#define NOTES    0xA331
#define TUNES    0xA875
#define PATTERN_LOW  0xA86B
#define PATTERN_HIGH 0xA870
#define CHORDS   0xA8B1

/* The bytes of an instrument. */
#define I_ATTACK  0
#define I_DECAY   1
#define I_LEVEL   2             /* where the decay ends */
#define I_RELEASE 3
#define I_PEAK    4
#define I_WAIT    5             /* before the pitch moves. 0xFF: it never does */
#define I_SWING   6             /* steps before the pitch turns back */
#define I_SLIDE   7
#define I_FLAGS   9
#define F_TONE    0x01
#define F_NOISE   0x02
#define F_SHAPE   0x04          /* the chip's own envelope */
#define F_EFFECT  0x80          /* an effect has this voice */

typedef struct {
    uint8_t stage, volume, left, wait, swing, flags;
    uint16_t period, bend, slide, tone;
} voice_t;

typedef struct {
    uint16_t order, pattern, at, tone, chord;
    uint8_t base, repeat, shift, ended, left, on, note, chord_no, chord_left, chord_steps, state;
} part_t;

static voice_t voice[3];
static part_t part[3];
static uint8_t mixer, tones[24], playing;

static void silence(void)
{
    uint8_t i;

    mixer |= 0x3F;
    ay_out(7, mixer);
    for (i = 8; i < 13; ++i)
        ay_out(i, i == 11);
    for (i = 0; i < 3; ++i) {
        voice[i].volume = 0;
        voice[i].flags = 0;
    }
}

void player_reset(void)
{
    playing = 0;
    mixer = S(0xA3DB);
    silence();
}

/* A sound begins on voice v. */
static void begin(uint8_t v, uint16_t tone, uint16_t period, uint8_t left)
{
    voice_t *c = &voice[v];
    uint16_t m = VOICES + 18 * v;
    uint8_t s = S(tone + I_SWING) & 0x7F;

    c->tone = tone;
    c->period = period;
    c->left = left;
    c->wait = S(tone + I_WAIT);
    s >>= 1;
    c->swing = s ? s : 1;
    c->slide = SW(tone + I_SLIDE);
    c->bend = 0;
    c->flags = S(tone + I_FLAGS);
    mixer |= S(m + 2);
    if (c->flags & F_TONE)
        mixer &= S(m);
    if (c->flags & F_NOISE)
        mixer &= S(m + 1);
    if (!(c->flags & F_SHAPE)) {
        c->stage = 0;
        return;
    }
    ay_out(13, S(tone + I_ATTACK));
    ay_out(11, S(tone + I_PEAK));
    ay_out(12, 0);
    c->volume = 0xFF;
}

void player_effect(uint8_t n)
{
    uint16_t e = EFFECTS + 13 * n;

    begin(0, e, SW(e + 10), S(e + 12));
    voice[0].flags |= F_EFFECT;
}

/* --- a voice --------------------------------------------------------------- */

static void end(uint8_t v)
{
    voice[v].volume = 0;
    mixer |= S(VOICES + 18 * v + 2);
    voice[v].flags &= ~F_EFFECT;
}

static void bend(voice_t *c)
{
    uint8_t s;

    if (c->wait == 0xFF || (c->wait && --c->wait))
        return;
    c->bend += c->slide;
    if (--c->swing)
        return;
    s = S(c->tone + I_SWING);
    if (!s)
        return;
    if (s & 0x80) {
        c->wait = 0xFF;
        return;
    }
    c->swing = s;
    c->slide = -c->slide;
}

static void voice_turn(uint8_t v)
{
    voice_t *c = &voice[v];
    uint8_t off = S(VOICES + 18 * v + 2), a;
    uint16_t t = c->tone;

    if ((mixer & off) == off)
        return;
    if (c->left && c->left != 0xFF)
        --c->left;
    bend(c);
    if (c->flags & F_SHAPE) {
        if (!c->left)
            end(v);
        return;
    }
    switch (c->stage) {
    case 0:
        a = c->volume + S(t + I_ATTACK);
        if (a >= S(t + I_PEAK)) {
            a = S(t + I_PEAK);
            c->stage = 1;
        }
        c->volume = a;
        break;
    case 1:
        a = c->volume + S(t + I_DECAY);
        if ((a & 0x80) || a < S(t + I_LEVEL)) {
            a = S(t + I_LEVEL);
            c->stage = 2;
        }
        c->volume = a;
        break;
    case 2:
        if (!c->left)
            c->stage = 3;
        break;
    default:
        a = c->volume + S(t + I_RELEASE);
        if (a & 0x80)
            end(v);
        else
            c->volume = a;
    }
}

static void voices_turn(void)
{
    uint8_t v, noise = 0;
    uint16_t p;

    if ((mixer & 0x3F) == 0x3F)
        return;
    for (v = 0; v < 3; ++v)
        voice_turn(v);
    ay_out(7, mixer);
    for (v = 0; v < 3; ++v) {
        p = voice[v].period + voice[v].bend;
        if (voice[v].flags & F_NOISE)
            noise = p;
        ay_out(2 * v, p);
        ay_out(2 * v + 1, p >> 8);
    }
    ay_out(6, noise >> 3 | noise << 5);
    for (v = 0; v < 3; ++v)
        ay_out(8 + v, voice[v].volume >> 3);
}

/* --- the tune -------------------------------------------------------------- */

void player_tune(uint8_t n)
{
    uint8_t i, k;
    part_t *p;

    player_reset();
    for (i = 0, k = 0; i < 24; ++i, k += 10) {
        if (k == 80)
            k = 0;
        tones[i] = k;
    }
    for (i = 0; i < 3; ++i) {
        p = &part[i];
        memset(p, 0, sizeof *p);
        p->base = S(PARTS + 21 * i);
        p->order = SW(TUNES + 6 * n + 2 * i);
        p->ended = p->on = 0xFF;
        p->repeat = p->left = 1;
        p->tone = TONES;
    }
    playing = 1;
}

static void note_period(uint8_t v, uint8_t note)
{
    voice[v].period = SW(NOTES + 2 * (note & 0x7F));
}

static void chord_turn(uint8_t v)
{
    part_t *p = &part[v];
    uint8_t a;

    if ((voice[v].flags & F_EFFECT) || !(p->state & 0x80))
        return;
    if (!(p->state & 0x3F)) {
        p->state &= 0x7F;
        return;
    }
    if (!(p->state & 0x40)) {
        if (--p->chord_left)
            return;
        if (--p->chord_steps) {
            a = S(++p->chord);
            p->chord_left = a & 7;
            note_period(v, p->note + (a >> 3));
            return;
        }
    }
    p->chord = CHORDS + (uint8_t)(p->state << 3);
    a = S(p->chord);
    if (!(a & 0x80) && !(p->state & 0x40)) {
        p->chord_steps = 1;
        return;
    }
    p->state &= ~0x40;
    p->chord_left = (a >> 3) & 7;
    p->chord_steps = (a & 7) + 1;
    note_period(v, p->note);
}

/* One command of a pattern. */
static void command(part_t *p)
{
    uint8_t a = S(p->at);

    if (a < 0x88) {
        p->tone = TONES + tones[(a & 7) + p->base];
        ++p->at;
    } else if (a == 0xFF)
        p->ended = 0xFF;
    else if (a < 0xC0) {
        p->chord_no = a & 15;
        ++p->at;
    } else
        p->at += a == 0xC2 ? 1 : 4;
}

/* The next pattern of the order. Returns 0 at the end of the tune. */
static uint8_t next_pattern(part_t *p)
{
    uint8_t a;

    p->repeat = 1;
    while ((a = S(p->order)) >= 0x80) {
        ++p->order;
        if (a == 0xFE)
            p->shift = S(p->order++);
        else if (a == 0xFF) {
            p->on = 0;
            --p->order;
            return 0;
        } else if (a < 0xC0)
            p->repeat = a & 0x1F;
        else
            tones[(a & 7) + p->base] = S(p->order++);
    }
    ++p->order;
    p->at = p->pattern = S(PATTERN_LOW + a) | (uint16_t)S(PATTERN_HIGH + a) << 8;
    return 1;
}

static void part_turn(uint8_t v)
{
    part_t *p = &part[v];
    uint8_t a, more = p->ended;
    uint16_t period;

    chord_turn(v);
    for (;;) {
        if (more) {
            if (--p->repeat)
                p->at = p->pattern;
            else if (!next_pattern(p))
                return;
            p->ended = 0;
        }
        if (--p->left) {
            if (S(p->at) >= 0x80)
                command(p);
            return;
        }
        for (;;) {
            a = S(p->at);
            if (a < 0x80)
                break;
            command(p);
            if (p->ended)
                break;
        }
        if (a < 0x80)
            break;
        more = 1;
        p->left = 1;
    }
    ++p->at;
    if (a == 0x7F) {
        p->left = S(p->at++);
        return;
    }
    if (a == 0x7E) {
        period = SW(p->at);
        p->at += 2;
    } else {
        p->note = a + p->shift + 12;
        period = SW(NOTES + 2 * (p->note & 0x7F));
    }
    p->state = p->chord_no | 0xC0;
    p->left = S(p->at++);
    if (!(voice[v].flags & F_EFFECT))
        begin(v, p->tone, period, p->left);
}

void player_turn(void)
{
    uint8_t v;

    voices_turn();
    if (!playing)
        return;
    if (!(part[0].on | part[1].on | part[2].on)) {
        if ((mixer & 0x3F) == 0x3F)
            playing = 0;
        return;
    }
    for (v = 0; v < 3; ++v)
        part_turn(v);
}
