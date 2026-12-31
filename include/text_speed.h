#ifndef TEXT_SPEED_H
#define TEXT_SPEED_H

#include <stdbool.h>
#include <stdint.h>

#include "dungeon.h"

// Runs as a message box opens, in place of the game's call that forgets earlier presses.
void ForgetPressesAndSetTextSpeed(void);
// The flags of the open message, with the one for waiting set if this page has to wait.
uint16_t GetMessageWaitFlags(void);
// Whether a B button that stays down may turn this page.
bool MayHeldButtonTurnPage(void);

// The game's functions for exp and for level-up items, whose messages each need a new press.
void GrantGainedExpWithPresses(Entity *recipient);
void LevelUpTargetWithPresses(Entity *user, Entity *target, int32_t levels, bool showMessages, bool showStats);
void ShowNewTactic(Entity *user, Entity *target, const char *text);

#endif // TEXT_SPEED_H
