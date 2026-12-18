#ifndef RECRUITING_H
#define RECRUITING_H

#include <stdbool.h>
#include <stdint.h>

#include "dungeon.h"
#include "roster.h"

// The recruit rate of a species, where the original game's "never" becomes a low rate.
int32_t GetRecruitRateForAll(int32_t species);

// Whether a Pokémon that agreed to join has a place in its Friend Area. Logs the
// refusal when it has none.
bool HasRoomToJoin(Entity *recruiter, int32_t species, bool isShiny);
// Writes a new member to the roster as soon as it joins. Returns false when the
// player lets it go to keep the Pokémon of a full Friend Area.
bool CommitRecruit(DungeonMon *member);
// Takes a member that could not be placed on the floor out of the roster again.
void DropRecruit(DungeonMon *member);
// Formats the name of a new member, after giving its roster entry the nickname.
void FormatJoinedMemberName(char *buffer, DungeonMon *member, int32_t mode);
void LogFailedJoin(Entity *recruiter, const char *text, DungeonMon *member);

#endif // RECRUITING_H
