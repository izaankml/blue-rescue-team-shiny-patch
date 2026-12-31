// The summary and the IQ skills of a team member in a dungeon. Up and Down in the summary go to the
// next member. The IQ skills are listed in groups, with Left and Right to turn the page.

#include "dungeon_menu.h"
#include "iq_skills.h"
#include "summary.h"

#define SUMMARY_FRAME_ACTION 28
#define SUB_MENU_X 22
#define MAIN_WINDOW_X 2
#define MAIN_WINDOW_Y 2
#define MAIN_WINDOW_WIDTH 18
#define MAIN_WINDOW_HEIGHT 14
#define SCROLLED_WINDOW_HEIGHT 18
#define HIDDEN_ROWS 2
#define HEADER_HEIGHT 16
#define HEADER_ROWS 2
#define HEADER_WIDTH 10
#define TITLE_X 16
#define SKILL_X 12
#define NO_SKILLS_Y 32
#define SKILL_DIVIDER_WIDTH 128
#define SCROLL_FRAMES 6
#define MAX_TABS 5
#define NAME_WINDOW 1
#define ACTION_INFO 12
#define ACTION_SWITCH_SKILL 40
#define SOUND_SWITCH_SKILL 0x133
#define TOUCHED_UP_ARROW 1
#define TOUCHED_DOWN_ARROW 2
#define ICON_STAR "\x87\x42"
#define ICON_BLANK "\x87\x40"

typedef struct SummaryScreen
{
    int32_t slot;
    Entity *member;
    int32_t tabs[MAX_TABS]; // Ends with SUMMARY_TAB_NONE
    int32_t tabCount;
    int32_t tab;
    int32_t chosenTab; // Kept while passing over members that only have one
    int32_t row;
    int32_t statusCount;
    SummaryInfo info;
    SummaryTabContents contents;
} SummaryScreen;

typedef struct IQScreen
{
    Entity *member;
    uint8_t skills[IQ_SKILL_SLOTS];
    int32_t pageCount;
    int32_t page;
    int32_t entry;
    WindowTemplate window;
} IQScreen;

typedef enum ScreenEvent
{
    SCREEN_CHANGED,
    SCREEN_CLOSED,
} ScreenEvent;

extern MenuInput gDungeonMenu;
extern int32_t gDungeonSubMenuItemsCount;
extern int32_t gMemberMenuCursor;
extern const TapZone gSummaryArrowZones[];
extern const char *const gText_IQSkills;
extern const char *const gText_NoIQ;

void DungeonShowWindows(const WindowTemplates *templates, bool clearFirst);
void ResetDungeonWindows(int32_t kind, const char *name);void ResetTouchScreenMenuInput(TouchScreenMenuInput *input);
bool IsScreenTouched(void);
int32_t GetTouchedArrow(int32_t windowId, const TapZone *zones);
void ShowDownArrowSprite(void);
void ShowUpArrowSprite(void);
void ScrollDownWindow(int32_t windowId);
void ScrollUpWindow(int32_t windowId);
void ShowStatusDescription(int32_t status);
void ShowIQDescription(uint8_t skill);
void ResetDungeonMenu(void);
void AddActionToDungeonSubMenu(int32_t action, int32_t text);
void CreateDungeonMenuSubWindow(const WindowTemplate *mainWindow, int32_t x);
bool CanSubMenuItemBeChosen(int32_t entry);
void ChangeDungeonCameraPos(const int16_t *position, int32_t unk1, int32_t unk2, int32_t unk3);
void LoadIQSkills(Entity *entity);
bool CannotAct(Entity *entity, bool checksMore);
void PlaySoundEffect(int32_t sound);
void PlayDungeonStartButtonSE(void);
void PlayDungeonCancelSE(void);
void PlayDungeonConfirmationSE(void);
// The sound of a cursor is left out in a list with a single entry.
void PlayDungeonCursorSE(bool isCursor);

static WindowHeader sHeader;

static bool IsRightPressed(void)
{
    return (gRealInputs.pressed & BUTTON_RIGHT) || gDungeonMenu.touchScreen.right;
}

static bool IsLeftPressed(void)
{
    return (gRealInputs.pressed & BUTTON_LEFT) || gDungeonMenu.touchScreen.left;
}

static bool IsAcceptPressed(void)
{
    return (gRealInputs.pressed & BUTTON_A) || gDungeonMenu.touchScreen.accept;
}

static bool IsBackPressed(void)
{
    return (gRealInputs.pressed & BUTTON_B) || gDungeonMenu.touchScreen.back;
}

