// The settings menu: choices on the touch screen, help for the selected row on the top screen.
// Its last entry opens a page with the patch's buttons and credits.

#include "button_icons.h"
#include "settings.h"
#include "settings_menu.h"
#include "version.h"

#define ROW_TEXT_X 8
#define TITLE_TEXT_X 16
#define UNDERLINE_OFFSET 10
#define COLUMN_1 124
#define COLUMN_2 154
#define COLUMN_3 184
#define TEXT_SPEED_COLUMN_1 107
#define TEXT_SPEED_COLUMN_2 147
#define TEXT_SPEED_COLUMN_3 COLUMN_3

#define RATE_DIGITS 4
#define RATE_RIGHT_X 200
#define RATE_PREFIX_X 124

#define HELP_WINDOW_Y 3
#define HELP_WINDOW_WIDTH 24
#define HELP_WINDOW_HEIGHT 18
#define HELP_TITLE_COLOR "#C6"
#define HELP_LINE_HEIGHT 12
#define HELP_VALUE_X 104
#define HELP_BUTTONS_Y 130
#define MAX_CHOICES 4

// The game's text format writes a comma as ~2c and an apostrophe as ~27.

enum SettingsRow
{
    ROW_SHINY_RATE,
    ROW_NON_SHINY_RECRUITS,
    ROW_PERMANENT_RECRUITS,
    ROW_EXP_ALL,
    ROW_TEAM_CONTROL,
    ROW_PERSISTENT_PARTY,
    ROW_NO_WIND_WAIT,
    ROW_TEXT_SPEED,
    ROW_COUNT,
};

// The entry below the settings has no choices.
#define ENTRY_INFO ROW_COUNT
#define ENTRY_COUNT (ROW_COUNT + 1)
#define INFO_TITLE "Buttons and credits"

#define MENU_WINDOW_Y 2
#define MENU_WINDOW_WIDTH 28
#define INFO_WINDOW_WIDTH 26
#define INFO_WINDOW_HEIGHT 17
#define INFO_FIRST_LINE_Y 17
#define INFO_ITEM_HEIGHT 44

_Static_assert(INFO_WINDOW_WIDTH * INFO_WINDOW_HEIGHT <= MAX_WINDOW_TILES, "The info page has to fit in the windows' tiles");
_Static_assert(MENU_WINDOW_Y + INFO_WINDOW_HEIGHT + 1 <= CLEARED_WINDOW_ROWS, "The info page's frame has to be cleared");

enum MenuPage
{
    PAGE_SETTINGS,
    PAGE_CUSTOM_RATES,
    PAGE_EDIT_RATE,
    PAGE_INFO,
};

// Follows one tap from start to end, so the tap that opens a page does not also close it.
enum TapStep
{
    TAP_STEP_WAITING_FOR_RELEASE,
    TAP_STEP_READY,
    TAP_STEP_TOUCHED,
};

typedef struct Choice
{
    const char *text;
    int16_t x;
} Choice;

typedef struct SettingsRowInfo
{
    const char *label;
    const char *help;
    Choice choices[MAX_CHOICES];
    const char *choiceHelp[MAX_CHOICES];
    uint8_t *value;
    uint8_t choiceCount;
    bool onComesFirst; // The first choice stands for true
} SettingsRowInfo;

#define SWITCH(setting) .value = (uint8_t *)&gSettings.setting, .choiceCount = 2, .onComesFirst = true

