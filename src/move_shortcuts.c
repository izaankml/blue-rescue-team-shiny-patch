// Uses a move directly with L and A, B, X, or Y. The behavior follows Frostbyte's
// Move Shortcuts for Explorers of Sky: holding L lists the moves beside their
// buttons and holds back every other control except throwing with R. The item
// that R throws is listed below the moves.

#include "button_icons.h"
#include "dungeon_menu.h"
#include "menu.h"
#include "move_shortcuts.h"
#include "toolbox.h"

#define ICON_COLUMN_X 7
#define MOVE_COLUMN_X 12
#define LINKED_MOVE_COLUMN_X 17
#define PP_COLUMN_X 106
#define ITEM_COLUMN_X 22
#define DIVIDER_X 12
#define DIVIDER_WIDTH 120

enum MoveNameStyle
{
    MOVE_NAME_WITH_SET_ICON_AND_PP = 2,
};

typedef struct MoveNameOptions
{
    int32_t style;
    int32_t ppColumnX;
    bool isRed;
    bool isRedIfCharging;
} MoveNameOptions;

typedef struct Shortcut
{
    uint16_t button;
    const char *icon;
} Shortcut;

extern const char *const gText_MovesOf;
extern const char *const gText_TooScaredToAttack;

extern char gFormatBuffer_Monsters[];
extern char gFormatBuffer_Items[];
extern MenuInput gDungeonMenu;

void DungeonShowWindows(const WindowTemplates *templates, bool clearFirst);
void ResetDungeonWindows(int32_t kind, const char *name);
void SubstitutePlaceholderStringTags(char *dest, const Entity *entity, uint32_t color);
void WriteItemName(char *buffer, const Item *item);
void BufferMoveName(char *dest, const Move *move, const MoveNameOptions *options);
bool CanMonsterUseMove(Entity *entity, const Move *move, bool hasPPChecker);
bool ShouldRunAwayAndShowEffect(Entity *entity, bool showEffect);
int32_t GetTeamMemberIndex(const Entity *entity);

// The game's texts that name the buttons, for both control settings
const char gControlsHelpDS[] =
    ICON_L "+" ICON_A ICON_B ICON_X ICON_Y ": Use a move\n"
    ICON_B "+" ICON_Y ": Display message log\n"
    ICON_L "+" ICON_R ": Throw set item\n"
    ICON_R "+" ICON_DPAD ": Move diagonally\n"
    ICON_Y ": Rotate mode   " ICON_SELECT ": Floor map\n"
    ICON_START ": Manual/auto team control\n"
    "Select item/move + " ICON_START ": Description";
const char gControlsHelpGBA[] =
    ICON_L "+" ICON_A ICON_B ICON_X ICON_Y ": Use a move\n"
    ICON_B "+" ICON_Y ": Display message log\n"
    ICON_L "+" ICON_R ": Throw set item\n"
    ICON_R "+" ICON_DPAD ": Move diagonally\n"
    ICON_START ": Rotate mode   " ICON_SELECT ": Floor map\n"
    ICON_L "+" ICON_START ": Manual/auto team control\n"
    "Select item/move + " ICON_START ": Description";

// Town dialogue about using a move without opening a menu
const char gMoveTipSleepy[] =
    " Zzz... Zzz...\nMoves can be used right away...\n"
    "Press " ICON_L " and " ICON_A "...#P Sssnort... Hold " ICON_L "...#W\n"
    "Press " ICON_A "~2c " ICON_B "~2c " ICON_X "~2c or " ICON_Y "...#W Use move!#W\n"
    "Convenient...#P Sssnore...\nHold " ICON_L " to see your moves~2c too...";
const char gMoveTip[] =
    " When you~27re in a dungeon\nand you~27re about to use a move...#W\n"
    "Isn~27t it a pain to open a window each time?#P You can avoid that!#W\n"
    "Just hold " ICON_L " to see your moves~2c\neach with a button beside it!#P "
    "Any of them can be instantly\nused with " ICON_A "~2c " ICON_B "~2c " ICON_X "~2c or " ICON_Y "!#W\n"
    "See? Isn~27t it easy?#P Just hold " ICON_L "...#W\n"
    "And then press the button to use it!#W\n"
    "It~27s very convenient!#P You can also ~93Set~94 a move.\n"
    "Touch a foe twice to use that one.\nDo try it out!\n";

