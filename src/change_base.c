// Adds Change Base to the mailbox at the team base, as the Red patch does. The story picks the team base's
// shape from the hero's species, and this chooses another one once the base is finished.

#include "change_base.h"
#include "menu.h"

#define GAME_ENTRY_COUNT 3 // Check Mail, Job List, and PKMN News
#define MAX_ENTRIES 8
#define ACTION_CHANGE_BASE 9
#define MAILBOX_STATE_MAIN 1
#define MAILBOX_STATE_EXIT 3

#define BASE_COUNT 16
#define BASES_PER_PAGE 8
#define LIST_WINDOW_WIDTH 18
#define LIST_HEADER_WIDTH 16
#define TITLE_X 16
#define ENTRY_X 8
#define PAGE_X 100
#define UNDERLINE_OFFSET 10

#define BASE_FINISHED_CHAPTER 31 // Of the first side story
#define MAP_TEAM_BASE 9

enum ScriptVariable
{
    SCRIPT_VARIABLE_FIRST_SIDE_STORY = 0x04,
    SCRIPT_VARIABLE_GROUND_ENTER = 0x0D,
    SCRIPT_VARIABLE_GROUND_GETOUT = 0x0F,
    SCRIPT_VARIABLE_GROUND_PLACE = 0x11,
    SCRIPT_VARIABLE_BASE_KIND = 0x27,
};

enum GroundPlace
{
    GROUND_PLACE_TEAM_BASE = 10,
};

typedef struct Mailbox
{
    int32_t state;
    uint8_t unk4[0x60];
    int32_t selectedAction;
    uint8_t unk68[0x50];
    MenuItem items[MAX_ENTRIES];
    uint16_t isDisabled[MAX_ENTRIES];
} Mailbox;

_Static_assert(offsetof(Mailbox, selectedAction) == 0x64, "Mailbox.selectedAction");
_Static_assert(offsetof(Mailbox, items) == 0xB8, "Mailbox.items");
_Static_assert(offsetof(Mailbox, isDisabled) == 0xF8, "Mailbox.isDisabled");

extern Mailbox *gMailbox;

void ListMailboxEntries(void);
void HandleMailboxMenu(void);
void SetMailboxState(int32_t state);

int32_t GetScriptVarValue(void *localVariables, int32_t variable);
void SetScriptVarValue(void *localVariables, int32_t variable, int32_t value);
bool ScriptVarScenarioBefore(int32_t variable, int32_t chapter, int32_t scene);
bool GroundMainGroundRequest(int32_t map, int32_t unk1, int32_t unk2);
const char *GetMonSpecies(int32_t species);

// The Pokémon each shape is made for, in the order of the game's own numbers for them
static const int16_t sBaseSpecies[BASE_COUNT] = {
    25,  // Pikachu
    52,  // Meowth
    133, // Eevee
    325, // Skitty
    7,   // Squirtle
    158, // Totodile
    283, // Mudkip
    54,  // Psyduck
    4,   // Charmander
    280, // Torchic
    155, // Cyndaquil
    104, // Cubone
    66,  // Machop
    1,   // Bulbasaur
    152, // Chikorita
    277, // Treecko
};

static const WindowHeader sListHeader = {.count = 1, .width = LIST_HEADER_WIDTH};

static struct
{
    bool isOpen;
    MenuInput input;
    WindowTemplates windows;
} sBaseMenu;

static bool CanChangeBase(void)
{
    return GetScriptVarValue(NULL, SCRIPT_VARIABLE_GROUND_PLACE) == GROUND_PLACE_TEAM_BASE
        && !ScriptVarScenarioBefore(SCRIPT_VARIABLE_FIRST_SIDE_STORY, BASE_FINISHED_CHAPTER, 0);
}

static int32_t GetSelectedBase(void)
{
    return sBaseMenu.input.currPage * BASES_PER_PAGE + sBaseMenu.input.menuIndex;
}

static void PrintText(int32_t x, int32_t y, const char *text)
{
    PrintFormattedStringOnWindow(x, y, text, 0, '\0');
}

// The base in use is underlined.
static void DrawBases(void)
{
    const MenuInput *menu = &sBaseMenu.input;
    int32_t currentBase = GetScriptVarValue(NULL, SCRIPT_VARIABLE_BASE_KIND);

    ClearWindow(0);
    BeginWindowText(0);
    PrintText(TITLE_X, 0, "Change Base");
    PrintText(PAGE_X, 0, menu->currPage == 0 ? "1/2" : "2/2");
    for (int32_t row = 0; row < BASES_PER_PAGE; row++) {
        int32_t base = menu->currPage * BASES_PER_PAGE + row;
        const char *name = GetMonSpecies(sBaseSpecies[base]);
        int32_t y = GetMenuEntryYCoord(&sBaseMenu.input, row);

        PrintText(ENTRY_X, y, name);
        if (base == currentBase) {
            AddDoubleUnderScoreHighlight(0, ENTRY_X, y + UNDERLINE_OFFSET, GetStringLineWidth(name), COLOR_WHITE);
        }
    }
    EndWindowText(0);
}