static void ClearWindowTemplates(WindowTemplates *windows)
{
    for (int32_t window = 0; window < MAX_WINDOWS; window++) {
        windows->id[window] = (WindowTemplate){.type = WINDOW_TYPE_NORMAL};
    }
}

static WindowTemplate GetIQWindow(int32_t height)
{
    return (WindowTemplate){
        .type = WINDOW_TYPE_WITH_HEADER,
        .pos = {MAIN_WINDOW_X, MAIN_WINDOW_Y},
        .width = MAIN_WINDOW_WIDTH,
        .height = height,
        .totalHeight = height,
        .header = &sHeader,
    };
}

// Has room for a line above and below the visible ones, for the status problems to scroll.
static WindowTemplate GetSummaryWindow(void)
{
    WindowTemplate window = GetIQWindow(MAIN_WINDOW_HEIGHT);

    window.totalHeight = SCROLLED_WINDOW_HEIGHT;
    window.hiddenRows = HIDDEN_ROWS;
    return window;
}

static void SetHeader(int32_t page, int32_t pageCount)
{
    sHeader = (WindowHeader){.count = pageCount, .currentId = page, .width = HEADER_WIDTH};
}

static void SetUpMenu(int32_t entryCount, int32_t entry)
{
    gDungeonMenu.windowId = 0;
    gDungeonMenu.currPage = sHeader.currentId;
    gDungeonMenu.pagesCount = sHeader.count;
    gDungeonMenu.leftRightArrowsPos = (Position){(MAIN_WINDOW_X + 15) * 8, (MAIN_WINDOW_Y + 1) * 8 - 2};
    gDungeonMenu.unk14.x = 0;
    gDungeonMenu.unk4 = 0;
    gDungeonMenu.firstEntryY = HEADER_HEIGHT;
    gDungeonMenu.entryHeight = MENU_ENTRY_HEIGHT * 256;
    gDungeonMenu.menuIndex = entry;
    gDungeonMenu.currPageEntries = entryCount;
    gDungeonMenu.entriesPerPage = entryCount == 0 ? 0 : SHOWN_STATUSES;
    ResetTouchScreenMenuInput(&gDungeonMenu.touchScreen);
}

// The cursor stays in place for the frame in which the screen changes.
static void RunLastFrame(void)
{
    if (gDungeonMenu.currPageEntries != 0) {
        AddMenuCursorSprite(&gDungeonMenu);
    }
    DungeonRunFrameActions(SUMMARY_FRAME_ACTION);
}

// Opens a menu beside the list, and returns the chosen action, or ACTION_NOTHING.
static int32_t ChooseAction(
    const WindowTemplate *mainWindow, const int32_t *actions, int32_t actionCount, int32_t unusableAction
)
{
    ResetDungeonMenu();
    gDungeonSubMenuItemsCount = 0;
    PlayDungeonConfirmationSE();
    for (int32_t index = 0; index < actionCount; index++) {
        AddActionToDungeonSubMenu(actions[index], 0);
    }
    if (unusableAction != ACTION_NOTHING) {
        SetActionUnusableInDungeonSubMenu(unusableAction);
    }
    CreateDungeonMenuSubWindow(mainWindow, SUB_MENU_X);
    while (true) {
        AddMenuCursorSprite(&gDungeonMenu);
        DungeonRunFrameActions(SUMMARY_FRAME_ACTION);
        if (gRealInputs.repeated & BUTTON_DOWN) {
            PlayDungeonCursorSE(true);
            MoveMenuCursorDownWrapAround(&gDungeonMenu, true);
        }
        if (gRealInputs.repeated & BUTTON_UP) {
            PlayDungeonCursorSE(true);
            MoveMenuCursorUpWrapAround(&gDungeonMenu, true);
        }
        if (IsAcceptPressed()) {
            if (CanSubMenuItemBeChosen(gDungeonMenu.menuIndex)) {
                PlayDungeonConfirmationSE();
                return actions[gDungeonMenu.menuIndex];
            }
            PlayDungeonCancelSE();
        }
        if (IsBackPressed()) {
            PlayDungeonCancelSE();
            return ACTION_NOTHING;
        }
    }
}

static bool IsOnlyAlongForJob(const EntityInfo *info)
{
    return info->joinedAt == JOINED_AT_GUEST || info->joinedAt == JOINED_AT_CLIENT;
}

