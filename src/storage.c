// Kangaskhan's storage: Store All, taking out several of an item at once, and graying out what cannot work.

#include "storage.h"
#include "toolbox.h"

#define DIALOGUES_PER_MODE 20
#define DIALOGUE_FLAGS 0x10D
#define MAIN_MENU_ENTRIES 5
#define ITEM_NAME_LENGTH 80

enum StorageState
{
    STORAGE_MAIN_MENU = 1,
    // The game's own states end at 29.
    STORAGE_ASK_STORE_ALL = 30,
    STORAGE_ALL_STORED,
    STORAGE_NOTHING_STORABLE,
};

enum StorageAction
{
    STORAGE_ACTION_CANCEL = 1,
    STORAGE_ACTION_STORE,
    STORAGE_ACTION_TAKE,
    STORAGE_ACTION_YES,
    STORAGE_ACTION_NO,
    STORAGE_ACTION_INFO,
    STORAGE_ACTION_STORE_ALL,
};

typedef struct StorageWork
{
    int32_t mode; // 1 while Kangaskhan sleeps
    int32_t state;
    int32_t fallbackState; // Follows a message
    Item item;
    uint8_t unkF[0x15];
    MenuItem items[5];
    uint8_t unk4C[0x94];
    uint8_t expression;
    uint8_t unkE1[3];
    const void *portrait;
} StorageWork;

_Static_assert(offsetof(StorageWork, items) == 0x24, "StorageWork.items");
_Static_assert(offsetof(StorageWork, expression) == 0xE0, "StorageWork.expression");
_Static_assert(offsetof(StorageWork, portrait) == 0xE4, "StorageWork.portrait");

// Kangaskhan's storage at the rock beside a dungeon
typedef struct RockStorageWork
{
    int32_t state;
    int32_t unk4;
    Item item;
} RockStorageWork;

extern StorageWork *gStorageWork;
extern RockStorageWork *gRockStorageWork;
extern const char *const gStoredAwayTexts[];
extern const char *const gCommonStore;
extern const char *const gCommonTake;
extern const char *const gCommonInfo;
extern const char *const gCommonCancel;

void SetStorageState(int32_t state);
void ListStorageAnswers(void);
void UpdateStorageMessage(void);
bool IsStorageFull(int32_t unused);
bool IsStorageEmpty(int32_t unused);
void OpenPortraitDialogue(const char *text, int32_t unk1, const void *portrait, uint16_t flags);
int32_t sprintfStatic(char *dest, const char *format, ...);

static const char *const sStoreAllQuestions[] = {
    " I~27ll put everything I can\nin storage. OK?",
    " Hunh~2c wha--? Everything...?\nInto storage...?",
};

static const char *const sNothingStorableTexts[] = {
    " Sorry~2c dear.\nI can~27t store anything you have.",
    " Zzz... Zzz... No...\nCan~27t store any of that...",
};

static MenuItem sEntries[MAIN_MENU_ENTRIES + 1];
static uint16_t sIsGray[MAIN_MENU_ENTRIES + 1];

// Each stored item counts toward the limit for the next of its kind.
static bool CanStore(const Item *item)
{
    int32_t quantity;

    if (!(item->flags & ITEM_FLAG_EXISTS) || !IsNotMoneyOrUsedTMItem(item->id)) {
        return false;
    }
    quantity = IsThrownItem(item->id) ? item->quantity : 1;
    return gToolbox->storage[item->id] + quantity <= MAX_STORED_ITEMS;
}

static bool HasStorableItem(void)
{
    for (int32_t slot = 0; slot < TOOLBOX_SIZE; slot++) {
        if (CanStore(&gToolbox->items[slot])) {
            return true;
        }
    }
    return false;
}

static void StoreAll(void)
{
    for (int32_t slot = 0; slot < TOOLBOX_SIZE; slot++) {
        if (CanStore(&gToolbox->items[slot])) {
            MoveToStorage(&gToolbox->items[slot]);
            ClearItemSlotAt(slot);
        }
    }
    FillInventoryGaps();
    PlaySound(SOUND_ITEMS_CHANGE_HANDS);
}

