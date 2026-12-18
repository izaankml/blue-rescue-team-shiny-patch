#ifndef MONSTER_DATA_H
#define MONSTER_DATA_H

#include <stddef.h>
#include <stdint.h>

// One species in the game's monster table, which the game keeps in video memory
typedef struct MonsterData
{
    const char *name;
    uint8_t unk4[12];
    uint16_t portraits; // One bit per expression. Only some species have any
    uint8_t unk12[4];
    uint8_t friendArea;
    uint8_t unk17[7];
    uint16_t baseHP;
    uint8_t unk20[4];
    uint16_t baseAtkSpAtk[2];
    uint16_t baseDefSpDef[2];
    uint8_t unk2C[0x1C];
} MonsterData;

_Static_assert(sizeof(MonsterData) == 72, "MonsterData");
_Static_assert(offsetof(MonsterData, friendArea) == 0x16, "MonsterData.friendArea");
_Static_assert(offsetof(MonsterData, baseHP) == 0x1E, "MonsterData.baseHP");
_Static_assert(offsetof(MonsterData, baseAtkSpAtk) == 0x24, "MonsterData.baseAtkSpAtk");
_Static_assert(offsetof(MonsterData, baseDefSpDef) == 0x28, "MonsterData.baseDefSpDef");

extern const MonsterData *gMonsterData;

#endif // MONSTER_DATA_H
