/* A game on the card, beside the NEX. */
#include <stdint.h>
#include <arch/zxn/esxdos.h>
#include "game/game.h"
#include "rules/rules.h"
#include "front.h"

static const char name[] = "HeroesOfTheLance.sav";
#define MARK 0x4C48

typedef struct { void *at; uint16_t n; } part_t;
static const part_t parts[] = {
    { heroes, sizeof heroes }, { order, HEROES }, { kills, sizeof kills }, { things, sizeof things },
    { foes, sizeof foes }, { traps_gone, sizeof traps_gone }, { &room, 1 }, { &level, 1 }, { &man.x, 1 }, { &staff, 1 }, { &magius, 1 }, { &dragon, 1 }, { &man.dir, 1 }
};
#define PARTS (sizeof parts / sizeof *parts)

void *game_save(void)
{
    static uint16_t mark;
    uint8_t f, i;

    files_on();
    mark = MARK;
    file_result = 1;
    f = esx_f_open(name, ESX_MODE_W | ESX_MODE_OPEN_CREAT_TRUNC);
    if (f == 0xFF)
        return 0;
    file_result = esx_f_write(f, &mark, 2) != 2;
    for (i = 0; i < PARTS && !file_result; ++i)
        file_result = esx_f_write(f, parts[i].at, parts[i].n) != parts[i].n;
    esx_f_close(f);
    return 0;
}

void *game_load(void)
{
    static uint16_t mark;
    uint8_t f, i;

    files_on();
    file_result = 1;
    f = esx_f_open(name, ESX_MODE_R | ESX_MODE_OPEN_EXIST);
    if (f == 0xFF)
        return 0;
    mark = 0;
    file_result = esx_f_read(f, &mark, 2) != 2 || mark != MARK;
    for (i = 0; i < PARTS && !file_result; ++i)
        file_result = esx_f_read(f, parts[i].at, parts[i].n) != parts[i].n;
    esx_f_close(f);
    return 0;
}
