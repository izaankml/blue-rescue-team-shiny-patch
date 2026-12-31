#ifndef DUNGEON_CHOICE_H
#define DUNGEON_CHOICE_H

#include <stdbool.h>
#include <stdint.h>

// What the dungeon list reports to the town's script on each frame
enum DungeonListResult
{
    DUNGEON_LIST_OPEN = 0,
    DUNGEON_LIST_BACK = 2,
    DUNGEON_LIST_CHOSEN = 3,
};

// Takes the place of the game's update of the dungeon list, and reports a dungeon once the player confirms it.
int32_t UpdateDungeonChoice(bool allowInput);
int32_t GetChosenDungeon(void);

#endif // DUNGEON_CHOICE_H
