#ifndef RECRUITING_H
#define RECRUITING_H

#include <stdbool.h>
#include <stdint.h>

#include "dungeon.h"
#include "roster.h"

// The recruits a run can send home before it ends, and the bytes they take in the save
#define RUN_RECRUITS_MAX 12
#define RUN_RECRUITS_SAVE_SIZE (2 + RUN_RECRUITS_MAX * 2)

// The recruit rate of a species, where the original game's "never" becomes a low rate.
int32_t GetRecruitRateForAll(int32_t species);

// Whether a Pokémon that agreed to join has a place in its Friend Area. Logs the
// refusal when it has none.
bool HasRoomToJoin(Entity *recruiter, int32_t species, bool isShiny);
// Whether a Pokémon could go to its Friend Area in the middle of a run.
bool HasPlaceAtHome(int32_t species, bool isShiny);
// The same as HasRoomToJoin for a full team, where someone goes home whatever the settings are.
bool HasRoomToJoinFullTeam(Entity *recruiter, int32_t species, bool isShiny);

// Makes the Pokémon that is joining go to its Friend Area in place of the team.
void SendNewcomerHome(void);
bool IsNewcomerGoingHome(void);
// The address to which the game adds an offset to reach the new member's entry in the dungeon team.
uint8_t *GetNewMemberBase(uint8_t *roster, int32_t offset);
// Gives a member that joined on this run a place in the roster, before it goes home.
void KeepMemberAtHome(DungeonMon *member);

// Writes a new member to the roster as soon as it joins. Returns false when the
// player lets it go to keep the Pokémon of a full Friend Area.
bool CommitRecruit(DungeonMon *member);
// Takes a member that could not be placed on the floor out of the roster again.
void DropRecruit(DungeonMon *member);
// Formats the name of a new member, after giving its roster entry the nickname.
void FormatJoinedMemberName(char *buffer, DungeonMon *member, int32_t mode);
// Logs that a Pokémon joined, and its Friend Area if it went home.
void LogJoined(Entity *recruiter, const char *text, const DungeonMon *member);
void LogFailedJoin(Entity *recruiter, const char *text, DungeonMon *member);

// Without permanent recruits, a failed run also loses the recruits that it sent home.
void SettleRunRecruits(bool succeeded);
void SaveRunRecruits(uint8_t *destination);
void RestoreRunRecruits(const uint8_t *source);

#endif // RECRUITING_H
