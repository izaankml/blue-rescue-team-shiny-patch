// Munchlax, which the original game gives no way to meet, appears in any dungeon as in
// Red's base patch: 1 in 2048 wild Pokémon, at level 1. The game gives level 1 to a
// species that is not on the floor's list, so only the choice of species changes.

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#include "friend_area.h"
#include "monster_data.h"

#define MONSTER_WAILMER 345
#define MONSTER_MUNCHLAX 420
#define FLOOR_SPAWN_GROUP 0 // The other group fills Monster Houses

int32_t DungeonRandInt(int32_t limit);
void LoadPokemonSprite(int32_t species, bool ignoreDeoxys);
const void *GetSpriteData(int32_t species);
void LoadMonsterParameters(void);

// Sets a species' Friend Area. The table is in video memory, which takes no single-byte
// writes, so the halfword that holds the area is written whole.
static void SetFriendArea(int32_t species, uint8_t area)
{
    uintptr_t address = (uintptr_t)&gMonsterData[species].friendArea;
    volatile uint16_t *halfword = (volatile uint16_t *)(address & ~(uintptr_t)1);

    *halfword = address & 1 ? (*halfword & 0x00FF) | (area << 8) : (*halfword & 0xFF00) | area;
}

// The game's table gives Munchlax placeholder stats. As in Red's base patch, it has Wailmer's,
// and LevelUpSpeciesHook makes it grow like Wailmer.
static void SetBaseStats(int32_t species, int32_t source)
{
    MonsterData *target = (MonsterData *)&gMonsterData[species];
    const MonsterData *from = &gMonsterData[source];

    target->baseHP = from->baseHP;
    for (int32_t stat = 0; stat < 2; stat++) {
        target->baseAtkSpAtk[stat] = from->baseAtkSpAtk[stat];
        target->baseDefSpDef[stat] = from->baseDefSpDef[stat];
    }
}

// As in Red's base patch, Munchlax lives in Frigid Cavern. The game's table gives it no
// Friend Area, so no roster spot would take it as a recruit or as a starter.
void LoadMonsterParametersWithMunchlax(void)
{
    LoadMonsterParameters();
    SetFriendArea(MONSTER_MUNCHLAX, FRIEND_AREA_FRIGID_CAVERN);
    SetBaseStats(MONSTER_MUNCHLAX, MONSTER_WAILMER);
}

// 1 in this many. Kept in memory so the checks can raise the chance.
uint16_t gMunchlaxSpawnOdds = 2048;

// Gives Munchlax, or 0 to let the game pick from the floor's list.
int32_t RollMunchlax(int32_t group)
{
    if (group != FLOOR_SPAWN_GROUP || DungeonRandInt(gMunchlaxSpawnOdds) != 0) {
        return 0;
    }
    LoadPokemonSprite(MONSTER_MUNCHLAX, false);
    return GetSpriteData(MONSTER_MUNCHLAX) != NULL ? MONSTER_MUNCHLAX : 0;
}
