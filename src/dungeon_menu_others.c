// The dungeon's Others menu, with the patch's settings added below the game's own entries.

#include "settings_menu.h"

#define MAX_OTHERS_ENTRIES 7
#define MENU_FRAME_ACTION 36
#define LAST_TEAM_DATA_MODE 2 // Later display modes show the message log or the map
#define MAP_DOT_HIDDEN 100

typedef struct OthersEntry
{
    const char *const *text;
    void (*open)(void);
} OthersEntry;

extern MenuInput gDungeonMenu;
extern Position gPlayerDotMapPosition;

extern const char *const gText_Others;
extern const char *const gText_GameOptions;
extern const char *const gText_QuicksaveOrGiveUp;
extern const char *const gText_MessageLog;
extern const char *const gText_MissionObjectives;
extern const char *const gText_RecruitmentSearch;
extern const char *const gText_RecruitmentSearchUnusable;
extern const char *const gText_Hints;

bool IsFloorwideFixedRoom(void);
void DungeonShowWindows(const WindowTemplates *templates, bool clearFirst);
void ResetDungeonWindows(int32_t kind, const char *name);
void ShowGameOptionsMenu(void);
void ShowQuicksaveGiveUpMenu(void);
void DisplayMessageLog(void);
void ShowMissionObjectivesMenu(void);
void ShowRecruitmentSearchMenu(void);
void ShowHintsMenu(void);
void UpdateMinimap(void);

// Together these draw the top screen again after something else used it.
void SelectMinimapScreen(void);
void RequestTopScreenStats(void);
void DrawTopScreenStats(bool requested);
void ForgetDrawnTeam(void);
void DrawTopScreenTeam(void);

static const char sSettingsEntryText[] = "Shiny Patch+";
static const char *const sSettingsEntry = sSettingsEntryText;
static const WindowHeader sOthersHeader = {.count = 1, .width = 10};

static void RestoreTopScreen(void)
{
    ShowTopWindows(NULL, true, true);
    DungeonRunFrameActions(MENU_FRAME_ACTION);
    SelectMinimapScreen();
    UpdateMinimap();
    RequestTopScreenStats();
    DrawTopScreenStats(false);
    ForgetDrawnTeam();
    DrawTopScreenTeam();
}

static void ShowSettingsMenu(void)
{
    bool showsPortraits = gGameOptionsRef->displayMode <= LAST_TEAM_DATA_MODE;

    // The leader's dot on the map would show through the help window until the map is drawn again.
    gPlayerDotMapPosition.x = MAP_DOT_HIDDEN;
    OpenSettingsMenu(DungeonShowWindows,showsPortraits ? HELP_WINDOW_X_BESIDE_PORTRAITS : HELP_WINDOW_X_CENTERED);
    while (UpdateSettingsMenu()) {
        DungeonRunFrameActions(MENU_FRAME_ACTION);
    }
    DungeonRunFrameActions(MENU_FRAME_ACTION);
    RestoreTopScreen();
}

static int32_t ListEntries(OthersEntry *entries)
{
    int32_t count = 0;

    entries[count++] = (OthersEntry){&gText_GameOptions, ShowGameOptionsMenu};
    entries[count++] = (OthersEntry){&gText_QuicksaveOrGiveUp, ShowQuicksaveGiveUpMenu};
    entries[count++] = (OthersEntry){&gText_MessageLog, DisplayMessageLog};
    entries[count++] = (OthersEntry){&gText_MissionObjectives, ShowMissionObjectivesMenu};
    if (gDungeon->canRecruit) {
        if (IsFloorwideFixedRoom()) {
            entries[count++] = (OthersEntry){&gText_RecruitmentSearchUnusable, NULL};
        }
        else {
            entries[count++] = (OthersEntry){&gText_RecruitmentSearch, ShowRecruitmentSearchMenu};
        }
    }
    entries[count++] = (OthersEntry){&gText_Hints, ShowHintsMenu};
    entries[count++] = (OthersEntry){&sSettingsEntry, ShowSettingsMenu};
    return count;
}

static void DrawOthersMenu(const OthersEntry *entries, int32_t entryCount, int32_t selectedEntry)
{
    WindowTemplates windows;
    int32_t height = CalcEntriesTotalHeight(entryCount, MENU_ENTRY_HEIGHT) + 2;

    for (int32_t window = 0; window < MAX_WINDOWS; window++) {
        windows.id[window] = (WindowTemplate){.type = WINDOW_TYPE_NORMAL};
    }
    windows.id[0] = (WindowTemplate){
        .type = WINDOW_TYPE_WITH_HEADER,
        .pos = {2, 2},
        .width = 18,
        .height = height,
        .totalHeight = height,
        .header = &sOthersHeader,
    };
    DungeonShowWindows(&windows, true);
    CreateMenuOnWindow(&gDungeonMenu, entryCount, entryCount, 0);
    gDungeonMenu.menuIndex = selectedEntry;

    BeginWindowText(0);
    PrintFormattedStringOnWindow(16, 0, gText_Others, 0, '\0');
    for (int32_t entry = 0; entry < entryCount; entry++) {
        PrintFormattedStringOnWindow(8, GetMenuEntryYCoord(&gDungeonMenu, entry), *entries[entry].text, 0, '\0');
    }
    EndWindowText(0);
}

// Returns the chosen entry, or -1 if the player backs out.
static int32_t ChooseEntry(const OthersEntry *entries)
{
    while (true) {
        AddMenuCursorSprite(&gDungeonMenu);
        DungeonRunFrameActions(MENU_FRAME_ACTION);
        if (gRealInputs.repeated & BUTTON_DOWN) {
            PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
            MoveMenuCursorDownWrapAround(&gDungeonMenu, true);
        }
        if (gRealInputs.repeated & BUTTON_UP) {
            PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
            MoveMenuCursorUpWrapAround(&gDungeonMenu, true);
        }
        if ((gRealInputs.pressed & BUTTON_A) || gDungeonMenu.touchScreen.accept) {
            bool usable = entries[gDungeonMenu.menuIndex].open != NULL;

            PlayMenuSoundEffect(usable ? MENU_SOUND_ACCEPT : MENU_SOUND_BACK);
            return gDungeonMenu.menuIndex;
        }
        if ((gRealInputs.pressed & BUTTON_B) || gDungeonMenu.touchScreen.back) {
            PlayMenuSoundEffect(MENU_SOUND_BACK);
            return -1;
        }
    }
}

void ShowDungeonOthersMenu(void)
{
    OthersEntry entries[MAX_OTHERS_ENTRIES];
    int32_t entryCount = ListEntries(entries);
    int32_t selectedEntry = 0;

    do {
        int32_t chosenEntry;

        DrawOthersMenu(entries, entryCount, selectedEntry);
        chosenEntry = ChooseEntry(entries);
        AddMenuCursorSprite(&gDungeonMenu);
        DungeonRunFrameActions(MENU_FRAME_ACTION);
        if (chosenEntry < 0) {
            break;
        }
        selectedEntry = chosenEntry;
        if (entries[selectedEntry].open != NULL) {
            entries[selectedEntry].open();
        }
    } while (!gDungeon->exiting && GetLeaderActionId() == 0);

    UpdateMinimap();
    ResetDungeonWindows(0, NULL);
}
