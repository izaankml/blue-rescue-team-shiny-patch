// Portraits beside a dialogue: shiny ones for shiny speakers, and normal ones for the species that the game has
// none for. The build adds them to the end of the game's archive of Pokémon files.

#include "monster_data.h"
#include "portraits.h"

#define ADDED_PORTRAITS_OFFSET 0x10C5870 // The size of the original archive
#define LOCATION_UNIT 16

#define MONSTER_ARCHIVE 5
#define FILE_SLOT_COUNT 64
#define NO_MEMORY_HANDLE -1
#define EXPRESSION_COUNT 13

// Who speaks in a dungeon scene, where it is not a certain species
#define SPEAKER_HERO 425
#define SPEAKER_PARTNER 426

extern PortraitFile gFileSlots[FILE_SLOT_COUNT];
extern int32_t gLastFileSlot;

PortraitFile *OpenOriginalPortrait(int32_t species);
void *LoadFileData(PortraitFile *file, void *buffer);
const Pokemon *GetTownPokemon(int32_t character);
Entity *CutsceneGetLeader(void);
Entity *CutsceneGetPartner(void);

// The game's own entries cover the original files only. Each open file needs one for as long as it is open.
static ArchiveEntry sAddedEntries[FILE_SLOT_COUNT];

static PortraitFile *OpenAddedPortrait(int32_t species, bool isShiny)
{
    const PortraitLocation *location = &gAddedPortraits[species][isShiny];

    if (location->size == 0) {
        return NULL;
    }
    for (int32_t step = 1; step <= FILE_SLOT_COUNT; step++) {
        int32_t slot = (gLastFileSlot + step) % FILE_SLOT_COUNT;
        PortraitFile *file = &gFileSlots[slot];

        if (file->entry == NULL) {
            sAddedEntries[slot].offset = ADDED_PORTRAITS_OFFSET + location->start * LOCATION_UNIT;
            sAddedEntries[slot].sizeAndArchive = location->size * LOCATION_UNIT | MONSTER_ARCHIVE << 24;
            *file = (PortraitFile){
                .slot = slot,
                .memoryHandle = NO_MEMORY_HANDLE,
                .entry = &sAddedEntries[slot],
            };
            return file;
        }
    }
    return NULL;
}

static PortraitFile *ChoosePortrait(int32_t species, bool isShiny)
{
    PortraitFile *file = NULL;

    if (species <= 0 || species >= MONSTER_MAX) {
        return NULL;
    }
    if (isShiny) {
        file = OpenAddedPortrait(species, true);
    }
    if (file == NULL) {
        file = OpenOriginalPortrait(species);
    }
    if (file == NULL) {
        file = OpenAddedPortrait(species, false);
    }
    return file;
}

// Most original files lack some expressions. Any Pokémon can be the partner, so a scene can ask for one of those.
void *LoadPortrait(PortraitFile *file, void *buffer)
{
    void *data = LoadFileData(file, buffer);

    for (int32_t expression = 1; expression < EXPRESSION_COUNT; expression++) {
        if (file->images[expression].tiles == NULL) {
            file->images[expression] = file->images[0];
        }
    }
    return data;
}

static PortraitFile *OpenAndLoadPortrait(int32_t species, bool isShiny)
{
    PortraitFile *file = ChoosePortrait(species, isShiny);

    if (file != NULL) {
        LoadPortrait(file, NULL);
    }
    return file;
}

PortraitFile *OpenPortrait(int32_t species)
{
    return OpenAndLoadPortrait(species, false);
}

bool HasPortrait(int32_t species, int32_t expression)
{
    uint32_t expressions = gMonsterData[species].portraits;

    return expressions != 0 ? (expressions >> expression) & 1 : gAddedPortraits[species][false].size != 0;
}

PortraitFile *OpenTownPortrait(int32_t species, int32_t speaker)
{
    const Pokemon *pokemon = GetTownPokemon(speaker);

    return ChoosePortrait(species, pokemon != NULL && (pokemon->flags & POKEMON_FLAG_SHINY));
}

static bool IsShinyEntity(const Entity *entity)
{
    return entity != NULL && (entity->info->visualFlags & VISUAL_FLAG_SHINY);
}

static bool IsShinyOnFloor(int32_t species)
{
    for (int32_t index = 0; index < MAX_DUNGEON_POKEMON; index++) {
        Entity *entity = gDungeon->allPokemon[index];

        if (EntityIsValid(entity) && entity->info->apparentId == species && IsShinyEntity(entity)) {
            return true;
        }
    }
    return false;
}

PortraitFile *OpenScenePortrait(int32_t species, int32_t speaker)
{
    bool isShiny;

    switch (speaker) {
        case SPEAKER_HERO:
            isShiny = IsShinyEntity(CutsceneGetLeader());
            break;
        case SPEAKER_PARTNER:
            isShiny = IsShinyEntity(CutsceneGetPartner());
            break;
        default:
            isShiny = IsShinyOnFloor(species);
            break;
    }
    return OpenAndLoadPortrait(species, isShiny);
}
