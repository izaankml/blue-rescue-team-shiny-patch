// Draws shiny Pokémon. A shiny uses another of the game's shared palettes, and
// most species also renumber their pixels so each part picks the right color.

#include "shiny.h"
#include "starter_fallbacks.h"

#define TILE_COPY_COUNT 160

typedef struct TileCopy
{
    uint32_t byteCount;
    const void *src;
    void *dest;
} TileCopy;

// One run of tiles in a sprite frame. A run of zero bytes ends the list.
typedef struct SpriteTiles
{
    const void *pixels;
    uint32_t byteCount;
} SpriteTiles;

// Each screen has its own queue of tiles to copy to video memory.
extern TileCopy gTileCopyQueue[TILE_COPY_COUNT];
extern TileCopy *gTileCopyCursor;
extern TileCopy gTopTileCopyQueue[TILE_COPY_COUNT];
extern TileCopy *gTopTileCopyCursor;

uint8_t GetPokemonOverworldPalette(int32_t species, bool recolorShopKecleon);
void CpuCopy(void *dest, const void *src, uint32_t byteCount);
void RegisterSpriteParts_80052BC(const SpriteTiles *tiles);
void RegisterTopSpriteParts(const SpriteTiles *tiles);
void DoAxFrame_800558C(void *axData, int32_t x, int32_t y, uint32_t priority, uint32_t palette, void *spriteMasks);
void DoTopAxFrame(void *axData, int32_t x, int32_t y, uint32_t priority, uint32_t palette, void *spriteMasks);
void InitTownSprite(TownSprite *sprite, const void *appearance, uint32_t flags);
// The Pokémon that a character in town stands for, or NULL for the others
const Pokemon *GetTownPokemon(int32_t character);
const Pokemon *GetHero(void);

// Remap chosen for the Pokémon about to be drawn, the one in effect while its
// tiles are queued, and the ones recorded for each queued copy.
static const uint8_t *sChosenRemap = NULL;
static const uint8_t *sDrawingRemap = NULL;
static const uint8_t *sQueuedRemap[TILE_COPY_COUNT] IN_OLD_ROSTER_BLOCK;
static const uint8_t *sTopQueuedRemap[TILE_COPY_COUNT] IN_OLD_ROSTER_BLOCK;

// What to mark the next new character in town with
static int16_t sNewTownShiny = 0;
static uint8_t sNewTownTeamPlace = 0;
// The maps choose the hero's palette once and draw the hero every frame.
static const uint8_t *sHeroRemap = NULL;

static const uint8_t *GetShinyRemap(int32_t species)
{
    return gMonsterShinyIndexRemapActive[species] ? gMonsterShinyIndexRemap[species] : NULL;
}

static bool HasShinyColors(int32_t species)
{
    return species > 0 && species < MONSTER_MAX;
}

static bool IsShinyPokemon(const Pokemon *pokemon)
{
    return pokemon != NULL && (pokemon->flags & POKEMON_FLAG_SHINY);
}

// Dungeons, on both screens

uint8_t ChooseDungeonPalette(int32_t species, const EntityInfo *info)
{
    if (!(info->visualFlags & VISUAL_FLAG_SHINY) || !HasShinyColors(species)) {
        sChosenRemap = NULL;
        return GetPokemonOverworldPalette(species, false);
    }
    sChosenRemap = GetShinyRemap(species);
    return gMonsterShinyPalette[species];
}

// A decoy hides the Pokémon behind it, so it keeps its normal colors.
uint8_t ChooseDecoyPalette(int32_t species, bool recolorShopKecleon)
{
    sChosenRemap = NULL;
    return GetPokemonOverworldPalette(species, recolorShopKecleon);
}

void DrawMonsterFrame(void *axData, int32_t x, int32_t y, uint32_t priority, uint32_t palette, void *spriteMasks)
{
    sDrawingRemap = sChosenRemap;
    DoAxFrame_800558C(axData, x, y, priority, palette, spriteMasks);
    sDrawingRemap = NULL;
}

void DrawTeamPanelFrame(void *axData, int32_t x, int32_t y, uint32_t priority, uint32_t palette, void *spriteMasks)
{
    sDrawingRemap = sChosenRemap;
    DoTopAxFrame(axData, x, y, priority, palette, spriteMasks);
    sDrawingRemap = NULL;
}

