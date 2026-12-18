#ifndef REMATCHES_H
#define REMATCHES_H

#include <stdbool.h>
#include <stdint.h>

#include "dungeon.h"
#include "roster.h"

#define SPECIES_LATIAS 408
#define SPECIES_LATIOS 409

// One boss room's scenes: for the first attempt, later attempts, and after the story, with the story flags between them
typedef struct FixedRoomCutscenes
{
    uint8_t fixedRoom;
    uint8_t firstAttempt;
    uint8_t reachedFlag;
    uint8_t laterAttempt;
    uint8_t completeFlag;
    uint8_t afterStory;
} FixedRoomCutscenes;

bool StartBossRematch(const FixedRoomCutscenes *room);
void HandleRematchBossFaint(uint8_t behavior);
bool IsLatiosRematch(void);
void KeepLatiosForRematch(Entity *latios, int32_t exitReason, Entity *by);
void ShowLatiosAfterStory(void);
void LogJoinWithTwin(Entity *recruiter, const char *text, const DungeonMon *member);

#endif // REMATCHES_H
