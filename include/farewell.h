#ifndef FAREWELL_H
#define FAREWELL_H

#include "menu.h"
#include "roster.h"

uint8_t GetFarewellOrigin(const Pokemon *pokemon);
// Follows GetFarewellOrigin for the same Pokémon.
void AskLastFarewellQuestion(
    const char *text, int32_t unk1, int32_t defaultAction, const MenuItem *items, const uint16_t *disabledItems,
    int32_t unk5, int32_t unk6, const void *portrait, uint16_t flags
);

#endif // FAREWELL_H
