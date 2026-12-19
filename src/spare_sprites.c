// Draws Pokémon from spare sprite memory. The dungeon's screen has 128 KB of it, and the
// game's tile numbers reach the first 32 KB. The DS's bitmap sprites reach all of it. They
// hold colors in place of palette numbers, so a pose is converted when it is first shown and
// again whenever its palette changes, as in a fade or under a weather's tint.

#include <stddef.h>

#include "shiny.h"
#include "spare_sprites.h"

#define TILE_WORDS 8
#define TILE_BYTES (TILE_WORDS * 4)
#define MAX_POSE_TILES 64 // No pose of any Pokémon has more

// Bitmap sprites are numbered in steps of 128 bytes, which is one tile's worth of colors.
#define SPRITE_MEMORY 0x06400000
#define BITMAP_STEP 128
#define FIRST_SPARE_STEP 256 // The first 32 KB belong to the game
#define BUFFERS_PER_SPRITE 2

#define DISPLAY_CONTROL (*(volatile uint32_t *)0x04000000)
#define BITMAP_SPRITES_IN_STEPS (1 << 6)
#define BLEND_WEIGHTS (*(const volatile uint16_t *)0x04000052)

#define OPAQUE_COLOR 0x8000
#define MODE_MASK (3 << 10)
#define MODE_TRANSLUCENT (1 << 10)
#define MODE_BITMAP (3 << 10)
#define SOLID 15

#define SPRITE_PALETTES 256 // Where the sprites' colors start among all colors
#define MAX_DRAWN_SPRITES 128

// Every pixel of a pose passes through these functions, so speed counts for more than size.
#define FAST __attribute__((optimize("O2")))

// One rectangle of a pose
struct SpritePose
{
    int16_t tiles; // Which tiles to load for it, or -1 for tiles that another part loads
    uint8_t unk2[2];
    uint16_t flags1; // Its shape is in the top two bits
    uint16_t flags2; // Its size is in the top two bits
    uint16_t flags3; // Its first tile, counted from the first one of the pose
};

struct SpriteDrawing
{
    uint8_t unk0[0x14];
    int16_t firstTile;
    int16_t layer;
    int16_t pose;
    int16_t lastPose;
    uint8_t unk1C[2];
    uint8_t palette;
};

// What the game copies to the screen's list of sprites
typedef struct DrawnSprite
{
    uint16_t attributes[3];
    uint16_t unk6;
} DrawnSprite;

typedef struct SpareSprite
{
    uint32_t pixelPairs[256]; // The two colors that a byte of pixels stands for
    uint16_t colors[PALETTE_COLORS];
    const uint8_t *remap;
    uint8_t shownBuffer;
    bool isStale; // Its pose or colors changed since it was converted
    bool hasNewColors; // Its pixel pairs are from before the last change
} SpareSprite;

typedef struct PartSize
{
    uint8_t columns;
    uint8_t rows;
} PartSize;

_Static_assert(sizeof(SpritePose) == 10, "SpritePose");
_Static_assert(offsetof(SpriteDrawing, firstTile) == 0x14, "SpriteDrawing.firstTile");
_Static_assert(offsetof(SpriteDrawing, pose) == 0x18, "SpriteDrawing.pose");
_Static_assert(offsetof(SpriteDrawing, palette) == 0x1E, "SpriteDrawing.palette");
_Static_assert(sizeof(DrawnSprite) == 8, "DrawnSprite");

extern const uint16_t gPaletteBuffer[];
extern DrawnSprite gDrawnSprites[MAX_DRAWN_SPRITES];
extern int32_t gDrawnSpriteCount;

void CpuCopy(void *dest, const void *src, uint32_t byteCount);
void CpuClear(void *dest, uint32_t byteCount);
void DrawPose(
    const SpritePose *const *poses,
    const SpriteTiles *const *tiles,
    SpriteDrawing *drawing,
    const void *spriteMasks,
    bool poseChanged
);
void AddAxSprite(const SpritePose *part, const SpriteDrawing *drawing, const SpriteTiles *tiles, const void *spriteMasks);

