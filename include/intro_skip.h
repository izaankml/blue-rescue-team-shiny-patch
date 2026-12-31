#ifndef INTRO_SKIP_H
#define INTRO_SKIP_H

#include "dungeon.h"

// Runs on every frame of the loop that plays the town and the title demos. Returns the loop's state.
int32_t WatchIntroSkip(const int32_t *loopState);
// Whether the demo ignores the buttons. The argument is the game's own answer.
bool IsDemoSkipBlocked(const uint8_t *isBlocked);
// The buttons that can end a demo.
const Inputs *GetDemoInputs(void);
// Plays the opening or the demo after it, unless the intro was skipped before it.
void PlayDemoUnlessSkipped(int32_t startMode);

#endif // INTRO_SKIP_H
