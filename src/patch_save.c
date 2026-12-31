// Stores the patch's data in two parts of the save block that the game leaves
// unused: the settings and the recruits a run sent home in the 63 bytes at its
// end, and the list of shiny Pokémon and Exp All's banks at the end of the space
// for the roster. The game's own checksum covers both.

#include "exp_all.h"
#include "extra_roster_spot.h"
#include "patch_save.h"
#include "recruiting.h"
#include "roster.h"
#include "settings.h"

#define PATCH_SAVE_MAGIC 0x594E4853 // "SHNY"

#define SETTINGS_SPACE 63
// At the end of the space, so the settings can grow before them
#define RUN_RECRUITS_OFFSET (SETTINGS_SPACE - RUN_RECRUITS_SAVE_SIZE)
#define ROSTER_SPACE_UNUSED 1149
#define SETTINGS_SAVE_VERSION 2
#define ROSTER_SAVE_VERSION 1

// The original game's roster, then the team in a dungeon, then the team's entries from before it.
// The extra spot keeps its shiny bit in its own record.
#define SAVED_POKEMON (ORIGINAL_ROSTER_SIZE + MAX_TEAM_MEMBERS + MAX_TEAM_MEMBERS)

typedef struct SettingsSave
{
    uint32_t magic;
    uint8_t version;
    Settings settings;
} SettingsSave;

typedef struct RosterSave
{
    uint32_t magic;
    uint8_t version;
    uint8_t shinies[(SAVED_POKEMON + 7) / 8]; // One bit each
} RosterSave;

_Static_assert(sizeof(SettingsSave) <= RUN_RECRUITS_OFFSET,
    "The patch's settings and a run's recruits must fit in the unused save space");
_Static_assert(sizeof(RosterSave) + EXP_ALL_SAVE_SIZE + EXTRA_SPOT_SAVE_SIZE <= ROSTER_SPACE_UNUSED,
    "The shiny list, Exp All, and the extra spot must fit in the unused save space");

uint32_t SaveMailInfo(uint8_t *buffer, uint32_t size);
uint32_t RestoreMailInfo(uint8_t *buffer, uint32_t size);
uint32_t SavePoke2s(uint8_t *buffer, uint32_t size);
uint32_t RestorePoke2s(uint8_t *buffer, uint32_t size);

// The settings follow data of odd length, so they may be unaligned and are copied by bytes.
static void CopyBytes(void *dest, const void *src, uint32_t count)
{
    uint8_t *destBytes = dest;
    const uint8_t *srcBytes = src;

    while (count-- != 0) {
        *destBytes++ = *srcBytes++;
    }
}

uint32_t SaveMailAndSettings(uint8_t *buffer, uint32_t mailSize)
{
    uint32_t mailResult = SaveMailInfo(buffer, mailSize);
    SettingsSave save = {
        .magic = PATCH_SAVE_MAGIC,
        .version = SETTINGS_SAVE_VERSION,
        .settings = gSettings,
    };

    CopyBytes(buffer + mailSize, &save, sizeof(save));
    SaveRunRecruits(buffer + mailSize + RUN_RECRUITS_OFFSET);
    return mailResult;
}

uint32_t RestoreMailAndSettings(uint8_t *buffer, uint32_t mailSize)
{
    SettingsSave save;

    CopyBytes(&save, buffer + mailSize, sizeof(save));
    // Saves made without the patch keep the default settings.
    ResetSettings();
    if (save.magic == PATCH_SAVE_MAGIC && save.version == SETTINGS_SAVE_VERSION) {
        gSettings = save.settings;
        RepairSettings();
    }
    RestoreRunRecruits(buffer + mailSize + RUN_RECRUITS_OFFSET);
    return RestoreMailInfo(buffer, mailSize);
}

static uint16_t *GetSavedPokemonFlags(int32_t index)
{
    if (index < ORIGINAL_ROSTER_SIZE) {
        return &gRecruitedPokemon->pokemon[index].flags;
    }
    index -= ORIGINAL_ROSTER_SIZE;
    if (index < MAX_TEAM_MEMBERS) {
        return &gRecruitedPokemon->dungeonTeam[index].flags;
    }
    return &gRecruitedPokemon->team[index - MAX_TEAM_MEMBERS].flags;
}

// The team in a dungeon is stored right after the space for the roster.
uint32_t SaveTeamAndShinies(uint8_t *buffer, uint32_t size)
{
    RosterSave save = {
        .magic = PATCH_SAVE_MAGIC,
        .version = ROSTER_SAVE_VERSION,
    };

    for (int32_t index = 0; index < SAVED_POKEMON; index++) {
        if (*GetSavedPokemonFlags(index) & POKEMON_FLAG_SHINY) {
            save.shinies[index / 8] |= 1 << (index % 8);
        }
    }
    CopyBytes(buffer - sizeof(save), &save, sizeof(save));
    SaveExpAll(buffer - sizeof(save) - EXP_ALL_SAVE_SIZE);
    SaveExtraSpot(buffer - sizeof(save) - EXP_ALL_SAVE_SIZE - EXTRA_SPOT_SAVE_SIZE);
    return SavePoke2s(buffer, size);
}

uint32_t RestoreTeamAndShinies(uint8_t *buffer, uint32_t size)
{
    uint32_t teamResult = RestorePoke2s(buffer, size);
    RosterSave save;

    CopyBytes(&save, buffer - sizeof(save), sizeof(save));
    RestoreExpAll(buffer - sizeof(save) - EXP_ALL_SAVE_SIZE);
    RestoreExtraSpot(buffer - sizeof(save) - EXP_ALL_SAVE_SIZE - EXTRA_SPOT_SAVE_SIZE);
    if (save.magic != PATCH_SAVE_MAGIC || save.version != ROSTER_SAVE_VERSION) {
        return teamResult;
    }
    for (int32_t index = 0; index < SAVED_POKEMON; index++) {
        if (save.shinies[index / 8] & (1 << (index % 8))) {
            *GetSavedPokemonFlags(index) |= POKEMON_FLAG_SHINY;
        }
    }
    return teamResult;
}
