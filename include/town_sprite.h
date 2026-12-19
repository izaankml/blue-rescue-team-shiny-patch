#ifndef TOWN_SPRITE_H
#define TOWN_SPRITE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// One frame of an animation. A frame with no duration ends the list.
typedef struct SpriteFrame
{
    uint8_t duration;
    uint8_t flags;
    int16_t pose;
    int16_t x;
    int16_t y;
    int16_t shadowX;
    int16_t shadowY;
} SpriteFrame;

// One hardware sprite in the picture of a pose, in front of those that follow it
typedef struct SpritePart
{
    int16_t tiles; // To load for this part and those after it, or -1
    uint16_t priority;
    uint16_t shapeAndY;
    uint16_t sizeAndX;
    uint16_t tileAndPalette;
} SpritePart;

// The sprites of a species, as its file has them
typedef struct SpriteAnimations
{
    const SpritePart *const *poses;
    const SpriteFrame *const *const *animations; // By animation and direction
    uint32_t animationCount;
} SpriteAnimations;

// A character in town. The original game leaves teamPlace and shinySpecies unused.
typedef struct TownSprite
{
    uint8_t unk0[0x28];
    const SpriteFrame *firstFrame;
    const SpriteFrame *nextFrame;
    const void *positions;
    const SpritePart *const *poses;
    uint8_t unk38[0x39];
    uint8_t teamPlace; // 0 for characters of the story and others
    int16_t shinySpecies; // 0 for normal colors
} TownSprite;

_Static_assert(sizeof(SpriteFrame) == 12, "SpriteFrame");
_Static_assert(sizeof(SpritePart) == 10, "SpritePart");
_Static_assert(offsetof(SpriteAnimations, animationCount) == 8, "SpriteAnimations.animationCount");
_Static_assert(offsetof(TownSprite, firstFrame) == 0x28, "TownSprite.firstFrame");
_Static_assert(offsetof(TownSprite, poses) == 0x34, "TownSprite.poses");
_Static_assert(offsetof(TownSprite, teamPlace) == 0x71, "TownSprite.teamPlace");
_Static_assert(offsetof(TownSprite, shinySpecies) == 0x72, "TownSprite.shinySpecies");

#endif // TOWN_SPRITE_H