// By shape, then size, in tiles
static const PartSize sPartSizes[4][4] = {
    {{1, 1}, {2, 2}, {4, 4}, {8, 8}},
    {{2, 1}, {4, 1}, {4, 2}, {8, 4}},
    {{1, 2}, {1, 4}, {2, 4}, {4, 8}},
    {{0, 0}, {0, 0}, {0, 0}, {0, 0}},
};

static SpareSprite sSpareSprites[SPARE_SPRITE_COUNT];
static uint32_t sPoseTiles[MAX_POSE_TILES * TILE_WORDS];

static bool IsLastPart(const SpritePose *part)
{
    return (uint16_t)part->tiles == 0xFFFF && part->unk2[0] == 0xFF && part->unk2[1] == 0xFF;
}

static PartSize GetPartSize(const SpritePose *part)
{
    return sPartSizes[part->flags1 >> 14][part->flags2 >> 14];
}

static int32_t GetBufferStep(const SpareSprite *sprite, int32_t buffer)
{
    return FIRST_SPARE_STEP + ((sprite - sSpareSprites) * BUFFERS_PER_SPRITE + buffer) * MAX_POSE_TILES;
}

static void LoadPoseTiles(const SpritePose *part, const SpriteTiles *const *tiles)
{
    uint8_t *dest = (uint8_t *)sPoseTiles;
    uint32_t bytesLeft = sizeof(sPoseTiles);

    for (; !IsLastPart(part); part++) {
        if (part->tiles < 0) {
            continue;
        }
        for (const SpriteTiles *run = tiles[part->tiles]; run->byteCount != 0; run++) {
            if (run->byteCount > bytesLeft) {
                return;
            }
            if (run->pixels != NULL) {
                CpuCopy(dest, run->pixels, run->byteCount);
            }
            else {
                CpuClear(dest, run->byteCount);
            }
            dest += run->byteCount;
            bytesLeft -= run->byteCount;
        }
    }
}

FAST static void PreparePixelPairs(SpareSprite *sprite)
{
    uint32_t colors[PALETTE_COLORS];
    uint32_t *pair = sprite->pixelPairs;

    colors[0] = 0;
    for (int32_t pixel = 1; pixel < PALETTE_COLORS; pixel++) {
        colors[pixel] = sprite->colors[sprite->remap != NULL ? sprite->remap[pixel] : pixel] | OPAQUE_COLOR;
    }
    for (int32_t high = 0; high < PALETTE_COLORS; high++) {
        uint32_t highColor = colors[high] << 16;

        for (int32_t low = 0; low < PALETTE_COLORS; low++) {
            *pair++ = colors[low] | highColor;
        }
    }
}

// Tiles lie one after the other, and a bitmap lies row by row.
FAST static uint32_t *ConvertPart(uint32_t *dest, const uint32_t *tiles, PartSize size, const uint32_t *pixelPairs)
{
    for (int32_t tileRow = 0; tileRow < size.rows; tileRow++) {
        for (int32_t pixelRow = 0; pixelRow < TILE_WORDS; pixelRow++) {
            const uint32_t *source = tiles + pixelRow;

            for (int32_t column = 0; column < size.columns; column++) {
                uint32_t pixels = *source;

                if (pixels == 0) {
                    dest[0] = 0;
                    dest[1] = 0;
                    dest[2] = 0;
                    dest[3] = 0;
                }
                else {
                    uint32_t first = pixelPairs[pixels & 0xFF];
                    uint32_t second = pixelPairs[pixels >> 8 & 0xFF];
                    uint32_t third = pixelPairs[pixels >> 16 & 0xFF];
                    uint32_t fourth = pixelPairs[pixels >> 24];

                    dest[0] = first;
                    dest[1] = second;
                    dest[2] = third;
                    dest[3] = fourth;
                }
                dest += 4;
                source += TILE_WORDS;
            }
        }
        tiles += size.columns * TILE_WORDS;
    }
    return dest;
}

