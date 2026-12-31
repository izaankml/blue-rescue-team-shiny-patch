#ifndef STORAGE_H
#define STORAGE_H

#include "menu.h"
#include "toolbox.h"

// Opens the storage's main menu with Store All in it.
void OpenStorageMenu(
    const char *text, int32_t unk1, int32_t defaultAction, const MenuItem *items, const uint16_t *disabledItems,
    int32_t unk5, int32_t unk6, const void *portrait, uint16_t flags
);
int32_t UpdateStorageMenu(int32_t *chosenAction);
void UpdateStorageDialogue(void);
bool IsTakenByCount(uint8_t itemId);
void StartStorageTakeCount(NumberInput *input);
void StartRockTakeCount(NumberInput *input);
void AddTakenItems(const BulkItem *item);
void WriteTakenItemName(char *buffer, const Item *item, const void *options);

#endif // STORAGE_H
