// Lets the player pick any Pokémon as the hero and the partner, as the Red patch does.
// The list is on the touch screen, and the selected Pokémon is shown on the top screen.

#include "menu.h"
#include "portraits.h"
#include "quiz_background.h"
#include "starter_choice.h"

#include "data/starter_choices.h"

#define MONSTER_NONE 0
#define TYPE_NONE 0
#define ENTRY_RANDOM 0
#define ENTRY_COUNT (STARTER_CHOICE_COUNT + 1)
#define ENTRIES_PER_PAGE 8

#define LIST_WINDOW_ID 0
#define LIST_WINDOW_WIDTH 25
#define LIST_HEADER_WIDTH 23
#define TITLE_X 16
#define ENTRY_X 8
#define PAGE_RIGHT_X (LIST_HEADER_WIDTH * 8 - 8)

#define INFO_WINDOW_ID TOP_WINDOW_ID
#define PORTRAIT_WINDOW_ID (TOP_WINDOW_ID + 1)
#define INFO_WINDOW_X 4
#define INFO_WINDOW_Y 3
#define INFO_WINDOW_WIDTH 24
#define INFO_WINDOW_HEIGHT 18
#define PORTRAIT_SIZE 5
#define PORTRAIT_PALETTE 14
#define INFO_TEXT_X 60
#define TYPE_1_X 88
#define TYPE_2_X 132
#define NAME_Y 8
#define TYPE_Y 22
#define TEXT_X 8
#define CHANCE_Y 64
#define KEYS_Y 130
#define NAME_COLOR "#C6"

#define QUIZ_STATE_STARTER_REVEAL 5
#define QUIZ_STATE_PARTNER_PROMPT 7
#define QUIZ_DIALOGUE_FLAGS 0x101
#define PARTNER_MENU_WAITING 0xFFFF
#define HERO_PORTRAIT_X 12
#define HERO_PORTRAIT_Y 6
#define HERO_PORTRAIT_EXPRESSION 1 // The one of the reveal

enum QuizHeroStep
{
    QUIZ_HERO_REVEALED,
    QUIZ_HERO_AWAIT_ANSWER,
    QUIZ_HERO_CHOOSE_ANOTHER,
};

enum QuizHeroAnswer
{
    ANSWER_KEEP_HERO = 1,
    ANSWER_PICK_ANOTHER,
};

typedef struct QuizTracker
{
    uint8_t unk0[8];
    int16_t starter;
    int16_t partner;
    uint8_t unkC[0x28];
    int32_t state;
} QuizTracker;

// The portrait beside a dialogue
typedef struct DialoguePortrait
{
    const PortraitFile *file;
    const PortraitImage *images;
    Position pos;
    uint8_t expression;
    bool isFlipped;
    uint8_t unkE[2];
} DialoguePortrait;

_Static_assert(offsetof(DialoguePortrait, expression) == 0xC, "DialoguePortrait.expression");
_Static_assert(offsetof(QuizTracker, starter) == 0x8, "QuizTracker.starter");
_Static_assert(offsetof(QuizTracker, state) == 0x34, "QuizTracker.state");

extern QuizTracker *gQuizTracker;
extern const char *const gFormattedTypeStrings[];
extern char gFormatBuffer_Monsters[];
extern uint8_t gWindows[];
extern uint16_t gTopWindowTilemaps[]; // The first of these holds the windows' contents
extern bool gTopTilemapsChanged;

int32_t RandInt(int32_t maxExclusive);
const char *GetMonSpecies(int32_t species);
void CopyMonsterNameToBuffer(char *buffer, int32_t species);
int32_t GetPokemonType(int32_t species, int32_t index);
// Takes the tilemap of the window's screen. The game's own wrappers always pass the touch screen's.
void DrawPortraitOnTilemap(uint8_t *windows, uint16_t *tilemap, int32_t windowId, const void *tiles, int32_t palette);
void SetTopPaletteColor(int32_t index, const uint8_t *color);
void ShowStarterPortrait(void);
void AwaitRevealEnd(void);
void OpenPartnerMenu(int32_t hero);
uint32_t HandlePartnerMenuInput(void);
void ClosePartnerMenu(void);

static const WindowHeader sListHeader = {.count = 1, .width = LIST_HEADER_WIDTH};

static struct
{
    MenuInput input;
    WindowTemplates windows;
    int16_t hero; // MONSTER_NONE while the hero is being chosen
} sStarterMenu;

