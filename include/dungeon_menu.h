#ifndef DUNGEON_MENU_H
#define DUNGEON_MENU_H

#include "dungeon.h"

void LogMessageWithPopupCheckUser(Entity *entity, const char *text);
void DisplayDungeonMessage(const void *speaker, const char *text, bool waitForButton);

void SetActionUnusableInDungeonSubMenu(int32_t action);
void SortDungeonSubMenu(void);

int32_t AskToQuickSave(void);

#endif // DUNGEON_MENU_H
