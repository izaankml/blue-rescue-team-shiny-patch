#ifndef MOVE_SHORTCUTS_H
#define MOVE_SHORTCUTS_H

#include "dungeon.h"

// What the dungeon's input loop does next. MoveShortcutsHook relies on this order.
enum ShortcutResult
{
    SHORTCUT_NONE, // Read the other buttons
    SHORTCUT_WAIT, // Ignore them for this frame
    SHORTCUT_USED, // Leave the loop, as after any other choice
};

int32_t UpdateMoveShortcuts(Entity *leader);
// Keeps the release of B from opening the menu, if B was held when the last action was chosen.
void IgnoreReleaseOfDashB(void);

#endif // MOVE_SHORTCUTS_H
