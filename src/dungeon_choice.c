// Asks "Go to (dungeon)?" once a dungeon is chosen from the list in town, so a mistaken press starts no trip.

#include "dungeon_choice.h"
#include "menu.h"

#define LIST_WINDOW 3
#define LIST_ROWS_PER_PAGE 10
#define QUESTION_LENGTH 80
#define QUESTION_FLAGS 0x300 // As the game's own yes or no questions

enum Answer
{
    ANSWER_GO = 1,
    ANSWER_STAY = 2,
};

// NULL while the list is closed
extern void *gDungeonListMenu;

bool DungeonListMenu_Init(int32_t window, const Position *position, int32_t rowsPerPage, bool showIcons);
bool DungeonListMenu_MoveMenuTo(int32_t dungeon);
int32_t DungeonListMenu_GetInput(bool allowInput);
int16_t DungeonListMenu_GetCurrentRescueDungeonId(void);
void DungeonListMenu_Free(void);
const char *GetRescueDungeonName(int32_t dungeon);
void ResetTextbox(void);
int32_t sprintfStatic(char *dest, const char *format, ...);

// Backing out of the question gives the last action.
static const MenuItem sAnswers[] = {
    {"Yes", ANSWER_GO},
    {"No", ANSWER_STAY},
    {NULL, ANSWER_STAY},
};

static int16_t sChosenDungeon;

static void AskToGo(void)
{
    char question[QUESTION_LENGTH];

    sChosenDungeon = DungeonListMenu_GetCurrentRescueDungeonId();
    DungeonListMenu_Free();
    sprintfStatic(question, "Go to %s?", GetRescueDungeonName(sChosenDungeon));
    OpenMenuDialogue(question, 0, ANSWER_GO, sAnswers, NULL, 3, 0, NULL, QUESTION_FLAGS);
}

static void ReturnToList(void)
{
    ResetTextbox();
    DungeonListMenu_Init(LIST_WINDOW, NULL, LIST_ROWS_PER_PAGE, true);
    DungeonListMenu_MoveMenuTo(sChosenDungeon);
}

int32_t UpdateDungeonChoice(bool allowInput)
{
    int32_t answer;
    int32_t result;

    // The list is closed for as long as the question is open.
    if (gDungeonListMenu == NULL) {
        if (UpdateMenuDialogue(&answer) != 0) {
            return DUNGEON_LIST_OPEN;
        }
        if (answer == ANSWER_GO) {
            return DUNGEON_LIST_CHOSEN;
        }
        ReturnToList();
        return DUNGEON_LIST_OPEN;
    }

    result = DungeonListMenu_GetInput(allowInput);
    if (result == DUNGEON_LIST_CHOSEN) {
        AskToGo();
        return DUNGEON_LIST_OPEN;
    }
    return result;
}

int32_t GetChosenDungeon(void)
{
    return sChosenDungeon;
}