static void SelectMember(SummaryScreen *screen, int32_t slot)
{
    static const int32_t memberTabs[] = {
        SUMMARY_TAB_STATS, SUMMARY_TAB_STATUS, SUMMARY_TAB_FEATURES, SUMMARY_TAB_INFO, SUMMARY_TAB_NONE,
    };

    screen->slot = slot;
    screen->member = gDungeon->teamPokemon[slot];
    if (IsOnlyAlongForJob(screen->member->info)) {
        screen->tabs[0] = SUMMARY_TAB_STATUS;
        screen->tabCount = 1;
        screen->tab = 0;
    }
    else {
        for (int32_t tab = 0; tab < MAX_TABS; tab++) {
            screen->tabs[tab] = memberTabs[tab];
        }
        screen->tabCount = MAX_TABS - 1;
        screen->tab = screen->chosenTab;
    }
    screen->info.firstStatus = 0;
    screen->row = 0;
}

static void PointAtMember(const SummaryScreen *screen)
{
    int32_t entry = 0;

    TryPointCameraToMonster(screen->member, false);
    ChangeDungeonCameraPos(&screen->member->posX, 0, 1, 1);
    // The menu of the team lists the members in this order.
    for (int32_t slot = 0; slot < screen->slot; slot++) {
        entry += EntityIsValid(gDungeon->teamPokemon[slot]);
    }
    gMemberMenuCursor = entry;
}

// Returns false if there is no other member.
static bool SelectNeighbor(SummaryScreen *screen, int32_t step)
{
    int32_t slot = screen->slot;

    do {
        slot = (slot + step + MAX_TEAM_MEMBERS) % MAX_TEAM_MEMBERS;
    } while (slot != screen->slot && !EntityIsValid(gDungeon->teamPokemon[slot]));
    if (slot == screen->slot) {
        return false;
    }
    PlayDungeonCursorSE(false);
    RunLastFrame();
    SelectMember(screen, slot);
    PointAtMember(screen);
    return true;
}

static void DrawSummary(SummaryScreen *screen, bool showsName)
{
    WindowTemplates windows;

    SetHeader(screen->tab, screen->tabCount);
    ClearWindowTemplates(&windows);
    windows.id[0] = GetSummaryWindow();
    if (showsName) {
        windows.id[NAME_WINDOW] = gSummaryNameWindow;
    }
    DungeonShowWindows(&windows, true);
    SetSummaryInfoFromEntityWithColors(&screen->info, screen->member);
    ShowPokemonSummaryWindow(screen->tabs[screen->tab], screen->tab, &screen->info, &screen->contents, 0);
    if (showsName) {
        PrintSummaryName(&screen->info, NAME_WINDOW);
    }

    screen->statusCount = 0;
    if (screen->tabs[screen->tab] == SUMMARY_TAB_STATUS) {
        while (screen->statusCount < SHOWN_STATUSES && screen->contents.statuses[screen->statusCount] != 0) {
            screen->statusCount++;
        }
    }
    SetUpMenu(screen->statusCount, screen->row);
}

static void ScrollStatuses(SummaryScreen *screen, int32_t step)
{
    for (int32_t frame = 0; frame < SCROLL_FRAMES; frame++) {
        if (step > 0) {
            ScrollDownWindow(0);
        }
        else {
            ScrollUpWindow(0);
        }
        DungeonRunFrameActions(SUMMARY_FRAME_ACTION);
    }
    screen->info.firstStatus += step;
    screen->row = step > 0 ? SHOWN_STATUSES - 1 : 0;
}

static void TurnTab(SummaryScreen *screen, int32_t step)
{
    PlayDungeonCursorSE(false);
    RunLastFrame();
    screen->tab = (screen->tab + step + screen->tabCount) % screen->tabCount;
    screen->chosenTab = screen->tab;
    screen->row = 0;
}

// Handles Up and Down in the list of status problems, which go to the next member at its ends.
// Returns whether the screen has to be drawn again.
static bool MoveThroughStatuses(SummaryScreen *screen, int32_t touchedArrow)
{
    bool canScrollDown = screen->contents.statuses[SHOWN_STATUSES] != 0;
    bool canScrollUp = screen->info.firstStatus != 0;

    if (touchedArrow == TOUCHED_DOWN_ARROW && canScrollDown) {
        PlayDungeonCursorSE(false);
        ScrollStatuses(screen, 1);
        return true;
    }
    if (touchedArrow == TOUCHED_UP_ARROW && canScrollUp) {
        PlayDungeonCursorSE(false);
        ScrollStatuses(screen, -1);
        return true;
    }
    if (gRealInputs.repeated & BUTTON_DOWN) {
        if (gDungeonMenu.menuIndex == screen->statusCount - 1) {
            if (canScrollDown) {
                PlayDungeonCursorSE(true);
                ScrollStatuses(screen, 1);
                return true;
            }
            if (SelectNeighbor(screen, 1)) {
                return true;
            }
        }
        PlayDungeonCursorSE(true);
        MoveMenuCursorDownWrapAround(&gDungeonMenu, false);
    }
    else if (gRealInputs.repeated & BUTTON_UP) {
        if (gDungeonMenu.menuIndex == 0) {
            if (canScrollUp) {
                PlayDungeonCursorSE(true);
                ScrollStatuses(screen, -1);
                return true;
            }
            if (SelectNeighbor(screen, -1)) {
                return true;
            }
        }
        PlayDungeonCursorSE(true);
        MoveMenuCursorUpWrapAround(&gDungeonMenu, false);
    }
    return false;
}

