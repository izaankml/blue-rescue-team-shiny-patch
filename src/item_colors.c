// Colors items by group, as the Red patch does: TMs by move type, HMs, held items, and a few others.
// Red's choices apply unchanged, because Blue has the same item table, icons, shared sprite palettes, and font.

#include "dungeon.h"
#include "item_colors.h"

#define KEEP_ICON 0xFF

typedef struct ItemColor
{
    uint8_t item;
    uint8_t palette;
    uint8_t icon;
} ItemColor;

typedef struct TmName
{
    uint8_t item;
    uint8_t glyph; // Low byte of the glyph code its name starts with
} TmName;

#include "data/item_colors.h"
#include "data/tm_glyphs.h"

typedef struct ItemParameters
{
    const char *name;
    uint8_t unk4[8];
    uint8_t category;
    uint8_t icon;
    uint8_t unkE[0xF];
    uint8_t palette;
    uint8_t unk1E[2];
} ItemParameters;

_Static_assert(sizeof(ItemParameters) == 32, "ItemParameters");
_Static_assert(offsetof(ItemParameters, icon) == 0xD, "ItemParameters.icon");
_Static_assert(offsetof(ItemParameters, palette) == 0x1D, "ItemParameters.palette");

typedef struct Glyph
{
    const uint8_t *bitmap;
    uint16_t code;
    uint16_t width;
    uint16_t unk8;
    uint16_t flags;
} Glyph;

#define TM_GLYPH_WIDTH 11 // As the original TM glyph
#define TM_GLYPH_FLAGS 0xFF03

// The font palette has one row of 16 colors per window style. Color 11 repeats black in each and no text uses it.
#define FONT_PALETTE_WINDOW_ROWS 7
#define FONT_PURPLE 11
static const uint8_t sFontPurple[3] = {0x4F, 0x27, 0xFF}; // Red's violet
#define ITEM_PALETTE_SLOT 13
#define PALETTE_COLORS 16
#define COLOR_SIZE 4 // Red, green, blue, and a flag byte
#define COLOR_FLAG 0x80

#define SPRITE_TILES ((volatile uint32_t *)0x06400000)
#define TILE_WORDS 8
#define ICON_TILES 4
#define ITEM_ICON_FIRST_TILE 0x1A0
#define ICON_HELD_ITEM 4
#define ICON_TM 8
#define ICON_BLACK_TM 37
#define ICON_BLACK_HELD_ITEM 38

extern ItemParameters *gItemParametersData;

void CpuCopy(void *dest, const void *source, uint32_t size);
void LoadItemParameters(void);
void LoadDungeonIcons(void);
void LoadDungeonPaletteFile(void);

// Red's rainbow item palette, from graphics/ax/pal/13.pal in the Red fork
static const uint8_t sItemPalette[PALETTE_COLORS][3] = {
    {0, 127, 151}, {0, 0, 0}, {191, 119, 39}, {223, 175, 103},
    {255, 151, 39}, {159, 0, 0}, {215, 63, 0}, {223, 47, 47},
    {79, 71, 207}, {55, 191, 95}, {255, 231, 63}, {71, 103, 111},
    {191, 87, 207}, {175, 183, 191}, {255, 167, 223}, {255, 255, 255},
};

#define TM_GLYPH(index) \
    {sTmGlyphBitmaps[index], TM_GLYPH_FIRST_CODE + (index), TM_GLYPH_WIDTH, 0, TM_GLYPH_FLAGS}

static const Glyph sTmGlyphs[TM_GLYPH_COUNT] = {
    TM_GLYPH(0), TM_GLYPH(1), TM_GLYPH(2), TM_GLYPH(3), TM_GLYPH(4),
    TM_GLYPH(5), TM_GLYPH(6), TM_GLYPH(7), TM_GLYPH(8), TM_GLYPH(9),
};

