#ifndef GROUND_SETTINGS_H
#define GROUND_SETTINGS_H

#include "menu.h"

#define SETTINGS_ENTRY_TEXT "Shiny Patch+"
#define ACTION_SETTINGS 100 // Above every action the game's own menus use

void OpenGroundSettings(void);
bool IsGroundSettingsOpen(void);

// Returns false once the menu is closed. The caller then shows its own windows again.
bool UpdateGroundSettings(void);

#endif // GROUND_SETTINGS_H