static const SettingsRowInfo sRows[ROW_COUNT] = {
    [ROW_SHINY_RATE] = {
        .label = "Shiny rate",
        .help = "How often a Pok\xe9mon is shiny.",
        .choices = {{"Purist", 66}, {"Balanced", 101}, {"Parent", 147}, {"Custom", 184}},
        .value = &gSettings.shinyRate,
        .choiceCount = SHINY_RATE_COUNT,
    },
    [ROW_NON_SHINY_RECRUITS] = {
        .label = "Non-shiny recruits",
        .help = "Who may ask to join your team.",
        .choices = {{"Yes", COLUMN_1}, {"No", COLUMN_2}},
        .choiceHelp = {
            "Yes: any Pok\xe9mon may ask to join~2c\nif you have its Friend Area.",
            "No: only shiny Pok\xe9mon ask to join.",
        },
        SWITCH(recruitNonShiny),
    },
    [ROW_PERMANENT_RECRUITS] = {
        .label = "Permanent recruits",
        .help = "What happens to a new recruit when\na run goes wrong.",
        .choices = {{"On", COLUMN_1}, {"Off", COLUMN_2}},
        .choiceHelp = {
            "On: it stays with you~2c even if it\nfaints or the run fails.",
            "Off: it leaves if it faints or the\nrun fails.",
        },
        SWITCH(permanentRecruits),
    },
    [ROW_EXP_ALL] = {
        .label = "Exp All",
        .help = "Exp. for recruits who stayed home.\nThey get it the next time they enter\na dungeon.",
        .choices = {{"Off", COLUMN_1}, {"Half", COLUMN_2}, {"Full", COLUMN_3}},
        .choiceHelp = {
            "Off: they earn nothing.",
            "Half: they earn half of what the\nleader earned.",
            "Full: they earn as much as the\nleader.",
        },
        .value = &gSettings.expAllMode,
        .choiceCount = EXP_ALL_COUNT,
    },
    [ROW_TEAM_CONTROL] = {
        .label = "Team control",
        .help = "Who chooses your allies~27 actions.\nIn a dungeon~2c START switches it.\nWith GBA controls~2c it is L+START.",
        .choices = {{"Auto", COLUMN_1}, {"Manual", COLUMN_2}},
        .choiceHelp = {
            "Auto: they act on their own and\nfollow their tactics.",
            "Manual: you choose every action for\nevery team member.",
        },
        .value = (uint8_t *)&gSettings.teamControlManual,
        .choiceCount = 2,
    },
    [ROW_PERSISTENT_PARTY] = {
        .label = "Persistent party",
        .help = "Whether your team stays together at\nthe end of the day.",
        .choices = {{"On", COLUMN_1}, {"Off", COLUMN_2}},
        .choiceHelp = {
            "On: your allies stay until you send\nthem home.",
            "Off: your allies go home each day.",
        },
        SWITCH(persistentParty),
    },
    [ROW_NO_WIND_WAIT] = {
        .label = "No wind wait",
        .help = "Guards against being blown out of a\ndungeon while you wait for Pok\xe9mon\nto appear.",
        .choices = {{"On", COLUMN_1}, {"Off", COLUMN_2}},
        .choiceHelp = {
            "On: A+B stops passing turns once\nsomething is stirring.",
            "Off: A+B always passes a turn.",
        },
        SWITCH(noWindWait),
    },
    [ROW_TEXT_SPEED] = {
        .label = "Text speed",
        .help = "How fast messages appear. Scenes\nthat run by themselves keep their\nspeed.",
        .choices = {{"Normal", TEXT_SPEED_COLUMN_1}, {"Fast", TEXT_SPEED_COLUMN_2}, {"Instant", TEXT_SPEED_COLUMN_3}},
        .choiceHelp = {
            "Normal: the original speed.",
            "Fast: twice the original speed.",
            "Instant: a whole page at once.",
        },
        .value = &gSettings.textSpeed,
        .choiceCount = TEXT_SPEED_COUNT,
    },
};

static const char *const sGroupNames[SHINY_GROUP_COUNT] = {
    [SHINY_GROUP_NORMAL] = "Normal Pok\xe9mon",
    [SHINY_GROUP_LEGENDARY] = "Legendaries",
    [SHINY_GROUP_MYTHICAL] = "Celebi and Jirachi",
};

#define TAP_ZONE(row, choice) (1 + (row) * MAX_CHOICES + (choice))
#define TAP_CHOICE(row, choice, xStart, zoneWidth) {TAP_ZONE(row, choice), xStart, TAP_ROW(row), zoneWidth, 0}

