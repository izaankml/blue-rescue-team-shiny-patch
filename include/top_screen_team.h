#ifndef TOP_SCREEN_TEAM_H
#define TOP_SCREEN_TEAM_H

#include "dungeon.h"

// Makes the next DrawTopScreenTeam draw everything again.
void InvalidateTopScreenTeam(void);
void DrawTopScreenTeam(void);

// The two texts below a member's name: "Leader", or the tactic of an ally.
void WriteLeaderLabel(char *dest, const char *text, const EntityInfo *info);
void WriteTacticLabel(char *dest, int32_t tactic, const EntityInfo *info);
void FinishTeamPanels(int32_t layer);

#endif // TOP_SCREEN_TEAM_H
