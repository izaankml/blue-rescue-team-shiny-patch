#ifndef ALLY_ITEMS_H
#define ALLY_ITEMS_H

#include "dungeon.h"

bool AskWhoConsumesItem(EntityInfo *leader);
void ConsumeItem(Entity *entity);
bool AddHeldItemChoices(EntityInfo *holder, const Item *item, bool cannotAct);
void PlaceItem(Entity *entity);

#endif // ALLY_ITEMS_H
