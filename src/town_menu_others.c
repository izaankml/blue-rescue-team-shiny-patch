// The town's Others menu, with the patch's settings added below the game's own entries.

#include "ground_settings.h"
#include "town_menu_others.h"

#define SETTINGS_ENTRY_INDEX 2

enum OthersState
{
    OTHERS_STATE_FIRST,
    OTHERS_STATE_MAIN,
};

typedef struct TownOthersMenu
{
    int32_t state;
    uint8_t unk4[0x10];
    int32_t chosenAction;
    uint8_t unk18[0x4C];
    MenuItem items[8];
} TownOthersMenu;

_Static_assert(offsetof(TownOthersMenu, chosenAction) == 0x14, "TownOthersMenu.chosenAction");
_Static_assert(offsetof(TownOthersMenu, items) == 0x64, "TownOthersMenu.items");

extern TownOthersMenu *gTownOthersMenu;

void ListTownOthersEntries(void);
void HandleTownOthersMenu(void);
void SetTownOthersState(int32_t state);

void ListTownOthersEntriesWithSettings(void)
{
    ListTownOthersEntries();
    gTownOthersMenu->items[SETTINGS_ENTRY_INDEX] = (MenuItem){SETTINGS_ENTRY_TEXT, ACTION_SETTINGS};
    gTownOthersMenu->items[SETTINGS_ENTRY_INDEX + 1] = (MenuItem){NULL, MENU_ACTION_CANCEL};
}

void UpdateTownOthersMenu(void)
{
    if (IsGroundSettingsOpen()) {
        if (!UpdateGroundSettings()) {
            gTownOthersMenu->chosenAction = ACTION_SETTINGS;
            SetTownOthersState(OTHERS_STATE_MAIN);
        }
        return;
    }

    gTownOthersMenu->chosenAction = 0;
    HandleTownOthersMenu();
    if (gTownOthersMenu->chosenAction == ACTION_SETTINGS) {
        OpenGroundSettings();
    }
}
