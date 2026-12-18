// Runs the settings menu outside dungeons, where the top screen holds the map or a picture.

#include "ground_settings.h"
#include "settings_menu.h"

static bool sIsOpen = false;

static void ShowGroundWindows(const WindowTemplates *templates, bool clearFirst)
{
    ShowWindows(templates, true, clearFirst);
}

void OpenGroundSettings(void)
{
    sIsOpen = true;
    SaveTopWindows();
    OpenSettingsMenu(ShowGroundWindows, HELP_WINDOW_X_CENTERED);
}

bool IsGroundSettingsOpen(void)
{
    return sIsOpen;
}

bool UpdateGroundSettings(void)
{
    if (UpdateSettingsMenu()) {
        return true;
    }
    sIsOpen = false;
    RestoreTopWindows();
    return false;
}
