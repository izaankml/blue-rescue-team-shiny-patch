// Changes to a Pokémon's summary: a line on the Info page that tells if it is shiny, a window with
// its name, and Up and Down to go through the list that the summary was opened from in town.

#include "summary.h"

#include "shiny.h"

#define SHINY_LINE_Y 63
#define LINE_HEIGHT 10
#define NAME_X 2
#define NAME_BUFFER_SIZE 80
#define NAME_WINDOW 3
#define QUEST_UNLOCKED_EVOLUTIONS 7
#define SUMMARY_INPUT_NONE 0

// The town's summary
typedef struct TownSummary
{
    MenuInput menu;
    int32_t tabs[5];
    int16_t rosterIndex;
    SummaryInfo info;
    SummaryTabContents contents;
    int32_t windowId;
    WindowTemplate *window;
    WindowTemplates windows;
    WindowHeader header;
} TownSummary;

// The town's list of Pokémon, which stays in memory behind a summary
typedef struct FriendList
{
    uint8_t unk0[8];
    int32_t count;
    uint8_t unkC[0x34C];
    MenuInput menu;
} FriendList;

_Static_assert(offsetof(TownSummary, rosterIndex) == 0x44, "TownSummary.rosterIndex");
_Static_assert(offsetof(TownSummary, info) == 0x48, "TownSummary.info");
_Static_assert(offsetof(TownSummary, windows) == 0xD4, "TownSummary.windows");
_Static_assert(sizeof(TownSummary) == 0x138, "TownSummary");
_Static_assert(offsetof(FriendList, menu) == 0x358, "FriendList.menu");

extern TownSummary *gTownSummary;
extern FriendList *gFriendList;
extern char gFormatBuffer_Monsters[];

void SetSummaryInfo(SummaryInfo *summary, const Pokemon *pokemon, bool unlockedEvolutions);
void SetSummaryInfoFromEntity(SummaryInfo *summary, const Entity *entity);
void CopyMonsterNameToBuffer(char *buffer, int32_t species);
void ResetUnusedInputStruct(void);
bool CheckQuest(int32_t quest);
int32_t UpdateTownSummary(void);
void ShowTownSummaryWindows(void);
void PrintTownSummary(void);
void DrawTownSummary(void);
int32_t GetFriendListChoice(void);
void UpdateMenuPages(MenuInput *menu);

const WindowTemplate gSummaryNameWindow = {
    .type = WINDOW_TYPE_NORMAL,
    .pos = {22, 13},
    .width = 8,
    .height = 3,
    .totalHeight = 3,
};

static bool sShowsName;

void SetSummaryInfoWithColors(SummaryInfo *summary, const Pokemon *pokemon, bool unlockedEvolutions)
{
    SetSummaryInfo(summary, pokemon, unlockedEvolutions);
    summary->isShiny = (pokemon->flags & POKEMON_FLAG_SHINY) != 0;
}

void SetSummaryInfoFromEntityWithColors(SummaryInfo *summary, const Entity *entity)
{
    SetSummaryInfoFromEntity(summary, entity);
    summary->isShiny = (entity->info->visualFlags & VISUAL_FLAG_SHINY) != 0;
}

// Prints the line, then the heading that the original game has in its place.
void PrintShinyLine(const SummaryInfo *summary, int32_t windowId, const char *nextLine)
{
    const char *text = summary->isShiny ? "Shiny:#>52.Yes" : "Shiny:#>52.No";

    PrintFormattedStringOnWindow(4, SHINY_LINE_Y, text, windowId, '\0');
    PrintFormattedStringOnWindow(4, SHINY_LINE_Y + LINE_HEIGHT, nextLine, windowId, '\0');
}

void PrintSummaryName(const SummaryInfo *summary, int32_t windowId)
{
    char *name = &gFormatBuffer_Monsters[NAME_BUFFER_SIZE];

    CopyMonsterNameToBuffer(gFormatBuffer_Monsters, summary->species);
    for (int32_t index = 0; index < SUMMARY_NAME_LENGTH; index++) {
        name[index] = summary->name[index];
    }
    name[SUMMARY_NAME_LENGTH] = '\0';
    BeginWindowText(windowId);
    PrintFormattedStringOnWindow(NAME_X, 0, "$m1", windowId, '\0');
    PrintFormattedStringOnWindow(NAME_X, MENU_ENTRY_HEIGHT, "$m0", windowId, '\0');
    EndWindowText(windowId);
}

void ShowTownSummaryWindowsWithName(void)
{
    WindowTemplate *nameWindow = &gTownSummary->windows.id[NAME_WINDOW];

    // Leaves the window alone if the menu behind the summary has it open.
    if (nameWindow->width == 0) {
        *nameWindow = gSummaryNameWindow;
        sShowsName = true;
    }
    ShowTownSummaryWindows();
}

void PrintTownSummaryWithName(void)
{
    PrintTownSummary();
    if (sShowsName) {
        PrintSummaryName(&gTownSummary->info, NAME_WINDOW);
    }
}

// Runs before the windows are shown a last time, without those of the summary.
void CloseTownSummaryName(void)
{
    if (sShowsName) {
        gTownSummary->windows.id[NAME_WINDOW] = (WindowTemplate){.type = WINDOW_TYPE_NORMAL};
        sShowsName = false;
    }
    ResetUnusedInputStruct();
}

static void ShowListNeighbor(int32_t step)
{
    MenuInput *list = &gFriendList->menu;
    int32_t entry = list->currPage * list->entriesPerPage + list->menuIndex;

    entry = (entry + step + gFriendList->count) % gFriendList->count;
    list->currPage = entry / list->entriesPerPage;
    list->menuIndex = entry % list->entriesPerPage;
    UpdateMenuPages(list);

    gTownSummary->rosterIndex = GetFriendListChoice();
    SetSummaryInfoWithColors(
        &gTownSummary->info,
        &gRecruitedPokemon->pokemon[gTownSummary->rosterIndex],
        CheckQuest(QUEST_UNLOCKED_EVOLUTIONS)
    );
    DrawTownSummary();
}

// Takes the place of UpdateTownSummary for the menus that show a list of Pokémon.
int32_t UpdateListedTownSummary(void)
{
    int32_t result = UpdateTownSummary();

    if (result == SUMMARY_INPUT_NONE && gFriendList->count > 1) {
        if (gRealInputs.repeated & BUTTON_UP) {
            PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
            ShowListNeighbor(-1);
        }
        else if (gRealInputs.repeated & BUTTON_DOWN) {
            PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
            ShowListNeighbor(1);
        }
    }
    return result;
}
