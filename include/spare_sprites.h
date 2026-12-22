#ifndef SPARE_SPRITES_H
#define SPARE_SPRITES_H

#include <stdbool.h>
#include <stdint.h>

// Sprites drawn from the part of sprite memory that the game's tile numbers cannot reach.
#define SPARE_SPRITE_COUNT 4
// A sprite with this tile number or a higher one is in spare memory. The game's end at 0x3FF.
#define FIRST_SPARE_TILE 0x400

// One run of tiles in a sprite frame. A run of zero bytes ends the list.
typedef struct SpriteTiles
{
    const void *pixels;
    uint32_t byteCount;
} SpriteTiles;

typedef struct SpritePose SpritePose;
typedef struct SpriteDrawing SpriteDrawing;

// Draws one pose of a sprite, in place of the game's own function. poseChanged tells whether
// the pose differs from the one this sprite showed last.
void DrawPoseAnywhere(
    const SpritePose *const *poses,
    const SpriteTiles *const *tiles,
    SpriteDrawing *drawing,
    const void *spriteMasks,
    bool poseChanged
);

#endif // SPARE_SPRITES_H
