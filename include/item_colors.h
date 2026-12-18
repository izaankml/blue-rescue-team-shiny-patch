#ifndef ITEM_COLORS_H
#define ITEM_COLORS_H

#include <stdint.h>

// Each wraps the game's own loader and adds the item colors to what it loaded.
void LoadItemParametersWithColors(void);
void LoadDungeonIconsWithBlack(void);
void LoadDungeonPaletteFileWithItemPalette(void);
void CopyFontPaletteWithPurple(uint8_t *dest, const uint8_t *source, uint32_t size);

#endif // ITEM_COLORS_H