static const TapZone sTapZones[] = {
    TAP_CHOICE(ROW_SHINY_RATE, 0, 66, 28),
    TAP_CHOICE(ROW_SHINY_RATE, 1, 101, 39),
    TAP_CHOICE(ROW_SHINY_RATE, 2, 147, 30),
    TAP_CHOICE(ROW_SHINY_RATE, 3, 184, 33),
    TAP_CHOICE(ROW_NON_SHINY_RECRUITS, 0, COLUMN_1, 28),
    TAP_CHOICE(ROW_NON_SHINY_RECRUITS, 1, COLUMN_2, 28),
    TAP_CHOICE(ROW_PERMANENT_RECRUITS, 0, COLUMN_1, 28),
    TAP_CHOICE(ROW_PERMANENT_RECRUITS, 1, COLUMN_2, 28),
    TAP_CHOICE(ROW_EXP_ALL, 0, COLUMN_1, 28),
    TAP_CHOICE(ROW_EXP_ALL, 1, COLUMN_2, 28),
    TAP_CHOICE(ROW_EXP_ALL, 2, COLUMN_3, 28),
    TAP_CHOICE(ROW_TEAM_CONTROL, 0, COLUMN_1, 28),
    TAP_CHOICE(ROW_TEAM_CONTROL, 1, COLUMN_2, 32),
    TAP_CHOICE(ROW_PERSISTENT_PARTY, 0, COLUMN_1, 28),
    TAP_CHOICE(ROW_PERSISTENT_PARTY, 1, COLUMN_2, 28),
    TAP_CHOICE(ROW_NO_WIND_WAIT, 0, COLUMN_1, 28),
    TAP_CHOICE(ROW_NO_WIND_WAIT, 1, COLUMN_2, 28),
    TAP_CHOICE(ROW_TEXT_SPEED, 0, TEXT_SPEED_COLUMN_1, 32),
    TAP_CHOICE(ROW_TEXT_SPEED, 1, TEXT_SPEED_COLUMN_2, 28),
    TAP_CHOICE(ROW_TEXT_SPEED, 2, TEXT_SPEED_COLUMN_3, 34),
    TAP_CHOICE(ENTRY_INFO, 0, ROW_TEXT_X, 100),
    {0},
};

static const WindowHeader sSettingsHeader = {.count = 1, .width = 9};
static const WindowHeader sCustomRatesHeader = {.count = 1, .width = 13};
static const WindowHeader sInfoHeader = {.count = 1, .width = 9};

static const char *const sNewButtons[] = {
    ICON_START " or~2c with GBA controls~2c " ICON_L "+" ICON_START "\n"
    "In a dungeon: switch team control\nbetween auto and manual.",
    ICON_L "+" ICON_A ICON_B ICON_X ICON_Y "\n"
    "In a dungeon: use a move. Holding " ICON_L "\nshows your moves.",
    ICON_A "+" ICON_B "+" ICON_START "+" ICON_SELECT "\n"
    "Restart the game without saving.",
};

typedef struct SettingsMenu
{
    ShowWindowsFunction showWindows;
    uint8_t page;
    uint8_t helpRow;
    uint8_t helpChoice;
    uint8_t tappedZone;
    uint8_t tapStep;
    MenuInput settingsInput;
    MenuInput ratesInput;
    NumberInput numberInput;
    WindowTemplates windows;
} SettingsMenu;

static SettingsMenu sMenu;

static int32_t GetChoice(const SettingsRowInfo *row)
{
    return row->onComesFirst ? !*row->value : *row->value;
}

static void SetChoice(const SettingsRowInfo *row, int32_t choice)
{
    *row->value = row->onComesFirst ? !choice : choice;
}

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

static char *AppendRate(char *end, uint32_t rate)
{
    char digits[8];
    char *firstDigit = &digits[sizeof(digits) - 1];

    *firstDigit = '\0';
    do {
        *--firstDigit = '0' + rate % 10;
        rate /= 10;
    } while (rate != 0);
    return AppendText(AppendText(end, "1 in "), firstDigit);
}

static void ClearTemplates(WindowTemplates *templates)
{
    for (int32_t window = 0; window < MAX_WINDOWS; window++) {
        templates->id[window] = (WindowTemplate){.type = WINDOW_TYPE_NORMAL};
    }
}

static int32_t CalcMenuHeight(int32_t entryCount, int32_t entryHeight)
{
    return CalcEntriesTotalHeight(entryCount, entryHeight) + 2;
}

static void ShowMenuWindow(int32_t width, int32_t height, const WindowHeader *header)
{
    ClearTemplates(&sMenu.windows);
    sMenu.windows.id[0] = (WindowTemplate){
        .type = WINDOW_TYPE_WITH_HEADER,
        .pos = {1, MENU_WINDOW_Y},
        .width = width,
        .height = height,
        .totalHeight = height,
        .header = header,
    };
    sMenu.showWindows(&sMenu.windows, true);
}