static const Shortcut sShortcuts[MAX_MON_MOVES] = {
    {BUTTON_A, ICON_A},
    {BUTTON_B, ICON_B},
    {BUTTON_X, ICON_X},
    {BUTTON_Y, ICON_Y},
};

static const WindowHeader sMoveListHeader = {.count = 1, .width = 13};

static bool sIsListOpen = false;
// Set when something else should stay visible until L is released.
static bool sKeepsListClosed = false;
// Whether B was held when the input loop last looked.
static bool sSawHeldB = false;
// Set until the release of a B that was held for something other than opening the menu.
static bool sIgnoresReleaseOfB = false;

static void DrawMove(Entity *leader, int32_t slot)
{
    Move move = leader->info->moves[slot];
    int32_t y = GetMenuEntryYCoord(&gDungeonMenu, slot);
    MoveNameOptions options = {.style = MOVE_NAME_WITH_SET_ICON_AND_PP, .ppColumnX = PP_COLUMN_X};

    if (!(move.flags & MOVE_FLAG_EXISTS)) {
        return;
    }
    options.isRed = !CanMonsterUseMove(leader, &leader->info->moves[slot], true);
    // The button icon takes the place of the set move's checkmark.
    move.flags &= ~MOVE_FLAG_SET;
    BufferMoveName(gFormatBuffer_Items, &move, &options);
    if (move.flags & MOVE_FLAG_LINKED_TO_PREVIOUS) {
        PrintFormattedStringOnWindow(LINKED_MOVE_COLUMN_X, y, "$i0", 0, '\0');
        return;
    }
    if (slot != 0) {
        AddDoubleUnderScoreHighlight(0, DIVIDER_X, y - 2, DIVIDER_WIDTH, COLOR_WHITE);
    }
    PrintFormattedStringOnWindow(MOVE_COLUMN_X, y, "$i0", 0, '\0');
    PrintFormattedStringOnWindow(ICON_COLUMN_X, y, sShortcuts[slot].icon, 0, '\0');
}

// The item that the game throws with L and R, or NULL when none is set.
static const Item *GetSetItem(void)
{
    const uint8_t wantedFlags = ITEM_FLAG_EXISTS | ITEM_FLAG_SET;

    for (int32_t slot = 0; slot < TOOLBOX_SIZE; slot++) {
        if ((gToolbox->items[slot].flags & wantedFlags) == wantedFlags) {
            return &gToolbox->items[slot];
        }
    }
    return NULL;
}

static void DrawSetItem(const Item *item)
{
    int32_t y = GetMenuEntryYCoord(&gDungeonMenu, MAX_MON_MOVES);

    WriteItemName(gFormatBuffer_Items, item);
    AddDoubleUnderScoreHighlight(0, DIVIDER_X, y - 2, DIVIDER_WIDTH, COLOR_WHITE);
    PrintFormattedStringOnWindow(ITEM_COLUMN_X, y, "$i0", 0, '\0');
    PrintFormattedStringOnWindow(ICON_COLUMN_X, y, ICON_R, 0, '\0');
}

static void OpenMoveList(Entity *leader)
{
    WindowTemplates windows;
    const Item *setItem = GetSetItem();
    int32_t rowCount = setItem == NULL ? MAX_MON_MOVES : MAX_MON_MOVES + 1;
    int32_t height = CalcEntriesTotalHeight(rowCount, MENU_ENTRY_HEIGHT) + 2;

    for (int32_t window = 0; window < MAX_WINDOWS; window++) {
        windows.id[window] = (WindowTemplate){.type = WINDOW_TYPE_NORMAL};
    }
    windows.id[0] = (WindowTemplate){
        .type = WINDOW_TYPE_WITH_HEADER,
        .pos = {2, 2},
        .width = 18,
        .height = height,
        .totalHeight = height,
        .header = &sMoveListHeader,
    };
    DungeonShowWindows(&windows, true);
    CreateMenuOnWindow(&gDungeonMenu, rowCount, rowCount, 0);

    BeginWindowText(0);
    SubstitutePlaceholderStringTags(gFormatBuffer_Monsters, leader, 0);
    PrintFormattedStringOnWindow(10, 0, gText_MovesOf, 0, '\0');
    for (int32_t slot = 0; slot < MAX_MON_MOVES; slot++) {
        DrawMove(leader, slot);
    }
    if (setItem != NULL) {
        DrawSetItem(setItem);
    }
    EndWindowText(0);
    sIsListOpen = true;
}

