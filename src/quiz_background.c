// Copies the personality quiz's background to the top screen, which the quiz leaves black.

#include <stdbool.h>
#include <stdint.h>

#include "quiz_background.h"

#define TOUCH_PALETTE ((volatile uint16_t *)0x05000000)
#define TOUCH_TILES ((const volatile uint32_t *)0x06008000)
#define TOUCH_TILEMAPS ((const volatile uint32_t *)0x06011000)

#define TOP_LAYER_CONTROL ((volatile uint16_t *)0x04001008)
#define TOP_SCROLL ((volatile uint32_t *)0x04001010)
#define TOP_BLENDING (*(volatile uint32_t *)0x04001050)
#define TOP_PALETTE ((volatile uint16_t *)0x05000400)
#define TOP_TILES ((volatile uint32_t *)0x06208000)
#define TOP_TILEMAPS ((volatile uint32_t *)0x0620C000)

#define FIRST_LAYER 2
#define LAYER_COUNT 2
#define LAYER_CONTROL(layer) (0x580A + (layer) * 0x201) // 512 pixels wide, tilemaps 0x1000 bytes apart
#define EVEN_BLENDING 0x08080844

#define PALETTE_COLORS 16
#define TILE_WORDS (475 * 32 / 4)
#define TILEMAP_WORDS (LAYER_COUNT * 0x1000 / 4)

static uint16_t sLayerControl[LAYER_COUNT];
static uint32_t sBlending;
static bool sShown;

static void CopyVideoWords(volatile uint32_t *dest, const volatile uint32_t *src, int32_t count)
{
    while (count-- != 0) {
        *dest++ = *src++;
    }
}

// Showing it again, or hiding it when it is not shown, does nothing, so the saved screen settings stay those of the game.
void ShowQuizBackgroundOnTop(void)
{
    if (sShown) {
        return;
    }
    sShown = true;
    CopyVideoWords(TOP_TILES, TOUCH_TILES, TILE_WORDS);
    CopyVideoWords(TOP_TILEMAPS, TOUCH_TILEMAPS, TILEMAP_WORDS);
    UpdateQuizBackgroundOnTop();

    sBlending = TOP_BLENDING;
    TOP_BLENDING = EVEN_BLENDING;
    for (int32_t layer = 0; layer < LAYER_COUNT; layer++) {
        sLayerControl[layer] = TOP_LAYER_CONTROL[FIRST_LAYER + layer];
        TOP_LAYER_CONTROL[FIRST_LAYER + layer] = LAYER_CONTROL(layer);
        TOP_SCROLL[FIRST_LAYER + layer] = 0;
    }
}

void UpdateQuizBackgroundOnTop(void)
{
    for (int32_t color = 0; color < PALETTE_COLORS; color++) {
        TOP_PALETTE[color] = TOUCH_PALETTE[color];
    }
}

void HideQuizBackgroundOnTop(void)
{
    if (!sShown) {
        return;
    }
    sShown = false;
    for (int32_t layer = 0; layer < LAYER_COUNT; layer++) {
        TOP_LAYER_CONTROL[FIRST_LAYER + layer] = sLayerControl[layer];
    }
    TOP_BLENDING = sBlending;
    for (int32_t color = 0; color < PALETTE_COLORS; color++) {
        TOP_PALETTE[color] = 0;
    }
}
