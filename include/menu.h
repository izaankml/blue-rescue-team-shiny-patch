#ifndef MENU_H
#define MENU_H

#include "dungeon.h"

#define MAX_WINDOWS 4
// The windows on one screen share this many tiles. The game does not check for more.
#define MAX_WINDOW_TILES 472
// Only this many rows of the touch screen are cleared when its windows change, frames included.
#define CLEARED_WINDOW_ROWS 20
// Windows on the top screen follow those on the touch screen.
#define TOP_WINDOW_ID MAX_WINDOWS
#define MENU_ENTRY_HEIGHT 12
#define TWO_LINE_MENU_ENTRY_HEIGHT 24

enum WindowType
{
    WINDOW_TYPE_NORMAL = 3,
    WINDOW_TYPE_PORTRAIT = 5,
    WINDOW_TYPE_WITH_HEADER = 6,
};

enum TextColor
{
    COLOR_WHITE = 7,
};

enum MenuSound
{
    MENU_SOUND_ACCEPT,
    MENU_SOUND_BACK,
    MENU_SOUND_FAIL,
    MENU_SOUND_NAVIGATE,
    MENU_SOUND_PAGE,
};

// What GetKeyPress reports, for keys and for taps on a menu
enum MenuKey
{
    MENU_KEY_NONE,
    MENU_KEY_A,
    MENU_KEY_B,
};

typedef struct Position
{
    int16_t x;
    int16_t y;
} Position;

typedef struct WindowHeader
{
    uint8_t count;
    uint8_t currentId;
    uint8_t width;
    uint8_t unk3;
} WindowHeader;

typedef struct WindowTemplate
{
    uint8_t flags;
    int32_t type;
    Position pos;
    int16_t width;
    int16_t height;
    int16_t totalHeight;
    int16_t hiddenRows; // Above the first visible one, for a window that scrolls
    const WindowHeader *header;
} WindowTemplate;

typedef struct WindowTemplates
{
    WindowTemplate id[MAX_WINDOWS];
} WindowTemplates;

typedef struct TouchScreenMenuInput
{
    uint8_t unk0;
    uint8_t accept;
    uint8_t back;
    uint8_t right;
    uint8_t left;
    uint8_t unk5;
    Position unk6;
} TouchScreenMenuInput;

typedef struct MenuInput
{
    int32_t windowId;
    uint16_t unk4;
    int16_t firstEntryY;
    Position cursorPos;
    Position leftRightArrowsPos;
    int32_t entryHeight;
    Position unk14;
    int16_t menuIndex;
    int16_t currPageEntries;
    int16_t entriesPerPage;
    int16_t currPage;
    int16_t pagesCount;
    int16_t totalEntriesCount;
    uint16_t unk24;
    TouchScreenMenuInput touchScreen;
} MenuInput;

#define MENU_ACTION_CANCEL 1

// A list of items ends with a text of NULL and MENU_ACTION_CANCEL.
typedef struct MenuItem
{
    const char *text;
    int32_t action;
} MenuItem;

#define TAP_ROW(index) (1000 + (index))
#define TOUCH_POSITION_NONE -1

// A list of zones ends with an id of 0.
typedef struct TapZone
{
    int16_t id;
    int16_t x;
    int16_t y; // A pixel position, or TAP_ROW for a menu row
    int16_t width;
    int16_t unk8;
} TapZone;

typedef struct NumberInput
{
    int32_t value;
    int32_t initialValue;
    int32_t min;
    int32_t max;
    int32_t digitCount;
    int32_t windowId;
    const WindowTemplate *window;
    int32_t rightX;
    int32_t y;
    uint8_t digitIndex;
    uint8_t usedDigits;
    uint8_t blinkTimer;
    uint16_t sprite[4];
} NumberInput;

enum NumberInputResult
{
    NUMBER_INPUT_NONE,
    NUMBER_INPUT_CHANGED,
    NUMBER_INPUT_CANCELLED,
    NUMBER_INPUT_ACCEPTED,
};

_Static_assert(sizeof(WindowTemplate) == 0x18, "WindowTemplate");
_Static_assert(offsetof(MenuInput, menuIndex) == 0x18, "MenuInput.menuIndex");
_Static_assert(offsetof(MenuInput, touchScreen) == 0x26, "MenuInput.touchScreen");
_Static_assert(sizeof(MenuInput) == 0x30, "MenuInput");
_Static_assert(sizeof(TapZone) == 10, "TapZone");
_Static_assert(offsetof(NumberInput, digitIndex) == 0x24, "NumberInput.digitIndex");
_Static_assert(offsetof(NumberInput, sprite) == 0x28, "NumberInput.sprite");

void ShowWindows(const WindowTemplates *templates, bool draw, bool clearFirst);
void ShowTopWindows(const WindowTemplates *templates, bool draw, bool clearFirst);
void SaveTopWindows(void);
void RestoreTopWindows(void);
int32_t CalcEntriesTotalHeight(int32_t entryCount, int32_t entryHeight);
void ClearWindow(int32_t windowId);
void BeginWindowText(int32_t windowId);
void EndWindowText(int32_t windowId);
void PrintFormattedStringOnWindow(int32_t x, int32_t y, const char *text, int32_t windowId, char terminator);
int32_t GetStringLineWidth(const char *text);
void AddDoubleUnderScoreHighlight(int32_t windowId, int32_t x, int32_t y, int32_t width, int32_t color);

void CreateMenuOnWindow(MenuInput *menu, int32_t totalCount, int32_t perPageCount, int32_t windowId);
void CreateMenuOnWindowTwoLinesEntry(MenuInput *menu, int32_t totalCount, int32_t perPageCount, int32_t windowId);
void AddMenuCursorSprite(MenuInput *menu);
void MoveMenuCursorDownWrapAround(MenuInput *menu, bool resetBlink);
void MoveMenuCursorUpWrapAround(MenuInput *menu, bool resetBlink);
int32_t GetMenuEntryYCoord(MenuInput *menu, int32_t entryId);
// Moves the cursor with the D-pad and turns pages with Left and Right. Returns whether the page changed.
bool MenuCursorUpdate(MenuInput *menu, bool allowDpad);
void MenuScrollLeft(MenuInput *menu);
void MenuScrollRight(MenuInput *menu);
int32_t GetKeyPress(MenuInput *menu);
int32_t GetTappedZone(MenuInput *menu, const TapZone *zones);
// Both coordinates are TOUCH_POSITION_NONE while nothing touches the screen.
void GetTouchPosition(Position *position);
void PlayMenuSoundEffect(int32_t sound);

void OpenMenuDialogue(
    const char *text, int32_t unk1, int32_t defaultAction, const MenuItem *items, const uint16_t *disabledItems,
    int32_t unk5, int32_t unk6, const void *portrait, uint16_t flags
);
// Returns 0 once the player has answered.
int32_t UpdateMenuDialogue(int32_t *chosenAction);

void StartNumberInput(NumberInput *input);
uint32_t UpdateNumberInput(NumberInput *input);
void DrawNumberInput(NumberInput *input);

#endif // MENU_H
