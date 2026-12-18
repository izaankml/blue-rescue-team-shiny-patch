// The hero and the partner can be any species, and the original game has some things only for those it offers.
// The others get the closest they have.

#include "starter_fallbacks.h"

#define STANDING 0

void AxResInit(void *state, const SpriteAnimations *sprite, uint32_t animation, uint32_t direction, uint32_t tile,
               uint32_t wait, bool isMirrored);
void LoadTalkText(char *text, int32_t species, int32_t mood, bool isPartner);

// The scenes of the story use poses that only the original starters have.
void StartTownAnimation(void *state, const SpriteAnimations *sprite, uint32_t animation, uint32_t direction,
                        uint32_t tile, uint32_t wait, bool isMirrored)
{
    if (animation >= sprite->animationCount) {
        animation = STANDING;
    }
    AxResInit(state, sprite, animation, direction, tile, wait, isMirrored);
}

// A species without lines of its own as the partner has a label in their place.
static bool IsLabel(const char *text)
{
    for (; *text != '\0'; text++) {
        if (text[0] == '_' && text[1] == '_') {
            return true;
        }
    }
    return false;
}

void LoadDungeonTalk(char *text, int32_t species, int32_t mood, bool isPartner)
{
    LoadTalkText(text, species, mood, isPartner);
    if (isPartner && IsLabel(text)) {
        LoadTalkText(text, species, mood, false);
    }
}
