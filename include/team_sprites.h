#ifndef TEAM_SPRITES_H
#define TEAM_SPRITES_H

#include <stdint.h>

#include "dungeon.h"

// The first of enough free sprite slots for a team member of a body size, or -1.
int32_t FindTeamSpriteSlots(int32_t size);
// The same, counting the wild slots of the Pokémon that is about to join as free.
int32_t FindRecruitSpriteSlots(int32_t size, const EntityInfo *recruit);
// The first sprite tile of a team member's slots.
uint16_t GetTeamSpriteTile(int32_t slot);
void FreeTeamSpriteSlots(const Entity *entity);
// Gives every team member new slots in party order, before another member joins.
void PackTeamSprites(void);

#endif // TEAM_SPRITES_H