// The item table and names are in video memory, which takes no single-byte writes.
static void WriteByte(const void *address, uint8_t value)
{
    uintptr_t byteAddress = (uintptr_t)address;
    volatile uint16_t *halfword = (volatile uint16_t *)(byteAddress & ~1);

    if (byteAddress & 1) {
        *halfword = (*halfword & 0xFF) | (value << 8);
    }
    else {
        *halfword = (*halfword & 0xFF00) | value;
    }
}

void LoadItemParametersWithColors(void)
{
    LoadItemParameters();
    for (int32_t index = 0; index < ITEM_COLOR_COUNT; index++) {
        const ItemColor *color = &sItemColors[index];
        ItemParameters *item = &gItemParametersData[color->item];

        WriteByte(&item->palette, color->palette);
        if (color->icon != KEEP_ICON) {
            WriteByte(&item->icon, color->icon);
        }
    }
    // Each name starts with a two-byte glyph code, of which only the second byte differs.
    for (int32_t index = 0; index < TM_NAME_COUNT; index++) {
        WriteByte(gItemParametersData[sTmNames[index].item].name + 1, sTmNames[index].glyph);
    }
}

// Replaces the copy of the font palette file, so every window style can draw the purple TM glyphs.
void CopyFontPaletteWithPurple(uint8_t *dest, const uint8_t *source, uint32_t size)
{
    CpuCopy(dest, source, size);
    for (int32_t row = 0; row < FONT_PALETTE_WINDOW_ROWS; row++) {
        uint8_t *color = dest + (row * PALETTE_COLORS + FONT_PURPLE) * COLOR_SIZE;

        color[0] = sFontPurple[0];
        color[1] = sFontPurple[1];
        color[2] = sFontPurple[2];
    }
}

// Called from GetGlyphHook. Returns NULL for every glyph of the game's own font.
const Glyph *GetTmGlyph(uint32_t code)
{
    uint32_t index = code - TM_GLYPH_FIRST_CODE;

    return index < TM_GLYPH_COUNT ? &sTmGlyphs[index] : NULL;
}

// Black is index 1 in every shared palette, and 11 and 12 are greys in palette 5, which the black items use.
static uint32_t MakeBodyBlack(uint32_t pixels)
{
    uint32_t result = 0;

    for (int32_t shift = 0; shift < 32; shift += 4) {
        uint32_t color = (pixels >> shift) & 0xF;

        if (color == 8) {
            color = 12;
        }
        else if (color == 9) {
            color = 11;
        }
        else if (color == 10) {
            color = 1;
        }
        result |= color << shift;
    }
    return result;
}

static void CopyIconInBlack(int32_t sourceIcon, int32_t destIcon)
{
    volatile uint32_t *source = SPRITE_TILES + (ITEM_ICON_FIRST_TILE + sourceIcon * ICON_TILES) * TILE_WORDS;
    volatile uint32_t *dest = SPRITE_TILES + (ITEM_ICON_FIRST_TILE + destIcon * ICON_TILES) * TILE_WORDS;

    for (int32_t word = 0; word < ICON_TILES * TILE_WORDS; word++) {
        dest[word] = MakeBodyBlack(source[word]);
    }
}

// The black icons go in the unused tiles after the dungeon's glyphs, where icon numbers past the original set point.
void LoadDungeonIconsWithBlack(void)
{
    LoadDungeonIcons();
    CopyIconInBlack(ICON_TM, ICON_BLACK_TM);
    CopyIconInBlack(ICON_HELD_ITEM, ICON_BLACK_HELD_ITEM);
}

void LoadDungeonPaletteFileWithItemPalette(void)
{
    uint8_t *color;

    LoadDungeonPaletteFile();
    color = gDungeon->paletteFile->data + ITEM_PALETTE_SLOT * PALETTE_COLORS * COLOR_SIZE;
    for (int32_t index = 0; index < PALETTE_COLORS; index++) {
        color[0] = sItemPalette[index][0];
        color[1] = sItemPalette[index][1];
        color[2] = sItemPalette[index][2];
        color[3] = COLOR_FLAG;
        color += COLOR_SIZE;
    }
}
