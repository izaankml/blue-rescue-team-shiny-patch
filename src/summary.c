// Adds a line to the Info page of a Pokémon's summary that tells if it is shiny.

#include "menu.h"
#include "shiny.h"

#define SHINY_LINE_Y 63
#define LINE_HEIGHT 10

// What a summary shows. The original game leaves the last member listed here unused.
typedef struct SummaryInfo
{
    uint8_t unk0[0x39];
    bool isShiny;
} SummaryInfo;

_Static_assert(offsetof(SummaryInfo, isShiny) == 0x39, "SummaryInfo.isShiny");

void SetSummaryInfo(SummaryInfo *summary, const Pokemon *pokemon, bool unlockedEvolutions);
void SetSummaryInfoFromEntity(SummaryInfo *summary, const Entity *entity);

void SetSummaryInfoWithColors(SummaryInfo *summary, const Pokemon *pokemon, bool unlockedEvolutions)
{
    SetSummaryInfo(summary, pokemon, unlockedEvolutions);
    summary->isShiny = (pokemon->flags & POKEMON_FLAG_SHINY) != 0;
}

void SetSummaryInfoFromEntityWithColors(SummaryInfo *summary, const Entity *entity)
{
    SetSummaryInfoFromEntity(summary, entity);
    summary->isShiny = (entity->info->visualFlags & VISUAL_FLAG_SHINY) != 0;
}

// Prints the line, then the heading that the original game has in its place.
void PrintShinyLine(const SummaryInfo *summary, int32_t windowId, const char *nextLine)
{
    const char *text = summary->isShiny ? "Shiny:#>52.Yes" : "Shiny:#>52.No";

    PrintFormattedStringOnWindow(4, SHINY_LINE_Y, text, windowId, '\0');
    PrintFormattedStringOnWindow(4, SHINY_LINE_Y + LINE_HEIGHT, nextLine, windowId, '\0');
}
