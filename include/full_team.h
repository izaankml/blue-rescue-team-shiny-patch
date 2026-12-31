#ifndef FULL_TEAM_H
#define FULL_TEAM_H

#include <stdbool.h>
#include <stdint.h>

#include "dungeon.h"
#include "roster.h"
#include "shiny.h"

#define TEAM_SLOT_NONE -1

bool IsTeamFull(void);
// Whether a Pokémon beaten by the leader of a full team may ask to join.
bool MayJoinFullTeam(const Entity *newcomer);
// Lets the player choose who goes home for a newcomer. Returns the place in the team that is free
// afterwards, MAX_TEAM_MEMBERS when the newcomer itself goes home, or TEAM_SLOT_NONE when it cannot join.
int32_t MakeRoomOnTeam(Entity *recruiter, RecruitInfo *newcomer);

#endif // FULL_TEAM_H