static void ShowHelpWindow(int32_t windowX)
{
    WindowTemplates windows;

    ClearTemplates(&windows);
    windows.id[0] = (WindowTemplate){
        .type = WINDOW_TYPE_NORMAL,
        .pos = {windowX, HELP_WINDOW_Y},
        .width = HELP_WINDOW_WIDTH,
        .height = HELP_WINDOW_HEIGHT,
        .totalHeight = HELP_WINDOW_HEIGHT,
    };
    ShowTopWindows(&windows, true, true);
}

static int32_t CountLines(const char *text)
{
    int32_t lines = 1;

    while (*text != '\0') {
        lines += *text++ == '\n';
    }
    return lines;
}

static void BeginHelp(const char *title)
{
    char text[40];

    ClearWindow(TOP_WINDOW_ID);
    BeginWindowText(TOP_WINDOW_ID);
    AppendText(AppendText(text, HELP_TITLE_COLOR), title);
    PrintText(TOP_WINDOW_ID, ROW_TEXT_X, 0, text);
}

static void EndHelp(const char *buttons)
{
    PrintText(TOP_WINDOW_ID, ROW_TEXT_X, HELP_BUTTONS_Y, buttons);
    EndWindowText(TOP_WINDOW_ID);
}

static void DrawRateHelp(int32_t rate, int32_t line)
{
    for (int32_t group = 0; group < SHINY_GROUP_COUNT; group++) {
        int32_t y = (line + group) * HELP_LINE_HEIGHT;
        char text[16];

        AppendRate(text, GetShinyRate(rate, group));
        PrintText(TOP_WINDOW_ID, ROW_TEXT_X, y, sGroupNames[group]);
        PrintText(TOP_WINDOW_ID, HELP_VALUE_X, y, text);
    }
}

static void DrawInfoHelp(void)
{
    BeginHelp(INFO_TITLE);
    PrintText(
        TOP_WINDOW_ID, ROW_TEXT_X, 2 * HELP_LINE_HEIGHT - 4,
        "The buttons this patch adds~2c and who\nmade it."
    );
    EndHelp("A: Open     B: Close");
}

static void DrawCredits(void)
{
    BeginHelp("Shiny Patch+ v" PATCH_VERSION);
    PrintText(
        TOP_WINDOW_ID, ROW_TEXT_X, 2 * HELP_LINE_HEIGHT - 6,
        "Based on the Shiny Patch for Red\nRescue Team by jtjanecek and the\nRogue Rescue Team developers.\n"
        "Team control follows Cipnit's patch.\nMove shortcuts follow Frostbyte's.\n"
        "Portraits: PMD SpriteCollab artists~2c\nall named in PORTRAIT_CREDITS.md.\n"
        "Not tested on a real Nintendo DS."
    );
    EndHelp("B: Back");
}

static void DrawSettingsHelp(void)
{
    int32_t rowIndex = sMenu.settingsInput.menuIndex;
    const SettingsRowInfo *row = &sRows[rowIndex];
    int32_t choice;
    int32_t line;

    if (rowIndex == ENTRY_INFO) {
        sMenu.helpRow = rowIndex;
        DrawInfoHelp();
        return;
    }
    choice = GetChoice(row);
    line = 2 + CountLines(row->help) + 1;
    sMenu.helpRow = rowIndex;
    sMenu.helpChoice = choice;

    BeginHelp(row->label);
    PrintText(TOP_WINDOW_ID, ROW_TEXT_X, 2 * HELP_LINE_HEIGHT - 4, row->help);
    if (rowIndex == ROW_SHINY_RATE) {
        DrawRateHelp(choice, line);
    }
    else {
        PrintText(TOP_WINDOW_ID, ROW_TEXT_X, line * HELP_LINE_HEIGHT - 4, row->choiceHelp[choice]);
    }
    if (rowIndex == ROW_SHINY_RATE && choice == SHINY_RATE_CUSTOM) {
        EndHelp("A: Set rates     B: Close");
    }
    else {
        EndHelp("Left/Right: Change     B: Close");
    }
}

