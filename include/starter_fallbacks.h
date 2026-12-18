#ifndef STARTER_FALLBACKS_H
#define STARTER_FALLBACKS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// The sprites of a species, as its file has them
typedef struct SpriteAnimations
{
    const void *poses;
    const void *animations;
    uint32_t animationCount;
} SpriteAnimations;

_Static_assert(offsetof(SpriteAnimations, animationCount) == 8, "SpriteAnimations.animationCount");

void StartTownAnimation(void *state, const SpriteAnimations *sprite, uint32_t animation, uint32_t direction,
                        uint32_t tile, uint32_t wait, bool isMirrored);
void LoadDungeonTalk(char *text, int32_t species, int32_t mood, bool isPartner);

#endif // STARTER_FALLBACKS_H