void OpenStorageMenu(
    const char *text, int32_t unk1, int32_t defaultAction, const MenuItem *items, const uint16_t *disabledItems,
    int32_t unk5, int32_t unk6, const void *portrait, uint16_t flags
)
{
    int32_t itemCount = GetNumberOfFilledInventorySlots();
    bool isStoreGray = itemCount == 0 || IsStorageFull(0);
    bool isTakeGray = itemCount == TOOLBOX_SIZE || IsStorageEmpty(1);
    int32_t firstAction = STORAGE_ACTION_CANCEL;

    (void)items;
    (void)disabledItems;
    sEntries[0] = (MenuItem){gCommonStore, STORAGE_ACTION_STORE};
    sEntries[1] = (MenuItem){"Store All", STORAGE_ACTION_STORE_ALL};
    sEntries[2] = (MenuItem){gCommonTake, STORAGE_ACTION_TAKE};
    sEntries[3] = (MenuItem){gCommonInfo, STORAGE_ACTION_INFO};
    sEntries[4] = (MenuItem){gCommonCancel, STORAGE_ACTION_CANCEL};
    sEntries[5] = (MenuItem){NULL, MENU_ACTION_CANCEL};
    sIsGray[0] = isStoreGray;
    sIsGray[1] = isStoreGray;
    sIsGray[2] = isTakeGray;

    // The cursor starts on the last choice, or on the first one that works.
    for (int32_t index = MAIN_MENU_ENTRIES - 1; index >= 0; index--) {
        if (!sIsGray[index]) {
            firstAction = sEntries[index].action;
            if (firstAction == defaultAction) {
                break;
            }
        }
    }
    OpenMenuDialogue(text, unk1, firstAction, sEntries, sIsGray, unk5, unk6, portrait, flags);
}

static void ShowStorageMessage(int32_t state, const char *text, bool isHappy)
{
    SetStorageState(state);
    gStorageWork->fallbackState = STORAGE_MAIN_MENU;
    gStorageWork->expression = isHappy;
    OpenPortraitDialogue(text, 0, gStorageWork->portrait, DIALOGUE_FLAGS);
}

static void AskToStoreAll(void)
{
    SetStorageState(STORAGE_ASK_STORE_ALL);
    ListStorageAnswers();
    gStorageWork->expression = 0;
    OpenMenuDialogue(
        sStoreAllQuestions[gStorageWork->mode], 0, STORAGE_ACTION_YES, gStorageWork->items, NULL, 4, 0,
        gStorageWork->portrait, 12
    );
}

// Handles Store All, and leaves the other choices to the game.
int32_t UpdateStorageMenu(int32_t *chosenAction)
{
    int32_t result = UpdateMenuDialogue(chosenAction);

    if (result != 0 || *chosenAction != STORAGE_ACTION_STORE_ALL) {
        return result;
    }
    if (HasStorableItem()) {
        AskToStoreAll();
    }
    else {
        ShowStorageMessage(STORAGE_NOTHING_STORABLE, sNothingStorableTexts[gStorageWork->mode], false);
    }
    return 1;
}

void UpdateStorageDialogue(void)
{
    int32_t answer;

    if (gStorageWork->state != STORAGE_ASK_STORE_ALL) {
        UpdateStorageMessage();
        return;
    }
    if (UpdateMenuDialogue(&answer) != 0) {
        return;
    }
    if (answer == STORAGE_ACTION_YES) {
        StoreAll();
        ShowStorageMessage(STORAGE_ALL_STORED, gStoredAwayTexts[gStorageWork->mode * DIALOGUES_PER_MODE], true);
    }
    else {
        SetStorageState(STORAGE_MAIN_MENU);
    }
}

// Thrown items share one slot, and every other item takes its own.
static int32_t GetMostTakeable(uint8_t itemId)
{
    int32_t stored = gToolbox->storage[itemId];
    int32_t limit = IsThrownItem(itemId) ? MAX_THROWN_ITEMS : TOOLBOX_SIZE - GetNumberOfFilledInventorySlots();

    return stored < limit ? stored : limit;
}

bool IsTakenByCount(uint8_t itemId)
{
    return IsThrownItem(itemId) || GetMostTakeable(itemId) > 1;
}

static void StartTakeCount(NumberInput *input, uint8_t itemId)
{
    input->max = GetMostTakeable(itemId);
    input->initialValue = IsThrownItem(itemId) ? input->max : 1;
    StartNumberInput(input);
}

void StartStorageTakeCount(NumberInput *input)
{
    StartTakeCount(input, gStorageWork->item.id);
}

void StartRockTakeCount(NumberInput *input)
{
    StartTakeCount(input, gRockStorageWork->item.id);
}

void AddTakenItems(const BulkItem *item)
{
    BulkItem single = {item->id, 1};

    if (IsThrownItem(item->id)) {
        AddHeldItemToInventory(item);
        return;
    }
    for (int32_t index = 0; index < item->quantity; index++) {
        AddHeldItemToInventory(&single);
    }
}

void WriteTakenItemName(char *buffer, const Item *item, const void *options)
{
    char name[ITEM_NAME_LENGTH];

    WriteTownItemName(buffer, item, options);
    if (item->quantity > 1) {
        sprintfStatic(name, "%s", buffer);
        sprintfStatic(buffer, "%s (%d)", name, item->quantity);
    }
}
