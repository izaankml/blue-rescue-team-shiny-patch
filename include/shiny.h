#ifndef SHINY_H
#define SHINY_H

#include "dungeon.h"
#include "roster.h"

#define MONSTER_MAX 424
#define PALETTE_COLORS 16

// Colors, for drawing
extern const uint8_t gMonsterShinyPalette[MONSTER_MAX];
extern const uint8_t gMonsterShinyIndexRemapActive[MONSTER_MAX];
extern const uint8_t gMonsterShinyIndexRemap[MONSTER_MAX][PALETTE_COLORS];

// The renumbering of the pixels of the Pokémon being drawn, or NULL.
const uint8_t *GetDrawingRemap(void);

// What a wild Pokémon is spawned from
typedef struct SpawnInfo
{
    int16_t species;
    uint8_t behavior;
} SpawnInfo;

// A wild Pokémon that may join. The original game leaves isShiny and the byte after it unused.
typedef struct RecruitInfo
{
    int16_t species;
    int16_t posX;
    int16_t posY;
    uint8_t unk6[8];
    bool isShiny;
    uint8_t unkF;
    uint8_t unk10[12];
    Item heldItem;
} RecruitInfo;

_Static_assert(offsetof(SpawnInfo, behavior) == 2, "SpawnInfo.behavior");
_Static_assert(offsetof(RecruitInfo, isShiny) == 14, "RecruitInfo.isShiny");
_Static_assert(offsetof(RecruitInfo, heldItem) == 0x1C, "RecruitInfo.heldItem");

// The N in "1 in N" for this species under the chosen rate.
int32_t GetShinyOdds(int32_t species);
// Decides whether a Pokémon that has just spawned is shiny, and returns it.
Entity *RollWildShiny(Entity *entity, const SpawnInfo *spawnInfo);
// The flags of a Pokémon created outside of a dungeon floor, with the shiny one added by chance.
uint32_t RollNewPokemonFlags(int32_t species, uint32_t flags);

// Joining
void RecordRecruitWithColors(RecruitInfo *recruitInfo, Entity *entity);
bool IsJoiningAllowed(int32_t dungeonId, const EntityInfo *info);
bool RefusesToJoin(const EntityInfo *info);
bool CanJoin(int32_t species, const EntityInfo *info);
bool IsStoryReadyToJoin(int32_t species);
int32_t GetJoinRate(int32_t species, const EntityInfo *info);

// Between a Pokémon on the floor and its entry in the team
void FinishTeamMember(Entity *entity, const DungeonMon *member);
void ResetChangedPokemon(bool onTeam, Entity *entity, const void *spawnInfo, void *position);
void CopyShininessToTeam(const EntityInfo *info, DungeonMon *member);

#endif // SHINY_H
