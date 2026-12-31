#ifndef PERSISTENT_PARTY_H
#define PERSISTENT_PARTY_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// The start of what the game prepares before it loads a dungeon
typedef struct DungeonSetup
{
    uint8_t dungeonId;
    uint8_t floor;
    bool isResuming; // From a quicksave
    bool canChangeLeader;
    uint8_t unk4[4];
    bool recruitingClosed; // For the fugitive part of the story
} DungeonSetup;

_Static_assert(offsetof(DungeonSetup, recruitingClosed) == 8, "DungeonSetup.recruitingClosed");

bool EndDayWithAnyLeader(void);
bool EndDayWithFirstLeader(void);
void SetUpDungeonForTeam(DungeonSetup *setup);

#endif // PERSISTENT_PARTY_H
