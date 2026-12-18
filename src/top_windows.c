// Keeps a copy of the top screen's windows, so a menu can use that screen and put them back exactly.

#include "menu.h"
#include "roster.h"

#define WINDOW_TILE_WORDS (MAX_WINDOW_TILES * 32 / 4)
#define WINDOW_TILEMAP_WORDS (2 * 0x1000 / 4) // One for text and one for the window background
#define WINDOW_STATE_WORDS (MAX_WINDOWS * 0x48 / 4)
#define TOP_SCREEN_TILES ((uint32_t *)0x06200000)

extern uint32_t gTopWindowTiles[WINDOW_TILE_WORDS];
extern uint32_t gTopWindowTilemaps[WINDOW_TILEMAP_WORDS];
extern uint32_t gTopWindowStates[WINDOW_STATE_WORDS];
extern WindowTemplates gTopWindowTemplates;
extern bool gTopTilemapsChanged;

static struct
{
    uint32_t tiles[WINDOW_TILE_WORDS];
    uint32_t tilemaps[WINDOW_TILEMAP_WORDS];
    uint32_t states[WINDOW_STATE_WORDS];
    WindowTemplates templates;
} sSaved IN_OLD_ROSTER_BLOCK;

static void CopyWords(uint32_t *dest, const uint32_t *src, int32_t count)
{
    while (count-- != 0) {
        *dest++ = *src++;
    }
}

void SaveTopWindows(void)
{
    CopyWords(sSaved.tiles, gTopWindowTiles, WINDOW_TILE_WORDS);
    CopyWords(sSaved.tilemaps, gTopWindowTilemaps, WINDOW_TILEMAP_WORDS);
    CopyWords(sSaved.states, gTopWindowStates, WINDOW_STATE_WORDS);
    sSaved.templates = gTopWindowTemplates;
}

void RestoreTopWindows(void)
{
    CopyWords(gTopWindowTiles, sSaved.tiles, WINDOW_TILE_WORDS);
    CopyWords(TOP_SCREEN_TILES, sSaved.tiles, WINDOW_TILE_WORDS);
    CopyWords(gTopWindowTilemaps, sSaved.tilemaps, WINDOW_TILEMAP_WORDS);
    CopyWords(gTopWindowStates, sSaved.states, WINDOW_STATE_WORDS);
    gTopWindowTemplates = sSaved.templates;
    gTopTilemapsChanged = true;
}
