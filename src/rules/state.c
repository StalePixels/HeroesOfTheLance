/* The state of the game that other banks read. It is in main memory. */
#include "rules.h"

actor_t man, foe, shot;
uint8_t man_col, man_set, jump, far_mode, fight;
hero_t heroes[HEROES];
uint8_t order[HEROES + 1];
uint8_t kills[12];
thing_t things[THINGS];
uint8_t things_n, things_moved;
uint8_t room, level, room_w, scroll_x, way_up, way_down, compass;
uint8_t staff, magius, held, running, keys, event, restart;
uint8_t sounds[4], sounds_n;
uint8_t foes[FOES_BYTES];
uint8_t foe_on, foe_kind, foe_type, foe_health, foe_cloud, foe_web;
uint8_t shot_on, shot_w, shot_h, shot_age, shot_keys, shot_seen;
uint16_t shot_look;
uint8_t dragon, dragon_frame, breath;
uint16_t said;
uint8_t said_lines;
uint8_t traps_gone[TRAPS + 1];
uint16_t points;