static ScreenEvent AwaitSummaryEvent(SummaryScreen *screen)
{
    static const int32_t statusActions[] = {ACTION_INFO};
    WindowTemplate window = GetSummaryWindow();

    while (true) {
        int32_t touchedArrow;

        AddMenuCursorSprite(&gDungeonMenu);
        touchedArrow = GetTouchedArrow(0, gSummaryArrowZones);
        if (screen->statusCount != 0) {
            if (screen->contents.statuses[SHOWN_STATUSES] != 0) {
                ShowDownArrowSprite();
            }
            if (screen->info.firstStatus != 0) {
                ShowUpArrowSprite();
            }
        }
        DungeonRunFrameActions(SUMMARY_FRAME_ACTION);

        if (screen->tabCount > 1 && !IsScreenTouched() && (IsRightPressed() || IsLeftPressed())) {
            TurnTab(screen, IsRightPressed() ? 1 : -1);
            return SCREEN_CHANGED;
        }
        if (screen->statusCount != 0) {
            if (MoveThroughStatuses(screen, touchedArrow)) {
                return SCREEN_CHANGED;
            }
        }
        else if (!IsScreenTouched() && (gRealInputs.repeated & (BUTTON_DOWN | BUTTON_UP))) {
            if (SelectNeighbor(screen, gRealInputs.repeated & BUTTON_DOWN ? 1 : -1)) {
                return SCREEN_CHANGED;
            }
        }
        if (IsScreenTouched()) {
            continue;
        }

        if (screen->statusCount != 0 && ((gRealInputs.pressed & BUTTON_START) || IsAcceptPressed())) {
            int32_t status = screen->contents.statuses[gDungeonMenu.menuIndex];

            screen->row = gDungeonMenu.menuIndex;
            if (gRealInputs.pressed & BUTTON_START) {
                PlayDungeonStartButtonSE();
            }
            else {
                // The menu's window takes the place of the one with the name.
                DrawSummary(screen, false);
                if (ChooseAction(&window, statusActions, 1, ACTION_NOTHING) == ACTION_NOTHING) {
                    RunLastFrame();
                    return SCREEN_CHANGED;
                }
            }
            ShowStatusDescription(status);
            return SCREEN_CHANGED;
        }
        if (IsAcceptPressed()) {
            PlayDungeonConfirmationSE();
            return SCREEN_CLOSED;
        }
        if (IsBackPressed()) {
            PlayDungeonCancelSE();
            return SCREEN_CLOSED;
        }
    }
}

void ShowTeamMemberSummary(const ActionContainer *action)
{
    SummaryScreen screen;

    screen.chosenTab = 0;
    SelectMember(&screen, action->teamSlot);
    do {
        DrawSummary(&screen, true);
    } while (AwaitSummaryEvent(&screen) != SCREEN_CLOSED);
    RunLastFrame();
    ResetDungeonWindows(0, NULL);
}

static void ListIQSkills(IQScreen *screen, Entity *member)
{
    SummaryInfo info;
    int32_t slotCount;

    SetSummaryInfoFromEntityWithColors(&info, member);
    slotCount = ListGroupedIQSkills(screen->skills, info.iq);
    screen->member = member;
    screen->pageCount = slotCount == 0 ? 1 : (slotCount + IQ_SKILLS_PER_PAGE - 1) / IQ_SKILLS_PER_PAGE;
    screen->page = 0;
    screen->entry = 0;
}

