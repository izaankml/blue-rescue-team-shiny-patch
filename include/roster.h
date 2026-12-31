#ifndef ROSTER_H
#define ROSTER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "dungeon.h"

// The original game's 413 spots, which its save format holds, and a 414th, Frigid Cavern's eighth,
// so that Munchlax has a place of its own.
#define ORIGINAL_ROSTER_SIZE 413
#define ROSTER_SIZE 414
#define EXTRA_ROSTER_INDEX 413

// Places a patch variable in the original game's roster block, which the game no longer uses
// once the roster has moved into the patch's memory.
#define IN_OLD_ROSTER_BLOCK __attribute__((section(".old_roster")))

enum PokemonFlag
{
    POKEMON_FLAG_EXISTS = 1 << 0,
    POKEMON_FLAG_ON_TEAM = 1 << 1,
    POKEMON_FLAG_SHINY = 1 << 2, // Unused in the original game
    POKEMON_FLAG_NEW = 1 << 14, // In the release menu: not in the roster yet
    POKEMON_FLAG_RELEASE = 1 << 15, // In the release menu: chosen to leave
};

// Join places that mark the hero, the partner, and Pokémon that join only through the story
#define JOINED_AT_HERO 64
#define JOINED_AT_PARTNER 65
#define JOINED_AT_HOWLING_FOREST 68
#define JOINED_AT_POKEMON_SQUARE 69
// Join places that mark a Pokémon that is only along for a job
#define JOINED_AT_CLIENT 71
#define JOINED_AT_GUEST 74

// A team member outside dungeons, or a Pokémon in a Friend Area
typedef struct Pokemon
{
    uint16_t flags;
    bool isTeamLeader;
    uint8_t level;
    uint8_t joinedAt;
    uint8_t joinedAtFloor;
    int16_t species;
    uint8_t unk8[2]; // Cleared when a Pokémon is added to the roster
    uint8_t unkA[54];
} Pokemon;

// A team member as it enters and leaves a dungeon
typedef struct DungeonMon
{
    uint16_t flags;
    bool isTeamLeader;
    uint8_t level;
    uint8_t joinedAt;
    uint8_t joinedAtFloor;
    int16_t iq;
    int16_t rosterIndex; // -1 until the Pokémon is in the roster
    uint16_t unkA;
    int16_t species;
    uint8_t unkE[70];
} DungeonMon;

typedef struct Roster
{
    Pokemon pokemon[ROSTER_SIZE];
    DungeonMon dungeonTeam[MAX_TEAM_MEMBERS];
    Pokemon team[MAX_TEAM_MEMBERS];
} Roster;

_Static_assert(sizeof(Pokemon) == 64, "Pokemon");
_Static_assert(sizeof(DungeonMon) == 84, "DungeonMon");
_Static_assert(offsetof(Pokemon, species) == 6, "Pokemon.species");
_Static_assert(offsetof(DungeonMon, rosterIndex) == 8, "DungeonMon.rosterIndex");
_Static_assert(offsetof(DungeonMon, species) == 12, "DungeonMon.species");
_Static_assert(offsetof(Roster, dungeonTeam) == 0x6780, "Roster.dungeonTeam");
_Static_assert(offsetof(Roster, team) == 0x68D0, "Roster.team");
_Static_assert(sizeof(Roster) == 0x69D0, "Roster");

extern Roster *gRecruitedPokemon;

// The game's own function: copies a Pokémon into its free place in the roster, or gives NULL.
Pokemon *TryAddPokemonToRecruited(Pokemon *pokemon);

#endif // ROSTER_H
