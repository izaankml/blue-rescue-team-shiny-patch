#ifndef PORTRAITS_H
#define PORTRAITS_H

#include "shiny.h"

typedef struct PortraitImage
{
    const uint8_t (*palette)[4]; // Red, green, blue, and an unused byte
    const void *tiles;
} PortraitImage;

// A file in one of the game's archives
typedef struct ArchiveEntry
{
    char name[8];
    uint32_t offset;
    uint32_t sizeAndArchive; // The number of the archive is in the highest byte
} ArchiveEntry;

typedef struct PortraitFile
{
    int32_t slot;
    int32_t memoryHandle;
    const ArchiveEntry *entry; // NULL while the slot is free
    PortraitImage *images; // One per expression. The first is the neutral face
} PortraitFile;

_Static_assert(sizeof(ArchiveEntry) == 16, "ArchiveEntry");
_Static_assert(sizeof(PortraitFile) == 16, "PortraitFile");

// Where a portrait lies among the added ones, in units of 16 bytes. The size is 0 where there is none.
typedef struct PortraitLocation
{
    uint16_t start;
    uint16_t size;
} PortraitLocation;

// The normal and the shiny portrait of each species
extern const PortraitLocation gAddedPortraits[MONSTER_MAX][2];

// Returns NULL for a species without portraits.
PortraitFile *OpenPortrait(int32_t species);
bool HasPortrait(int32_t species, int32_t expression);
void CloseFile(PortraitFile *file);

// In town, the game loads the file after it has opened it.
PortraitFile *OpenTownPortrait(int32_t species, int32_t speaker);
void *LoadPortrait(PortraitFile *file, void *buffer);

// In the scenes of a dungeon
PortraitFile *OpenScenePortrait(int32_t species, int32_t speaker);

#endif // PORTRAITS_H
