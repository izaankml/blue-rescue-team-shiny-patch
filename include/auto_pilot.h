#ifndef AUTO_PILOT_H
#define AUTO_PILOT_H

#include "dungeon.h"

bool IsAutoPilotOn(void);
// Chooses the leader's action while auto-pilot is on. Gives a ShortcutResult for the input loop.
int32_t UpdateAutoPilot(Entity *leader);
// Notes a button or a touch that should turn auto-pilot off, at any time during a turn.
void WatchForAutoPilotStop(void);
// Runs once an action was chosen for any Pokémon, before it is carried out.
void FinishAutoPilotChoice(void);
void ForgetAutoPilot(void);

// Runs once per frame while a dialogue is open in a dungeon.
int32_t UpdateDungeonDialogue(int32_t *choice);
bool KeepsDashing(void);
void AskOrTakeStairs(Entity *leader);

#endif // AUTO_PILOT_H
