/* Brings everything from the card: the blocks of the original's disk, and our
 * pictures from the end of the NEX. */
#include <stdint.h>
#include "file/file.h"
#include "spooge.h"
#include "game/game.h"
#include "front.h"

/* The blocks: the first sector as track * 9 + sector, the bytes, what undoes
 * the scrambling, the sum, and the place in RAM. */
typedef struct {
    uint16_t sector, len;
    uint8_t forward, backward, key;
    uint16_t sum;
    uint8_t page;
    uint16_t off;
} block_t;

static const block_t blocks[] = {
    { 27, 0x3D10, 0xE5, 0x15, 0xDF, 0x78C4, PAGE_P1, 0 },
    { 58, 0x28C0, 0x25, 0xD2, 0xFB, 0x3679, PAGE_P3, 0 },
    { 79, 0x3930, 0x50, 0xF6, 0x76, 0x6094, PAGE_P4, 0 },
    { 108, 0x3230, 0x48, 0x33, 0x36, 0x1BE9, PAGE_P6, 0 },
    { 134, 0x2220, 0x0C, 0x37, 0x36, 0x5B76, PAGE_P7, 0 },
    { 152, 0x17D0, 0xE4, 0x97, 0x6C, 0xE1D2, PAGE_MAIN, 0x06B0 },
    { 164, 0x5000, 0xFE, 0x7D, 0x26, 0xD9B1, PAGE_MAIN + 1, 0 },
    { 204, 0x0360, 0xDF, 0xBB, 0x7D, 0x8B42, PAGE_MAIN + 3, 0x1800 },
    { 220, 0x3960, 0x97, 0x4C, 0xF7, 0xE203, PAGE_INTRO1, 0 },
    { 249, 0x3CC0, 0x4B, 0xA2, 0x27, 0xA396, PAGE_INTRO3, 0 },
    { 283, 0x44B0, 0xDA, 0x3A, 0x88, 0xC714, PAGE_INTRO, 0x0800 }
};

#define TRACK 0x1300            /* a track in the image, with its header */
#define HEAD  0x0200            /* the image's own header, and the first track's */

static uint8_t block_read(const block_t *b)
{
    static uint8_t in_track, track;
    uint16_t left = b->len, n, off = b->off;
    uint8_t page = b->page;

    track = b->sector / 9;
    in_track = b->sector % 9;
    while (left) {
        n = (uint16_t)(9 - in_track) << 9;
        if (n > left)
            n = left;
        disk_request.file = 0;
        disk_request.pos = HEAD + (uint32_t)track * TRACK + ((uint16_t)in_track << 9);
        disk_request.len = n;
        disk_request.page = page + (uint8_t)(off >> 13);
        disk_request.off = off & 0x1FFF;
        if (sp_far8_ptr(orig_read, &disk_request, SPO_PAGE_DISK))
            return 1;
        left -= n;
        off += n;
        in_track = 0;
        ++track;
    }
    return unscramble(b->page, b->off, b->len, b->forward, b->backward, b->key) != b->sum;
}

/* Whole pages of our file, from page `from` on. */
static uint8_t own_read(uint8_t from, uint8_t page, uint8_t count)
{
    files_on();
    if (sp_nex_data_seek(-((int32_t)(ART_FILE_PAGES - from) << 13)))
        return 1;
    for (; count; --count, ++page) {
        MAP3(page);
        if (sp_nex_data_read(IN3, 8192) != 8192)
            return 1;
    }
    return 0;
}

uint8_t portrait_load(uint8_t n)
{
    static const uint8_t first[8] = ART_PORTRAITS;

    return own_read(1 + ART_PAGES + first[n], PAGE_PORTRAIT,
                    (n == 7 ? ART_PORTRAIT_PAGES : first[n + 1]) - first[n]);
}

void *load_all(void)
{
    uint8_t i;

    files_on();
    for (i = 0; i < sizeof blocks / sizeof *blocks; ++i) {
        files_on();
        if (block_read(&blocks[i])) {
            file_result = 1;
            return 0;
        }
    }
    file_result = own_read(0, PAGE_INDEX, 1) || own_read(1, PAGE_ART, ART_PAGES);
    if (!file_result)
        compose();
    files_on();
    return 0;
}