static void ConvertPose(const SpareSprite *sprite, const SpritePose *part, const SpriteTiles *const *tiles, int32_t buffer)
{
    uint32_t *dest = (uint32_t *)(SPRITE_MEMORY + GetBufferStep(sprite, buffer) * BITMAP_STEP);
    int32_t tilesLeft = MAX_POSE_TILES;

    LoadPoseTiles(part, tiles);
    for (; !IsLastPart(part); part++) {
        PartSize size = GetPartSize(part);
        int32_t firstTile = part->flags3 & 0x3FF;
        int32_t tileCount = size.columns * size.rows;

        tilesLeft -= tileCount;
        if (tilesLeft < 0 || firstTile + tileCount > MAX_POSE_TILES) {
            return;
        }
        dest = ConvertPart(dest, &sPoseTiles[firstTile * TILE_WORDS], size, sprite->pixelPairs);
    }
}

static bool UpdateColors(SpareSprite *sprite, int32_t palette, const uint8_t *remap)
{
    const uint16_t *colors = &gPaletteBuffer[SPRITE_PALETTES + palette * PALETTE_COLORS];
    bool haveChanged = sprite->remap != remap;

    sprite->remap = remap;
    for (int32_t color = 1; color < PALETTE_COLORS; color++) {
        if (sprite->colors[color] != colors[color]) {
            sprite->colors[color] = colors[color];
            haveChanged = true;
        }
    }
    return haveChanged;
}

// A translucent bitmap sprite carries its own weight, where the game's sprites share one.
static uint32_t GetOpacity(const DrawnSprite *drawn)
{
    uint32_t weight;

    if ((drawn->attributes[0] & MODE_MASK) != MODE_TRANSLUCENT) {
        return SOLID;
    }
    weight = BLEND_WEIGHTS & 0x1F;
    if (weight == 0) {
        return 0;
    }
    return weight > SOLID ? SOLID : weight - 1;
}

static void DrawSparePose(
    SpareSprite *sprite,
    const SpritePose *pose,
    const SpriteTiles *const *tiles,
    SpriteDrawing *drawing,
    const void *spriteMasks
)
{
    int32_t buffer = sprite->isStale ? sprite->shownBuffer ^ 1 : sprite->shownBuffer;
    int32_t step = GetBufferStep(sprite, buffer);
    int16_t spareTile = drawing->firstTile;
    bool isOnScreen = false;

    drawing->firstTile = 0;
    for (const SpritePose *part = pose; !IsLastPart(part); part++) {
        int32_t drawnBefore = gDrawnSpriteCount;
        PartSize size = GetPartSize(part);

        // The game leaves out the parts that are off the screen.
        AddAxSprite(part, drawing, NULL, spriteMasks);
        if (gDrawnSpriteCount != drawnBefore) {
            DrawnSprite *drawn = &gDrawnSprites[drawnBefore];
            uint32_t opacity = GetOpacity(drawn);

            drawn->attributes[0] |= MODE_BITMAP;
            drawn->attributes[2] = opacity << 12 | (drawn->attributes[2] & (3 << 10)) | step;
            isOnScreen = true;
        }
        step += size.columns * size.rows;
    }
    drawing->firstTile = spareTile;

    if (!isOnScreen) {
        return;
    }
    DISPLAY_CONTROL |= BITMAP_SPRITES_IN_STEPS;
    if (sprite->hasNewColors) {
        PreparePixelPairs(sprite);
        sprite->hasNewColors = false;
    }
    if (sprite->isStale) {
        ConvertPose(sprite, pose, tiles, buffer);
        sprite->shownBuffer = buffer;
        sprite->isStale = false;
    }
}

void DrawPoseAnywhere(
    const SpritePose *const *poses,
    const SpriteTiles *const *tiles,
    SpriteDrawing *drawing,
    const void *spriteMasks,
    bool poseChanged
)
{
    uint32_t spare = drawing->firstTile - FIRST_SPARE_TILE;
    SpareSprite *sprite;

    if (spare >= SPARE_SPRITE_COUNT) {
        DrawPose(poses, tiles, drawing, spriteMasks, poseChanged);
        return;
    }
    sprite = &sSpareSprites[spare];
    if (UpdateColors(sprite, drawing->palette, GetDrawingRemap())) {
        sprite->hasNewColors = true;
        sprite->isStale = true;
    }
    if (poseChanged) {
        sprite->isStale = true;
    }
    DrawSparePose(sprite, poses[drawing->pose], tiles, drawing, spriteMasks);
}
