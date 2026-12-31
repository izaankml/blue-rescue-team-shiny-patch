// The town's shops: choices that cannot work are gray, and Kecleon buys several marked items at once.

#include "button_icons.h"
#include "shops.h"

#define LINKING_PRICE 150
#define SELL_LIST_NAME_WIDTH 88 // Ends before the prices
#define SELL_LIST_HINT_WINDOW 0

enum KecleonState
{
    KECLEON_SOLD = 25,
    KECLEON_SELL_LIST,
    KECLEON_SELL_LIST_AGAIN,
    KECLEON_SELL_ITEM_MENU,
    // The game's own states end at 32.
    KECLEON_ASK_SELL_MARKED = 33,
};

enum KecleonAction
{
    KECLEON_ACTION_YES = 5,
};

enum KecleonEntry
{
    KECLEON_ENTRY_BUY,
    KECLEON_ENTRY_SELL,
    KECLEON_ENTRY_SELL_ALL,
};

enum BankEntry
{
    BANK_ENTRY_STORE,
    BANK_ENTRY_TAKE,
};

enum LinkShopAction
{
    LINK_SHOP_ACTION_PROCEED = 2,
    LINK_SHOP_ACTION_INFO = 11,
};

enum ItemListMode
{
    ITEM_LIST_STORE = 3,
    ITEM_LIST_SELL,
    ITEM_LIST_GUMMIES,
};

enum ItemListResult
{
    ITEM_LIST_NO_INPUT,
    ITEM_LIST_CHOSEN = 3,
};

typedef struct KecleonWork
{
    int32_t mode; // Items or Wares, awake or asleep
    int32_t unk4;
    int32_t state;
    int32_t fallbackState;
    int32_t sellPrice;
    int32_t sellableCount;
    int32_t sellAllPrice;
    uint8_t unk1C[0x18];
    MenuItem items[8];
    uint8_t unk74[0x6C];
    const void *portrait;
} KecleonWork;

typedef struct ItemListWork
{
    int32_t mode;
    int32_t isMarked[TOOLBOX_SIZE];
} ItemListWork;

typedef struct LinkShopWork
{
    uint8_t unk0[0x5C];
    int32_t chosenAction;
} LinkShopWork;

_Static_assert(offsetof(KecleonWork, items) == 0x34, "KecleonWork.items");
_Static_assert(offsetof(KecleonWork, portrait) == 0xE0, "KecleonWork.portrait");

extern KecleonWork *gKecleonWork;
extern ItemListWork *gItemListWork;
extern LinkShopWork *gLinkShopWork;
extern int32_t gFormatArgs[];

void MemoryFill16(uint16_t *dest, int32_t value, int32_t size);
int32_t CountKecleonItems(void);
void SetKecleonBrosState(int32_t state);
void SetKecleonPortraitSpriteId(int32_t expression);
void BuildKecleonBrosYesNoMenu(void);
void ProceedToKecleonBros1FallbackState(void);
void DrawTeamMoneyBox(int32_t windowId);
int32_t UpdateItemList(bool allowInput);
bool CanStoreListedItem(int32_t slot);
int32_t CountMarkedItems(void);
void ClearMarkedItems(void);
void HighlightWindowRow(int32_t windowId, int32_t x, int32_t y, int32_t width, int32_t height);

static const WindowTemplate sHintWindow = {
    .type = WINDOW_TYPE_NORMAL,
    .pos = {20, 9},
    .width = 6,
    .height = 3,
    .totalHeight = 3,
};

static const char *const sSellMarkedQuestions[] = {
    " For the items you chose~2c\nI can offer #C5$d0#R \x83\xbf\x83\xc4" ".\nIs that acceptable to you?",
    " Zzzzzz... Zzzzzz...?\nI can pay you #C5$d0#R \x83\xbf\x83\xc4\nfor the items you chose... OK?",
    " For the items you chose~2c I can\noffer you #C5$d0#R \x83\xbf\x83\xc4" ".\nIs that acceptable?",
    " Zzz... Reep~2c what...?\nFor the items you chose~2c I will pay\n#C5$d0#R \x83\xbf\x83\xc4... OK?",
};

void GrayOutKecleonChoices(uint16_t *isGray, int32_t value, int32_t size)
{
    int32_t itemCount = GetNumberOfFilledInventorySlots();
    bool hasNothingToSell = itemCount == 0 || gKecleonWork->sellableCount == 0;

    MemoryFill16(isGray, value, size);
    isGray[KECLEON_ENTRY_BUY] = CountKecleonItems() == 0 || itemCount == TOOLBOX_SIZE;
    isGray[KECLEON_ENTRY_SELL] = hasNothingToSell || gToolbox->money >= MAX_TEAM_MONEY;
    isGray[KECLEON_ENTRY_SELL_ALL] =
        hasNothingToSell || gToolbox->money + gKecleonWork->sellAllPrice > MAX_TEAM_MONEY;
}

void GrayOutBankChoices(uint16_t *isGray, int32_t value, int32_t size)
{
    MemoryFill16(isGray, value, size);
    isGray[BANK_ENTRY_STORE] = gToolbox->money == 0 || gToolbox->savings >= MAX_TEAM_SAVINGS;
    isGray[BANK_ENTRY_TAKE] = gToolbox->savings == 0 || gToolbox->money >= MAX_TEAM_MONEY;
}

