#ifndef TOOLBOX_H
#define TOOLBOX_H

#include "dungeon.h"

#define ITEM_KIND_COUNT 240
#define MAX_STORED_ITEMS 999
#define MAX_THROWN_ITEMS 99
#define MAX_TEAM_MONEY 99999
#define MAX_TEAM_SAVINGS 9999999

// An item with no flags, as held in town and in storage
typedef struct BulkItem
{
    uint8_t id;
    uint8_t quantity;
} BulkItem;

typedef struct Toolbox
{
    Item items[TOOLBOX_SIZE];
    uint16_t storage[ITEM_KIND_COUNT];
    uint8_t unk21C[0x18];
    int32_t money;
    int32_t savings;
} Toolbox;

_Static_assert(offsetof(Toolbox, storage) == 0x3C, "Toolbox.storage");
_Static_assert(offsetof(Toolbox, money) == 0x234, "Toolbox.money");

extern Toolbox *gToolbox;

int32_t GetNumberOfFilledInventorySlots(void);
void FillInventoryGaps(void);
void ClearItemSlotAt(int32_t slot);
bool AddHeldItemToInventory(const BulkItem *item);
void AddToTeamMoney(int32_t amount);
void MoveToStorage(const Item *item);
bool IsThrownItem(uint8_t itemId);
bool IsNotMoneyOrUsedTMItem(uint8_t itemId);
bool IsShoppableItem(uint8_t itemId);
int32_t GetActualSellPrice(const Item *item);
void WriteTownItemName(char *buffer, const Item *item, const void *options);
void PlaySound(int32_t sound);
// Whether the item list on the touch screen takes taps
void SetListTouchInput(bool isOn);

#define SOUND_ITEMS_CHANGE_HANDS 332

#endif // TOOLBOX_H