static void OpenBaseMenu(void)
{
    int32_t height = CalcEntriesTotalHeight(BASES_PER_PAGE, MENU_ENTRY_HEIGHT) + 2;

    for (int32_t window = 0; window < MAX_WINDOWS; window++) {
        sBaseMenu.windows.id[window] = (WindowTemplate){.type = WINDOW_TYPE_NORMAL};
    }
    sBaseMenu.windows.id[0] = (WindowTemplate){
        .type = WINDOW_TYPE_WITH_HEADER,
        .pos = {2, 2},
        .width = LIST_WINDOW_WIDTH,
        .height = height,
        .totalHeight = height,
        .header = &sListHeader,
    };
    ShowWindows(&sBaseMenu.windows, true, true);
    CreateMenuOnWindow(&sBaseMenu.input, BASE_COUNT, BASES_PER_PAGE, 0);
    sBaseMenu.isOpen = true;
    DrawBases();
}

static void CloseBaseMenu(int32_t mailboxState)
{
    sBaseMenu.isOpen = false;
    SetMailboxState(mailboxState);
}

// Loads the team base's map again, in its new shape.
static void ChangeBase(int32_t base)
{
    SetScriptVarValue(NULL, SCRIPT_VARIABLE_BASE_KIND, base);
    SetScriptVarValue(NULL, SCRIPT_VARIABLE_GROUND_ENTER, MAP_TEAM_BASE);
    SetScriptVarValue(NULL, SCRIPT_VARIABLE_GROUND_GETOUT, MAP_TEAM_BASE);
    GroundMainGroundRequest(MAP_TEAM_BASE, 0, -1);
    CloseBaseMenu(MAILBOX_STATE_EXIT);
}

static void UpdateBaseMenu(void)
{
    MenuInput *menu = &sBaseMenu.input;
    int32_t previousPage = menu->currPage;

    if (gRealInputs.repeated & (BUTTON_L | BUTTON_R)) {
        MenuScrollRight(menu);
        PlayMenuSoundEffect(MENU_SOUND_PAGE);
    }
    MenuCursorUpdate(menu, true);
    if (menu->currPage != previousPage) {
        DrawBases();
    }

    switch (GetKeyPress(menu)) {
        case MENU_KEY_A:
            PlayMenuSoundEffect(MENU_SOUND_ACCEPT);
            if (GetSelectedBase() == GetScriptVarValue(NULL, SCRIPT_VARIABLE_BASE_KIND)) {
                CloseBaseMenu(MAILBOX_STATE_MAIN);
            }
            else {
                ChangeBase(GetSelectedBase());
            }
            break;
        case MENU_KEY_B:
            PlayMenuSoundEffect(MENU_SOUND_BACK);
            CloseBaseMenu(MAILBOX_STATE_MAIN);
            break;
    }
}

static bool AreGameEntriesDisabled(void)
{
    for (int32_t index = 0; index < GAME_ENTRY_COUNT; index++) {
        if (!gMailbox->isDisabled[index]) {
            return false;
        }
    }
    return true;
}

void ListMailboxEntriesWithBase(void)
{
    int32_t selectedAction = gMailbox->selectedAction;

    ListMailboxEntries();
    if (!CanChangeBase()) {
        return;
    }
    gMailbox->items[GAME_ENTRY_COUNT] = (MenuItem){"Change Base", ACTION_CHANGE_BASE};
    gMailbox->items[GAME_ENTRY_COUNT + 1] = (MenuItem){NULL, MENU_ACTION_CANCEL};

    // The game selects one of its own entries when it does not know the last one used.
    if (selectedAction == ACTION_CHANGE_BASE || AreGameEntriesDisabled()) {
        gMailbox->selectedAction = ACTION_CHANGE_BASE;
    }
}

void UpdateMailboxMenu(void)
{
    if (sBaseMenu.isOpen) {
        UpdateBaseMenu();
        return;
    }

    gMailbox->selectedAction = 0;
    HandleMailboxMenu();
    if (gMailbox->selectedAction == ACTION_CHANGE_BASE) {
        OpenBaseMenu();
    }
}