void GrayOutLinkShopChoices(uint16_t *isGray, int32_t value, int32_t size)
{
    MemoryFill16(isGray, value, size);
    if (gToolbox->money < LINKING_PRICE) {
        isGray[0] = true;
        // This menu does not look for a choice that works on its own.
        if (gLinkShopWork->chosenAction == LINK_SHOP_ACTION_PROCEED) {
            gLinkShopWork->chosenAction = LINK_SHOP_ACTION_INFO;
        }
    }
}

static int32_t GetMarkedPrice(void)
{
    int32_t total = 0;

    for (int32_t slot = 0; slot < TOOLBOX_SIZE; slot++) {
        if (gItemListWork->isMarked[slot]) {
            total += GetActualSellPrice(&gToolbox->items[slot]);
        }
    }
    return total;
}

// The list handles L and R only in the mode that stores items.
int32_t GetMarkableListMode(const int32_t *mode)
{
    return *mode == ITEM_LIST_SELL ? ITEM_LIST_STORE : *mode;
}

// Choosing with items marked always works, on whichever item the cursor is.
int32_t GetAcceptSoundMode(const int32_t *mode)
{
    return *mode == ITEM_LIST_SELL && CountMarkedItems() != 0 ? ITEM_LIST_GUMMIES : *mode;
}

bool CanMarkItem(int32_t slot)
{
    const Item *item = &gToolbox->items[slot];

    if (gItemListWork->mode != ITEM_LIST_SELL) {
        return CanStoreListedItem(slot);
    }
    return IsShoppableItem(item->id)
        && gToolbox->money + GetMarkedPrice() + GetActualSellPrice(item) <= MAX_TEAM_MONEY;
}

// The list shows an item in red when its price does not fit in the team's money.
int32_t GetPriceBesideMarked(const Item *item, int32_t slot)
{
    int32_t price = GetActualSellPrice(item);

    return gItemListWork->isMarked[slot] ? price : price + GetMarkedPrice();
}

void HighlightMarkedItem(int32_t windowId, int32_t x, int32_t y, int32_t width, int32_t height)
{
    if (gItemListWork->mode == ITEM_LIST_SELL) {
        width = SELL_LIST_NAME_WIDTH;
    }
    HighlightWindowRow(windowId, x, y, width, height);
}

static bool IsSellListShown(void)
{
    return gKecleonWork->state >= KECLEON_SELL_LIST && gKecleonWork->state <= KECLEON_SELL_ITEM_MENU;
}

void ShowKecleonWindows(WindowTemplates *windows, bool draw, bool clearFirst)
{
    if (IsSellListShown()) {
        windows->id[SELL_LIST_HINT_WINDOW] = sHintWindow;
    }
    ShowWindows(windows, draw, clearFirst);
}

void DrawSellListBoxes(int32_t windowId)
{
    DrawTeamMoneyBox(windowId);
    ClearWindow(SELL_LIST_HINT_WINDOW);
    BeginWindowText(SELL_LIST_HINT_WINDOW);
    PrintFormattedStringOnWindow(6, 0, ICON_L "/" ICON_R, SELL_LIST_HINT_WINDOW, '\0');
    PrintFormattedStringOnWindow(6, 12, "Select", SELL_LIST_HINT_WINDOW, '\0');
    EndWindowText(SELL_LIST_HINT_WINDOW);
}

static void AskToSellMarked(void)
{
    gKecleonWork->sellPrice = GetMarkedPrice();
    SetListTouchInput(false);
    SetKecleonBrosState(KECLEON_ASK_SELL_MARKED);
    BuildKecleonBrosYesNoMenu();
    gFormatArgs[0] = gKecleonWork->sellPrice;
    SetKecleonPortraitSpriteId(0);
    OpenMenuDialogue(
        sSellMarkedQuestions[gKecleonWork->mode], 0, KECLEON_ACTION_YES, gKecleonWork->items, NULL, 4, 0,
        gKecleonWork->portrait, 12
    );
}

int32_t UpdateSellList(bool allowInput)
{
    int32_t result = UpdateItemList(allowInput);

    if (result == ITEM_LIST_CHOSEN && CountMarkedItems() != 0) {
        AskToSellMarked();
        return ITEM_LIST_NO_INPUT;
    }
    return result;
}

static void SellMarked(void)
{
    for (int32_t slot = 0; slot < TOOLBOX_SIZE; slot++) {
        if (gItemListWork->isMarked[slot]) {
            ClearItemSlotAt(slot);
        }
    }
    FillInventoryGaps();
    ClearMarkedItems();
    AddToTeamMoney(gKecleonWork->sellPrice);
    PlaySound(SOUND_ITEMS_CHANGE_HANDS);
}

void UpdateKecleonDialogue(void)
{
    int32_t answer;

    if (gKecleonWork->state != KECLEON_ASK_SELL_MARKED) {
        ProceedToKecleonBros1FallbackState();
        return;
    }
    if (UpdateMenuDialogue(&answer) != 0) {
        return;
    }
    if (answer == KECLEON_ACTION_YES) {
        SellMarked();
        SetKecleonBrosState(KECLEON_SOLD);
    }
    else {
        SetKecleonBrosState(KECLEON_SELL_LIST_AGAIN);
    }
}