static void DrawCustomRatesHelp(void)
{
    BeginHelp("Custom shiny rates");
    PrintText(
        TOP_WINDOW_ID, ROW_TEXT_X, 2 * HELP_LINE_HEIGHT - 4,
        "Set how rare a shiny is in each\ngroup.\n\n1 in 1 makes every Pok\xe9mon shiny.\n1 in 8192 is the rarest you can\nchoose."
    );
    if (sMenu.page == PAGE_EDIT_RATE) {
        EndHelp("Left/Right: Digit  A: Save  B: Cancel");
    }
    else {
        EndHelp("A: Change     B: Back");
    }
}

static void DrawSettings(void)
{
    ClearWindow(0);
    BeginWindowText(0);
    PrintText(0, TITLE_TEXT_X, 0, "Shiny Patch+");
    for (int32_t rowIndex = 0; rowIndex < ROW_COUNT; rowIndex++) {
        const SettingsRowInfo *row = &sRows[rowIndex];
        const Choice *chosen = &row->choices[GetChoice(row)];
        int32_t y = GetMenuEntryYCoord(&sMenu.settingsInput, rowIndex);

        PrintText(0, ROW_TEXT_X, y, row->label);
        for (int32_t choice = 0; choice < row->choiceCount; choice++) {
            PrintText(0, row->choices[choice].x, y, row->choices[choice].text);
        }
        AddDoubleUnderScoreHighlight(0, chosen->x, y + UNDERLINE_OFFSET, GetStringLineWidth(chosen->text), COLOR_WHITE);
    }
    PrintText(0, ROW_TEXT_X, GetMenuEntryYCoord(&sMenu.settingsInput, ENTRY_INFO), INFO_TITLE);
    EndWindowText(0);
}

static void OpenSettingsPage(int32_t selectedRow)
{
    sMenu.page = PAGE_SETTINGS;
    ShowMenuWindow(MENU_WINDOW_WIDTH, CalcMenuHeight(ENTRY_COUNT, MENU_ENTRY_HEIGHT), &sSettingsHeader);
    CreateMenuOnWindow(&sMenu.settingsInput, ENTRY_COUNT, ENTRY_COUNT, 0);
    sMenu.settingsInput.menuIndex = selectedRow;
    DrawSettings();
    DrawSettingsHelp();
}

static void PrepareRateInput(NumberInput *input, int32_t group)
{
    *input = (NumberInput){
        .initialValue = gSettings.customRates[group],
        .min = CUSTOM_RATE_MIN,
        .max = CUSTOM_RATE_MAX,
        .digitCount = RATE_DIGITS,
        .windowId = 0,
        .window = &sMenu.windows.id[0],
        .rightX = RATE_RIGHT_X,
        .y = GetMenuEntryYCoord(&sMenu.ratesInput, group),
    };
    StartNumberInput(input);
}

static void DrawCustomRates(void)
{
    ClearWindow(0);
    BeginWindowText(0);
    PrintText(0, TITLE_TEXT_X, 0, "Custom shiny rates");
    for (int32_t group = 0; group < SHINY_GROUP_COUNT; group++) {
        int32_t y = GetMenuEntryYCoord(&sMenu.ratesInput, group);

        PrintText(0, ROW_TEXT_X, y, sGroupNames[group]);
        PrintText(0, RATE_PREFIX_X, y, "1 in");
        if (sMenu.page == PAGE_EDIT_RATE && group == sMenu.ratesInput.menuIndex) {
            DrawNumberInput(&sMenu.numberInput);
        }
        else {
            NumberInput input;

            PrepareRateInput(&input, group);
            DrawNumberInput(&input);
        }
    }
    EndWindowText(0);
}

static void OpenCustomRatesPage(void)
{
    sMenu.page = PAGE_CUSTOM_RATES;
    ShowMenuWindow(
        MENU_WINDOW_WIDTH, CalcMenuHeight(SHINY_GROUP_COUNT, TWO_LINE_MENU_ENTRY_HEIGHT), &sCustomRatesHeader
    );
    CreateMenuOnWindowTwoLinesEntry(&sMenu.ratesInput, SHINY_GROUP_COUNT, SHINY_GROUP_COUNT, 0);
    DrawCustomRates();
    DrawCustomRatesHelp();
}

