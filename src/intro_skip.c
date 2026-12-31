// Lets one press of B skip the whole intro, from the logos to the main menu. The other buttons keep their
// original use: they skip a single demo, and only where the game allows it.

#include "intro_skip.h"

extern bool gIsPlayingDemo;

uint32_t RunTownOrDemo(int32_t startMode);

static const Inputs sSkipInputs = {.pressed = BUTTON_B};

static bool sIsIntroSkipped = false;

int32_t WatchIntroSkip(const int32_t *loopState)
{
    if (gIsPlayingDemo && (gRealInputs.pressed & BUTTON_B)) {
        sIsIntroSkipped = true;
    }
    return *loopState;
}

bool IsDemoSkipBlocked(const uint8_t *isBlocked)
{
    return *isBlocked && !sIsIntroSkipped;
}

// A demo reads no buttons on its first frame, so the press counts until the demo ends.
const Inputs *GetDemoInputs(void)
{
    return sIsIntroSkipped ? &sSkipInputs : &gRealInputs;
}

void PlayDemoUnlessSkipped(int32_t startMode)
{
    if (!sIsIntroSkipped) {
        RunTownOrDemo(startMode);
    }
}