static const MenuItem sQuizHeroAnswers[] = {
    {"Yes.", ANSWER_KEEP_HERO},
    {"No.", ANSWER_PICK_ANOTHER},
    {NULL, -1},
};

static bool sHeroPicked;
static uint8_t sQuizHeroStep;

static void PrintText(int32_t windowId, int32_t x, int32_t y, const char *text)
{
    PrintFormattedStringOnWindow(x, y, text, windowId, '\0');
}

// Returns the new end of the text, so calls can be chained.
static char *AppendText(char *end, const char *text)
{
    while (*text != '\0') {
        *end++ = *text++;
    }
    *end = '\0';
    return end;
}

static char *AppendNumber(char *end, uint32_t number)
{
    char digits[12];
    char *firstDigit = &digits[sizeof(digits) - 1];

    *firstDigit = '\0';
    do {
        *--firstDigit = '0' + number % 10;
        number /= 10;
    } while (number != 0);
    return AppendText(end, firstDigit);
}

static void ClearTemplates(WindowTemplates *templates)
{
    for (int32_t window = 0; window < MAX_WINDOWS; window++) {
        templates->id[window] = (WindowTemplate){.type = WINDOW_TYPE_NORMAL};
    }
}

static int32_t GetSelectedEntry(void)
{
    return sStarterMenu.input.currPage * sStarterMenu.input.entriesPerPage + sStarterMenu.input.menuIndex;
}

static int32_t GetEntrySpecies(int32_t entry)
{
    return entry == ENTRY_RANDOM ? MONSTER_NONE : sStarterChoices[entry - 1];
}

// A partner chosen at random is never the hero's species.
static int32_t ChooseRandomSpecies(void)
{
    int32_t index;

    if (sStarterMenu.hero == MONSTER_NONE) {
        return sStarterChoices[RandInt(STARTER_CHOICE_COUNT)];
    }
    index = RandInt(STARTER_CHOICE_COUNT - 1);
    if (sStarterChoices[index] == sStarterMenu.hero) {
        index = STARTER_CHOICE_COUNT - 1;
    }
    return sStarterChoices[index];
}

static void DrawList(void)
{
    MenuInput *menu = &sStarterMenu.input;
    char pageText[12];

    AppendNumber(AppendText(AppendNumber(pageText, menu->currPage + 1), "/"), menu->pagesCount);
    ClearWindow(LIST_WINDOW_ID);
    BeginWindowText(LIST_WINDOW_ID);
    PrintText(LIST_WINDOW_ID, TITLE_X, 0, sStarterMenu.hero == MONSTER_NONE ? "Who will you be?" : "Who will be your partner?");
    PrintText(LIST_WINDOW_ID, PAGE_RIGHT_X - GetStringLineWidth(pageText), 0, pageText);
    for (int32_t row = 0; row < menu->currPageEntries; row++) {
        int32_t entry = menu->currPage * menu->entriesPerPage + row;
        int32_t species = GetEntrySpecies(entry);

        PrintText(LIST_WINDOW_ID, ENTRY_X, GetMenuEntryYCoord(menu, row), species == MONSTER_NONE ? "Random" : GetMonSpecies(species));
    }
    EndWindowText(LIST_WINDOW_ID);
}

static void DrawPortrait(int32_t species)
{
    PortraitFile *file = species == MONSTER_NONE ? NULL : OpenPortrait(species);

    ClearWindow(PORTRAIT_WINDOW_ID);
    BeginWindowText(PORTRAIT_WINDOW_ID);
    if (file != NULL) {
        const PortraitImage *image = &file->images[0];

        for (int32_t color = 0; color < PALETTE_COLORS; color++) {
            SetTopPaletteColor(PORTRAIT_PALETTE * PALETTE_COLORS + color, image->palette[color]);
        }
        DrawPortraitOnTilemap(gWindows, gTopWindowTilemaps, PORTRAIT_WINDOW_ID, image->tiles, PORTRAIT_PALETTE);
        gTopTilemapsChanged = true;
        CloseFile(file);
    }
    EndWindowText(PORTRAIT_WINDOW_ID);
}

