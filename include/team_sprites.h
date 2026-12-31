#ifndef TEAM_SPRITES_H
#define TEAM_SPRITES_H

#include <stdint.h>

#include "dungeon.h"

// Where a team member of a body size can be drawn from, or -1.
int32_t FindTeamSpriteSlots(int32_t size);
// The same for a Pokémon that may join after a battle. Someone goes home from a full team, which leaves room.
int32_t FindRecruitSpriteSlots(int32_t size);
// Marks the slots as taken and gives their first sprite tile.
uint16_t ClaimTeamSpriteSlots(int32_t slot, int32_t size);
void FreeTeamSpriteSlots(const Entity *entity);
// Gives every team member new slots in party order, before another member joins.
void PackTeamSprites(void);

#endif // TEAM_SPRITES_H
