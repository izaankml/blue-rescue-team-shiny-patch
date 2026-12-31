#ifndef SHOPS_H
#define SHOPS_H

#include "menu.h"
#include "toolbox.h"

// Each replaces the call that clears a menu's gray entries, with that call's arguments.
void GrayOutKecleonChoices(uint16_t *isGray, int32_t value, int32_t size);
void GrayOutBankChoices(uint16_t *isGray, int32_t value, int32_t size);
void GrayOutLinkShopChoices(uint16_t *isGray, int32_t value, int32_t size);

int32_t GetMarkableListMode(const int32_t *mode);
int32_t GetAcceptSoundMode(const int32_t *mode);
bool CanMarkItem(int32_t slot);
int32_t GetPriceBesideMarked(const Item *item, int32_t slot);
void HighlightMarkedItem(int32_t windowId, int32_t x, int32_t y, int32_t width, int32_t height);
void ShowKecleonWindows(WindowTemplates *windows, bool draw, bool clearFirst);
void DrawSellListBoxes(int32_t windowId);
int32_t UpdateSellList(bool allowInput);
void UpdateKecleonDialogue(void);

#endif // SHOPS_H