static void DrawSelected(void)
{
    int32_t species = GetEntrySpecies(GetSelectedEntry());
    char text[48];

    ClearWindow(INFO_WINDOW_ID);
    BeginWindowText(INFO_WINDOW_ID);
    if (species == MONSTER_NONE) {
        PrintText(INFO_WINDOW_ID, INFO_TEXT_X, NAME_Y, NAME_COLOR "Random");
        PrintText(INFO_WINDOW_ID, INFO_TEXT_X, TYPE_Y, "Any Pok\xe9mon on\nthe list.");
    }
    else {
        int32_t secondType = GetPokemonType(species, 1);

        AppendText(AppendText(text, NAME_COLOR), GetMonSpecies(species));
        PrintText(INFO_WINDOW_ID, INFO_TEXT_X, NAME_Y, text);
        PrintText(INFO_WINDOW_ID, INFO_TEXT_X, TYPE_Y, "Type:");
        PrintText(INFO_WINDOW_ID, TYPE_1_X, TYPE_Y, gFormattedTypeStrings[GetPokemonType(species, 0)]);
        if (secondType != TYPE_NONE) {
            PrintText(INFO_WINDOW_ID, TYPE_2_X, TYPE_Y, gFormattedTypeStrings[secondType]);
        }
        AppendText(AppendNumber(AppendText(text, "It has a 1 in "), GetShinyOdds(species)), " chance to be shiny.");
        PrintText(INFO_WINDOW_ID, TEXT_X, CHANCE_Y, text);
    }
    PrintText(
        INFO_WINDOW_ID, TEXT_X, KEYS_Y,
        sStarterMenu.hero == MONSTER_NONE ? "L/R: Page     A: Choose     B: Back" : "L/R: Page     A: Choose"
    );
    EndWindowText(INFO_WINDOW_ID);
    DrawPortrait(species);
}

static void ShowInfoWindows(void)
{
    WindowTemplates windows;

    ClearTemplates(&windows);
    windows.id[0] = (WindowTemplate){
        .type = WINDOW_TYPE_NORMAL,
        .pos = {INFO_WINDOW_X, INFO_WINDOW_Y},
        .width = INFO_WINDOW_WIDTH,
        .height = INFO_WINDOW_HEIGHT,
        .totalHeight = INFO_WINDOW_HEIGHT,
    };
    // Drawn after the info window, so it covers that window's corner
    windows.id[1] = (WindowTemplate){
        .type = WINDOW_TYPE_PORTRAIT,
        .pos = {INFO_WINDOW_X + 1, INFO_WINDOW_Y + 1},
        .width = PORTRAIT_SIZE,
        .height = PORTRAIT_SIZE,
        .totalHeight = PORTRAIT_SIZE,
    };
    ShowTopWindows(&windows, true, true);
}

static void ShowListWindow(void)
{
    int32_t height = CalcEntriesTotalHeight(ENTRIES_PER_PAGE, MENU_ENTRY_HEIGHT) + 2;

    ClearTemplates(&sStarterMenu.windows);
    sStarterMenu.windows.id[0] = (WindowTemplate){
        .type = WINDOW_TYPE_WITH_HEADER,
        .pos = {1, 2},
        .width = LIST_WINDOW_WIDTH,
        .height = height,
        .totalHeight = height,
        .header = &sListHeader,
    };
    ShowWindows(&sStarterMenu.windows, true, true);
}

void ResetStarterChoice(void)
{
    sHeroPicked = false;
    sQuizHeroStep = QUIZ_HERO_REVEALED;
}

void OpenStarterMenu(int32_t hero)
{
    sStarterMenu.hero = hero;
    SaveTopWindows();
    ShowQuizBackgroundOnTop();
    ShowInfoWindows();
    ShowListWindow();
    CreateMenuOnWindow(&sStarterMenu.input, ENTRY_COUNT, ENTRIES_PER_PAGE, LIST_WINDOW_ID);
    DrawList();
    DrawSelected();
}

int32_t UpdateStarterMenu(void)
{
    MenuInput *menu = &sStarterMenu.input;
    int32_t previousEntry = GetSelectedEntry();
    int32_t previousPage = menu->currPage;

    UpdateQuizBackgroundOnTop();
    if (gRealInputs.repeated & BUTTON_L) {
        MenuScrollLeft(menu);
        PlayMenuSoundEffect(MENU_SOUND_PAGE);
    }
    else if (gRealInputs.repeated & BUTTON_R) {
        MenuScrollRight(menu);
        PlayMenuSoundEffect(MENU_SOUND_PAGE);
    }
    MenuCursorUpdate(menu, true);
    if (menu->currPage != previousPage) {
        DrawList();
    }
    if (GetSelectedEntry() != previousEntry) {
        DrawSelected();
    }

    switch (GetKeyPress(menu)) {
        case MENU_KEY_A: {
            int32_t species = GetEntrySpecies(GetSelectedEntry());

            PlayMenuSoundEffect(MENU_SOUND_ACCEPT);
            return species == MONSTER_NONE ? ChooseRandomSpecies() : species;
        }
        case MENU_KEY_B:
            if (sStarterMenu.hero == MONSTER_NONE) {
                PlayMenuSoundEffect(MENU_SOUND_BACK);
                return STARTER_MENU_BACK;
            }
            break;
    }
    return STARTER_MENU_OPEN;
}

