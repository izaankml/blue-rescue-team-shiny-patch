#ifndef SCRIPT_CUES_H
#define SCRIPT_CUES_H

#include <stdbool.h>
#include <stdint.h>

// When a scene starts
void ForgetHeldCues(void);
// Once per frame for each cue that was given, after everyone who waited for it has been told.
void FinishCue(int32_t cue, bool isHeard);

#endif // SCRIPT_CUES_H
