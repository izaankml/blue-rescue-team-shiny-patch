#ifndef SETTINGS_MENU_H
#define SETTINGS_MENU_H

#include "menu.h"

#define HELP_WINDOW_X_CENTERED 4
#define HELP_WINDOW_X_BESIDE_PORTRAITS 7

typedef void (*ShowWindowsFunction)(const WindowTemplates *templates, bool clearFirst);

// The menu runs one frame at a time, so dungeons and towns can each drive it.
// The caller puts its own windows back on both screens afterwards.
void OpenSettingsMenu(ShowWindowsFunction showWindows, int32_t helpWindowX);
// Returns false once the player is done with the menu.
bool UpdateSettingsMenu(void);

// Lists the current settings on the top screen.
void ShowSettingsSummary(const char *title);

#endif // SETTINGS_MENU_H
