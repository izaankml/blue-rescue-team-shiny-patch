// Keeps the team together at the end of the day, when the game would send allies to their Friend Areas.
// The hero and the partner still flee alone in the fugitive part of the story.

#include "persistent_party.h"
#include "settings.h"

bool SendHomeAllButLeader(void);
bool SendHomeAllButLeaderAndPartner(void);
void SetStoryFlags(DungeonSetup *setup);

// The game tells the player that members went home when these return true.
bool EndDayWithAnyLeader(void)
{
    return !gSettings.persistentParty && SendHomeAllButLeader();
}

bool EndDayWithFirstLeader(void)
{
    return !gSettings.persistentParty && SendHomeAllButLeaderAndPartner();
}

// Runs before the team is copied into the dungeon. A quicksave already has its team there.
void SetUpDungeonForTeam(DungeonSetup *setup)
{
    SetStoryFlags(setup);
    if (setup->recruitingClosed && !setup->isResuming) {
        SendHomeAllButLeaderAndPartner();
    }
}
