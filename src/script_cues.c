// Characters in a scene wait for each other's cues. The original game drops a cue that nobody waits for yet, and
// the one who comes to it a moment later waits forever. This holds such a cue for a while, as the Red patch does.

#include "script_cues.h"

#define CUE_COUNT 129
#define HOLD_FRAMES 30

extern bool gScriptCues[CUE_COUNT];
extern bool gHasScriptCues;

static uint8_t sHeldFrames[CUE_COUNT];

void ForgetHeldCues(void)
{
    for (int32_t cue = 0; cue < CUE_COUNT; cue++) {
        sHeldFrames[cue] = 0;
    }
}

void FinishCue(int32_t cue, bool isHeard)
{
    if (isHeard) {
        sHeldFrames[cue] = 0;
    }
    else if (sHeldFrames[cue] == 0) {
        sHeldFrames[cue] = HOLD_FRAMES;
    }
    else {
        sHeldFrames[cue]--;
    }
    gScriptCues[cue] = sHeldFrames[cue] != 0;
    if (gScriptCues[cue]) {
        gHasScriptCues = true;
    }
}
