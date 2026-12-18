// The last question before a farewell to Latios or Latias, as in the Red patch. The original game says that another
// one can never join, but the rematch with Latios brings both back once neither is on the roster.

#include "farewell.h"
#include "rematches.h"

static bool sIsTwin;

// The menus ask the last question about a Pokémon that joined in a place of the story.
uint8_t GetFarewellOrigin(const Pokemon *pokemon)
{
    sIsTwin = pokemon->species == SPECIES_LATIAS || pokemon->species == SPECIES_LATIOS;
    return sIsTwin ? JOINED_AT_POKEMON_SQUARE : pokemon->joinedAt;
}

void AskLastFarewellQuestion(
    const char *text, int32_t unk1, int32_t defaultAction, const MenuItem *items, const uint16_t *disabledItems,
    int32_t unk5, int32_t unk6, const void *portrait, uint16_t flags
)
{
    if (sIsTwin) {
        text = "If you say farewell to this\nPok\xe9mon~2c it will be gone.#P"
            "You will not be able to get another one\nunless its twin is also released.\n"
            "Will you release it anyway?";
    }
    OpenMenuDialogue(text, unk1, defaultAction, items, disabledItems, unk5, unk6, portrait, flags);
}