static void CloseMoveList(void)
{
    if (sIsListOpen) {
        ResetDungeonWindows(0, NULL);
        sIsListOpen = false;
    }
}

static bool HasUsableMove(const EntityInfo *info)
{
    for (int32_t slot = 0; slot < MAX_MON_MOVES; slot++) {
        if ((info->moves[slot].flags & MOVE_FLAG_EXISTS) && info->moves[slot].pp != 0) {
            return true;
        }
    }
    return false;
}

// Whether the move, or any move linked after it, has PP left.
static bool HasPPFrom(const EntityInfo *info, int32_t firstSlot)
{
    for (int32_t slot = firstSlot; slot < MAX_MON_MOVES; slot++) {
        if (slot != firstSlot && !(info->moves[slot].flags & MOVE_FLAG_LINKED_TO_PREVIOUS)) {
            break;
        }
        if (info->moves[slot].pp != 0) {
            return true;
        }
    }
    return false;
}

// Follows the rules the game has for the set move.
static void UseMove(Entity *leader, int32_t slot)
{
    EntityInfo *info = leader->info;

    if (ShouldRunAwayAndShowEffect(leader, true)) {
        LogMessageWithPopupCheckUser(leader, gText_TooScaredToAttack);
        SetLeaderActionToNothing(true);
        gDungeon->passesTurn = true;
    }
    else if (!HasUsableMove(info)) {
        SetMonsterActionFields(&info->action, ACTION_STRUGGLE);
    }
    else if (!HasPPFrom(info, slot)) {
        LogMessageWithPopupCheckUser(leader, "That move can~27t be used.");
        sKeepsListClosed = true;
    }
    else {
        SetMonsterActionFields(&info->action, ACTION_USE_MOVE);
        info->action.teamSlot = GetTeamMemberIndex(leader);
        info->action.moveSlot = slot;
    }
}

// The game opens the menu when B is released soon after it was pressed.
void IgnoreReleaseOfDashB(void)
{
    sIgnoresReleaseOfB = sSawHeldB;
}

static void WatchB(void)
{
    uint16_t buttons = gRealInputs.held;

    sSawHeldB = (buttons & BUTTON_B) != 0;
    if ((buttons & BUTTON_L) && (gRealInputs.pressed & BUTTON_B)) {
        sIgnoresReleaseOfB = true;
    }
    // B can be reported as held and as released in the same frame.
    if (sIgnoresReleaseOfB && (!sSawHeldB || (gRealInputs.shortPress & BUTTON_B))) {
        gRealInputs.shortPress &= ~BUTTON_B;
        sIgnoresReleaseOfB = false;
    }
}

int32_t UpdateMoveShortcuts(Entity *leader)
{
    uint16_t pressed = gRealInputs.pressed;

    WatchB();
    if (!(gRealInputs.held & BUTTON_L)) {
        CloseMoveList();
        sKeepsListClosed = false;
        return SHORTCUT_NONE;
    }
    for (int32_t slot = 0; slot < MAX_MON_MOVES; slot++) {
        uint8_t flags = leader->info->moves[slot].flags;

        if (!(pressed & sShortcuts[slot].button)) {
            continue;
        }
        if (!(flags & MOVE_FLAG_EXISTS) || (flags & MOVE_FLAG_LINKED_TO_PREVIOUS)) {
            return SHORTCUT_WAIT;
        }
        CloseMoveList();
        UseMove(leader, slot);
        return SHORTCUT_USED;
    }
    // L+R throws the set item, and L+START toggles team control with the GBA buttons.
    if ((pressed & BUTTON_R) || ((pressed & BUTTON_START) && !gGameOptionsRef->controlsDS)) {
        CloseMoveList();
        sKeepsListClosed = true;
        return SHORTCUT_NONE;
    }
    if (!sIsListOpen && !sKeepsListClosed) {
        OpenMoveList(leader);
    }
    return SHORTCUT_WAIT;
}