void CloseStarterMenu(void)
{
    ClearTemplates(&sStarterMenu.windows);
    ShowWindows(&sStarterMenu.windows, true, true);
    RestoreTopWindows();
    HideQuizBackgroundOnTop();
}

void StartWithHero(int32_t species)
{
    sHeroPicked = true;
    gQuizTracker->starter = species;
    CopyMonsterNameToBuffer(gFormatBuffer_Monsters, species);
    gQuizTracker->state = QUIZ_STATE_STARTER_REVEAL;
}

// The quiz's reveal of the hero reads the portrait without checking that the species has one.
void ShowStarterPortraitIfAny(void)
{
    if (HasPortrait(gQuizTracker->starter, 0)) {
        ShowStarterPortrait();
    }
}

// Keeps the portrait of the reveal on the screen while it asks.
static void AskToKeepHero(void)
{
    PortraitFile *file = OpenPortrait(gQuizTracker->starter);
    DialoguePortrait portrait = {
        .file = file,
        .images = file->images,
        .pos = {HERO_PORTRAIT_X, HERO_PORTRAIT_Y},
        .expression = HERO_PORTRAIT_EXPRESSION,
        .isFlipped = true,
    };

    CopyMonsterNameToBuffer(gFormatBuffer_Monsters, gQuizTracker->starter);
    OpenMenuDialogue(
        "#+Do you want to be $m0?", 0, ANSWER_KEEP_HERO, sQuizHeroAnswers, NULL, 3, 0, &portrait, QUIZ_DIALOGUE_FLAGS
    );
    CloseFile(file);
    sQuizHeroStep = QUIZ_HERO_AWAIT_ANSWER;
}

static void AwaitKeepHeroAnswer(void)
{
    int32_t answer;

    if (UpdateMenuDialogue(&answer) != 0) {
        return;
    }
    if (answer == ANSWER_KEEP_HERO) {
        gQuizTracker->state = QUIZ_STATE_PARTNER_PROMPT;
        sQuizHeroStep = QUIZ_HERO_REVEALED;
    }
    else if (answer == ANSWER_PICK_ANOTHER) {
        OpenStarterMenu(MONSTER_NONE);
        sQuizHeroStep = QUIZ_HERO_CHOOSE_ANOTHER;
    }
    else {
        AskToKeepHero();
    }
}

static void ChooseAnotherHero(void)
{
    int32_t species = UpdateStarterMenu();

    if (species == STARTER_MENU_OPEN) {
        return;
    }
    CloseStarterMenu();
    if (species == STARTER_MENU_BACK) {
        AskToKeepHero();
    }
    else {
        StartWithHero(species);
        sQuizHeroStep = QUIZ_HERO_REVEALED;
    }
}

void AwaitHeroConfirmation(void)
{
    if (sHeroPicked) {
        AwaitRevealEnd();
        return;
    }
    switch (sQuizHeroStep) {
        case QUIZ_HERO_REVEALED: {
            int32_t unused;

            if (UpdateMenuDialogue(&unused) == 0) {
                AskToKeepHero();
            }
            break;
        }
        case QUIZ_HERO_AWAIT_ANSWER:
            AwaitKeepHeroAnswer();
            break;
        case QUIZ_HERO_CHOOSE_ANOTHER:
            ChooseAnotherHero();
            break;
    }
}

void OpenPartnerMenuOrList(int32_t hero)
{
    if (sHeroPicked) {
        OpenStarterMenu(hero);
    }
    else {
        OpenPartnerMenu(hero);
    }
}

uint32_t HandlePartnerMenuOrList(void)
{
    int32_t species;

    if (!sHeroPicked) {
        return HandlePartnerMenuInput();
    }
    species = UpdateStarterMenu();
    return species >= 0 ? (uint32_t)species : PARTNER_MENU_WAITING;
}

void ClosePartnerMenuOrList(void)
{
    if (sHeroPicked) {
        CloseStarterMenu();
    }
    else {
        ClosePartnerMenu();
    }
}