// Town and Friend Areas

uint8_t ChooseTownPalette(int32_t species, bool recolorShopKecleon, int32_t character)
{
    sNewTownTeamPlace = GetTeamPlace(character);
    if (!HasShinyColors(species) || !IsShinyPokemon(GetTownPokemon(character))) {
        return GetPokemonOverworldPalette(species, recolorShopKecleon);
    }
    sNewTownShiny = species;
    return gMonsterShinyPalette[species];
}

void InitTownSpriteWithColors(TownSprite *sprite, const void *appearance, uint32_t flags)
{
    InitTownSprite(sprite, appearance, flags);
    sprite->shinySpecies = sNewTownShiny;
    sprite->teamPlace = sNewTownTeamPlace;
    sNewTownShiny = 0;
    sNewTownTeamPlace = 0;
}

void DrawTownFrame(TownSprite *sprite, int32_t x, int32_t y, uint32_t priority, uint32_t palette, void *spriteMasks)
{
    const SpritePart *const *ownPoses = sprite->poses;

    if (HasShinyColors(sprite->shinySpecies)) {
        sDrawingRemap = GetShinyRemap(sprite->shinySpecies);
    }
    sprite->poses = GetTownPoses(sprite);
    DoAxFrame_800558C(sprite, x, y, priority, palette, spriteMasks);
    sprite->poses = ownPoses;
    sDrawingRemap = NULL;
}

// The hero on the world map and on the Friend Area map

uint8_t ChooseHeroPalette(int32_t species, bool recolorShopKecleon)
{
    if (!HasShinyColors(species) || !IsShinyPokemon(GetHero())) {
        sHeroRemap = NULL;
        return GetPokemonOverworldPalette(species, recolorShopKecleon);
    }
    sHeroRemap = GetShinyRemap(species);
    return gMonsterShinyPalette[species];
}

void DrawHeroFrame(void *axData, int32_t x, int32_t y, uint32_t priority, uint32_t palette, void *spriteMasks)
{
    sDrawingRemap = sHeroRemap;
    DoAxFrame_800558C(axData, x, y, priority, palette, spriteMasks);
    sDrawingRemap = NULL;
}

// Every sprite is queued in one of these two, so no copy can inherit the remap of an earlier one.

void QueueSpriteTiles(const SpriteTiles *tiles)
{
    const TileCopy *firstCopy = gTileCopyCursor;

    RegisterSpriteParts_80052BC(tiles);
    for (const TileCopy *copy = firstCopy; copy < gTileCopyCursor; copy++) {
        sQueuedRemap[copy - gTileCopyQueue] = sDrawingRemap;
    }
}

void QueueTopSpriteTiles(const SpriteTiles *tiles)
{
    const TileCopy *firstCopy = gTopTileCopyCursor;

    RegisterTopSpriteParts(tiles);
    for (const TileCopy *copy = firstCopy; copy < gTopTileCopyCursor; copy++) {
        sTopQueuedRemap[copy - gTopTileCopyQueue] = sDrawingRemap;
    }
}

// Video memory ignores single-byte writes, so pixels are written two bytes at a time.
static void CopyTiles(uint16_t *dest, const uint8_t *src, uint32_t byteCount, const uint8_t *remap)
{
    if (remap == NULL) {
        CpuCopy(dest, src, byteCount);
        return;
    }
    for (uint32_t offset = 0; offset < byteCount; offset += 2) {
        uint32_t low = remap[src[offset] & 0xF] | remap[src[offset] >> 4] << 4;
        uint32_t high = remap[src[offset + 1] & 0xF] | remap[src[offset + 1] >> 4] << 4;

        *dest++ = low | high << 8;
    }
}

void CopySpriteTiles(uint16_t *dest, const uint8_t *src, uint32_t byteCount, const TileCopy *copy)
{
    CopyTiles(dest, src, byteCount, sQueuedRemap[copy - gTileCopyQueue]);
}

void CopyTopSpriteTiles(uint16_t *dest, const uint8_t *src, uint32_t byteCount, const TileCopy *copy)
{
    CopyTiles(dest, src, byteCount, sTopQueuedRemap[copy - gTopTileCopyQueue]);
}
