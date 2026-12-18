// Wigglytuff's shop menu, with the patch's settings added below Buy and Check.

#include "friend_area_shop.h"
#include "ground_settings.h"

#define SETTINGS_ENTRY_INDEX 2
#define GAME_ENTRY_COUNT 5 // Buy, Check, Info, Cancel, and the end of the list

enum ShopState
{
    SHOP_STATE_FIRST,
    SHOP_STATE_MAIN,
};

typedef struct FriendAreaShop
{
    uint32_t mode;
    int32_t state;
    uint8_t unk8[0xC];
    int32_t selectedAction;
    int32_t unk18;
    MenuItem items[8];
} FriendAreaShop;

_Static_assert(offsetof(FriendAreaShop, selectedAction) == 0x14, "FriendAreaShop.selectedAction");
_Static_assert(offsetof(FriendAreaShop, items) == 0x1C, "FriendAreaShop.items");

extern FriendAreaShop *gFriendAreaShop;

void ListFriendAreaShopEntries(void);
void HandleFriendAreaShopMenu(void);
void SetFriendAreaShopState(int32_t state);

void ListFriendAreaShopEntriesWithSettings(void)
{
    int32_t selectedAction = gFriendAreaShop->selectedAction;
    MenuItem *items = gFriendAreaShop->items;

    ListFriendAreaShopEntries();
    for (int32_t index = GAME_ENTRY_COUNT; index > SETTINGS_ENTRY_INDEX; index--) {
        items[index] = items[index - 1];
    }
    items[SETTINGS_ENTRY_INDEX] = (MenuItem){SETTINGS_ENTRY_TEXT, ACTION_SETTINGS};

    // The game selects its first entry when it does not know the last one used.
    if (selectedAction == ACTION_SETTINGS) {
        gFriendAreaShop->selectedAction = ACTION_SETTINGS;
    }
}

void UpdateFriendAreaShopMenu(void)
{
    if (IsGroundSettingsOpen()) {
        if (!UpdateGroundSettings()) {
            gFriendAreaShop->selectedAction = ACTION_SETTINGS;
            SetFriendAreaShopState(SHOP_STATE_MAIN);
        }
        return;
    }

    gFriendAreaShop->selectedAction = 0;
    HandleFriendAreaShopMenu();
    if (gFriendAreaShop->selectedAction == ACTION_SETTINGS) {
        OpenGroundSettings();
    }
}
