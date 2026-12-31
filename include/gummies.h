#ifndef GUMMIES_H
#define GUMMIES_H

#include "menu.h"

void ListItemActionsWithEat(void);
void ChooseItemActionWithEat(MenuInput *menu, int32_t *action);
void UpdateItemListDialogue(void);
void CloseItemListAfterEating(void);

#endif // GUMMIES_H