static void OpenInfoPage(void)
{
    sMenu.page = PAGE_INFO;
    sMenu.tapStep = TAP_STEP_WAITING_FOR_RELEASE;
    ShowMenuWindow(INFO_WINDOW_WIDTH, INFO_WINDOW_HEIGHT, &sInfoHeader);
    ClearWindow(0);
    BeginWindowText(0);
    PrintText(0, TITLE_TEXT_X, 0, "New buttons");
    for (uint32_t item = 0; item < sizeof(sNewButtons) / sizeof(sNewButtons[0]); item++) {
        PrintText(0, ROW_TEXT_X, INFO_FIRST_LINE_Y + item * INFO_ITEM_HEIGHT, sNewButtons[item]);
    }
    EndWindowText(0);
    DrawCredits();
}

static void ChangeChoice(const SettingsRowInfo *row, int32_t choice)
{
    SetChoice(row, choice);
    PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
    DrawSettings();
}

static void MoveCursor(MenuInput *menu)
{
    if (gRealInputs.repeated & BUTTON_DOWN) {
        PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
        MoveMenuCursorDownWrapAround(menu, true);
    }
    if (gRealInputs.repeated & BUTTON_UP) {
        PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
        MoveMenuCursorUpWrapAround(menu, true);
    }
}

// Handles a tap on one of the choices or on the info entry. Returns whether there was one.
static bool TapChoice(void)
{
    int32_t zone = GetTappedZone(&sMenu.settingsInput, sTapZones);
    bool isHeld = zone == sMenu.tappedZone;
    int32_t choice = (zone - 1) % MAX_CHOICES;
    const SettingsRowInfo *row;

    sMenu.tappedZone = zone;
    if (zone == 0 || isHeld) {
        return false;
    }
    sMenu.settingsInput.menuIndex = (zone - 1) / MAX_CHOICES;
    if (sMenu.settingsInput.menuIndex == ENTRY_INFO) {
        PlayMenuSoundEffect(MENU_SOUND_ACCEPT);
        OpenInfoPage();
        return true;
    }
    row =&sRows[sMenu.settingsInput.menuIndex];
    if (GetChoice(row) != choice) {
        ChangeChoice(row, choice);
    }
    else if (row->value == &gSettings.shinyRate && choice == SHINY_RATE_CUSTOM) {
        PlayMenuSoundEffect(MENU_SOUND_ACCEPT);
        OpenCustomRatesPage();
    }
    return true;
}

// Returns false if the player closes the menu from the info entry.
static bool UpdateInfoEntry(const MenuInput *menu)
{
    if (gRealInputs.pressed & BUTTON_A) {
        PlayMenuSoundEffect(MENU_SOUND_ACCEPT);
        OpenInfoPage();
        return true;
    }
    if ((gRealInputs.pressed & BUTTON_B) || menu->touchScreen.back) {
        PlayMenuSoundEffect(MENU_SOUND_BACK);
        return false;
    }
    if (menu->menuIndex != sMenu.helpRow) {
        DrawSettingsHelp();
    }
    return true;
}

static bool UpdateSettingsPage(void)
{
    MenuInput *menu = &sMenu.settingsInput;
    const SettingsRowInfo *row;
    int32_t choice;

    AddMenuCursorSprite(menu);
    MoveCursor(menu);
    if (TapChoice()) {
        if (sMenu.page == PAGE_SETTINGS) {
            DrawSettingsHelp();
        }
        return true;
    }
    if (menu->menuIndex == ENTRY_INFO) {
        return UpdateInfoEntry(menu);
    }

    row = &sRows[menu->menuIndex];
    choice = GetChoice(row);
    if (gRealInputs.repeated & BUTTON_LEFT) {
        ChangeChoice(row, choice == 0 ? row->choiceCount - 1 : choice - 1);
    }
    else if (gRealInputs.repeated & BUTTON_RIGHT) {
        ChangeChoice(row, choice == row->choiceCount - 1 ? 0 : choice + 1);
    }
    else if (gRealInputs.pressed & BUTTON_A) {
        PlayMenuSoundEffect(MENU_SOUND_ACCEPT);
        if (menu->menuIndex != ROW_SHINY_RATE || choice != SHINY_RATE_CUSTOM) {
            return false;
        }
        OpenCustomRatesPage();
        return true;
    }
    else if ((gRealInputs.pressed & BUTTON_B) || menu->touchScreen.back) {
        PlayMenuSoundEffect(MENU_SOUND_BACK);
        return false;
    }

    if (menu->menuIndex != sMenu.helpRow || GetChoice(row) != sMenu.helpChoice) {
        DrawSettingsHelp();
    }
    return true;
}

