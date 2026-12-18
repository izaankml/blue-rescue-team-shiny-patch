// Keeps the team together at the end of the day, when the game would send allies to their Friend Areas.

#include "persistent_party.h"
#include "roster.h"
#include "settings.h"

#define KEPT_MEMBERS 3 // The leader and two allies

// Lists the leader, the partner, and then the other members. Returns how many there are.
int32_t ListTeamMembers(int32_t *recruitIds);
bool SendHomeAllButLeader(void);
bool SendHomeAllButLeaderAndPartner(void);

static bool SendHomeExtraMembers(void)
{
    int32_t recruitIds[MAX_TEAM_MEMBERS];
    int32_t memberCount = ListTeamMembers(recruitIds);

    for (int32_t member = KEPT_MEMBERS; member < memberCount; member++) {
        gRecruitedPokemon->pokemon[recruitIds[member]].flags &= ~POKEMON_FLAG_ON_TEAM;
    }
    return memberCount > KEPT_MEMBERS;
}

// The game tells the player that members went home when these return true.
bool EndDayWithAnyLeader(void)
{
    return gSettings.persistentParty ? SendHomeExtraMembers() : SendHomeAllButLeader();
}

bool EndDayWithFirstLeader(void)
{
    return gSettings.persistentParty ? SendHomeExtraMembers() : SendHomeAllButLeaderAndPartner();
}