// Prints the skills of the page, and fits the window to them.
static void DrawIQPage(IQScreen *screen)
{
    WindowTemplates windows;
    const uint8_t *pageSkills = &screen->skills[screen->page * IQ_SKILLS_PER_PAGE];
    int32_t skillCount;
    int32_t height;

    SetHeader(screen->page, screen->pageCount);
    SetUpMenu(IQ_SKILLS_PER_PAGE, screen->entry);
    skillCount = SpaceOutIQPage(&gDungeonMenu, pageSkills);
    height = GetIQPageHeight(skillCount) + HEADER_ROWS;
    screen->window = GetIQWindow(height > MAIN_WINDOW_HEIGHT ? height : MAIN_WINDOW_HEIGHT);
    ClearWindowTemplates(&windows);
    windows.id[0] = screen->window;
    DungeonShowWindows(&windows, true);

    BeginWindowText(0);
    PrintFormattedStringOnWindow(screen->page * 8 + TITLE_X, 0, gText_IQSkills, 0, '\0');
    for (int32_t entry = 0; entry < skillCount; entry++) {
        bool isSet = IsIQSkillSet(screen->member->info->iqSkillMenuFlags, 1 << pageSkills[entry]);
        const char *icon = isSet ? ICON_STAR : ICON_BLANK;
        int32_t nameX = SKILL_X + GetStringLineWidth(icon);
        int32_t y = DrawIQDivider(&gDungeonMenu, entry, SKILL_DIVIDER_WIDTH);

        PrintFormattedStringOnWindow(SKILL_X, y, icon, 0, '\0');
        PrintFormattedStringOnWindow(nameX, y, GetIQSkillName(pageSkills[entry]), 0, '\0');
    }
    if (skillCount == 0) {
        PrintFormattedStringOnWindow(SKILL_X, NO_SKILLS_Y, gText_NoIQ, 0, '\0');
    }
    EndWindowText(0);
}

// Offers to switch a skill on or off, or to read about it.
static void HandleChosenSkill(IQScreen *screen, int32_t skill)
{
    static const int32_t skillActions[] = {ACTION_SWITCH_SKILL, ACTION_INFO};
    int32_t unusableAction = CannotAct(screen->member, true) ? ACTION_SWITCH_SKILL : ACTION_NOTHING;

    switch (ChooseAction(&screen->window, skillActions, 2, unusableAction)) {
        case ACTION_SWITCH_SKILL:
            PlaySoundEffect(SOUND_SWITCH_SKILL);
            ToggleIQSkill(screen->member->info->iqSkillMenuFlags, skill);
            RunLastFrame();
            break;
        case ACTION_INFO:
            ShowIQDescription(skill);
            break;
        default:
            RunLastFrame();
            break;
    }
}

static ScreenEvent AwaitIQEvent(IQScreen *screen)
{
    while (true) {
        int32_t skill;

        AddMenuCursorSprite(&gDungeonMenu);
        DungeonRunFrameActions(SUMMARY_FRAME_ACTION);
        if (gRealInputs.repeated & BUTTON_DOWN) {
            PlayDungeonCursorSE(true);
            MoveMenuCursorDownWrapAround(&gDungeonMenu, true);
        }
        if (gRealInputs.repeated & BUTTON_UP) {
            PlayDungeonCursorSE(true);
            MoveMenuCursorUpWrapAround(&gDungeonMenu, true);
        }
        if (IsScreenTouched()) {
            continue;
        }
        screen->entry = gDungeonMenu.menuIndex;
        skill = screen->skills[screen->page * IQ_SKILLS_PER_PAGE + screen->entry];

        if (screen->pageCount > 1 && (IsRightPressed() || IsLeftPressed())) {
            int32_t step = IsRightPressed() ? 1 : -1;

            PlayDungeonCursorSE(false);
            RunLastFrame();
            screen->page = (screen->page + step + screen->pageCount) % screen->pageCount;
            return SCREEN_CHANGED;
        }
        if (skill != 0 && (gRealInputs.pressed & BUTTON_START)) {
            PlayDungeonStartButtonSE();
            StopSpacingOutIQPage();
            ShowIQDescription(skill);
            return SCREEN_CHANGED;
        }
        if (skill != 0 && IsAcceptPressed()) {
            StopSpacingOutIQPage();
            HandleChosenSkill(screen, skill);
            return SCREEN_CHANGED;
        }
        if (IsAcceptPressed()) {
            PlayDungeonConfirmationSE();
            return SCREEN_CLOSED;
        }
        if (IsBackPressed()) {
            PlayDungeonCancelSE();
            return SCREEN_CLOSED;
        }
    }
}

void ShowTeamMemberIQ(const ActionContainer *action)
{
    IQScreen screen;

    ListIQSkills(&screen, gDungeon->teamPokemon[action->teamSlot]);
    do {
        DrawIQPage(&screen);
    } while (AwaitIQEvent(&screen) != SCREEN_CLOSED);
    RunLastFrame();
    StopSpacingOutIQPage();
    ResetDungeonWindows(0, NULL);
    LoadIQSkills(screen.member);
}