static void UpdateCustomRatesPage(void)
{
    MenuInput *menu = &sMenu.ratesInput;

    AddMenuCursorSprite(menu);
    MoveCursor(menu);
    if ((gRealInputs.pressed & BUTTON_A) || menu->touchScreen.accept) {
        PlayMenuSoundEffect(MENU_SOUND_ACCEPT);
        sMenu.page = PAGE_EDIT_RATE;
        PrepareRateInput(&sMenu.numberInput, menu->menuIndex);
        DrawCustomRates();
        DrawCustomRatesHelp();
    }
    else if ((gRealInputs.pressed & BUTTON_B) || menu->touchScreen.back) {
        PlayMenuSoundEffect(MENU_SOUND_BACK);
        OpenSettingsPage(ROW_SHINY_RATE);
    }
}

static void UpdateEditRatePage(void)
{
    switch (UpdateNumberInput(&sMenu.numberInput)) {
        case NUMBER_INPUT_CHANGED:
            DrawCustomRates();
            break;
        case NUMBER_INPUT_ACCEPTED:
            gSettings.customRates[sMenu.ratesInput.menuIndex] = sMenu.numberInput.value;
            // Fall through
        case NUMBER_INPUT_CANCELLED:
            sMenu.page = PAGE_CUSTOM_RATES;
            DrawCustomRates();
            DrawCustomRatesHelp();
            break;
    }
}

// Whether the player tapped the screen and let go. A finger still down from opening the page does not count.
static bool ScreenWasTapped(void)
{
    Position touch;
    bool isTouched;

    GetTouchPosition(&touch);
    isTouched = touch.x != TOUCH_POSITION_NONE;
    if (sMenu.tapStep == TAP_STEP_TOUCHED) {
        return !isTouched;
    }
    if (isTouched != (sMenu.tapStep == TAP_STEP_WAITING_FOR_RELEASE)) {
        sMenu.tapStep++;
    }
    return false;
}

static void UpdateInfoPage(void)
{
    if ((gRealInputs.pressed & (BUTTON_A | BUTTON_B)) || ScreenWasTapped()) {
        PlayMenuSoundEffect(MENU_SOUND_BACK);
        OpenSettingsPage(ENTRY_INFO);
    }
}

void OpenSettingsMenu(ShowWindowsFunction showWindows, int32_t helpWindowX)
{
    sMenu.showWindows = showWindows;
    sMenu.tappedZone = 0;
    ShowHelpWindow(helpWindowX);
    OpenSettingsPage(0);
}

void ShowSettingsSummary(const char *title)
{
    ShowHelpWindow(HELP_WINDOW_X_CENTERED);
    BeginHelp(title);
    for (int32_t rowIndex = 0; rowIndex < ROW_COUNT; rowIndex++) {
        const SettingsRowInfo *row = &sRows[rowIndex];
        int32_t y = (rowIndex + 2) * HELP_LINE_HEIGHT - 4;
        char text[32];
        char *end = AppendText(text, row->choices[GetChoice(row)].text);

        if (rowIndex == ROW_SHINY_RATE) {
            AppendRate(AppendText(end, "~2c "), GetShinyRate(gSettings.shinyRate, SHINY_GROUP_NORMAL));
        }
        PrintText(TOP_WINDOW_ID, ROW_TEXT_X, y, row->label);
        PrintText(TOP_WINDOW_ID, HELP_VALUE_X, y, text);
    }
    EndWindowText(TOP_WINDOW_ID);
}

bool UpdateSettingsMenu(void)
{
    switch (sMenu.page) {
        case PAGE_CUSTOM_RATES:
            UpdateCustomRatesPage();
            return true;
        case PAGE_EDIT_RATE:
            UpdateEditRatePage();
            return true;
        case PAGE_INFO:
            UpdateInfoPage();
            return true;
        default:
            return UpdateSettingsPage();
    }
}
