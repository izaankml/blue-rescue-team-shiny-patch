#ifndef EXP_ALL_H
#define EXP_ALL_H

#include <stdbool.h>
#include <stdint.h>

#include "dungeon.h"
#include "roster.h"

// The largest bank a Pokémon can hold, so that each fits in 20 bits of the save.
#define EXP_ALL_BANK_MAX 0xFFFFF
// The bytes Exp All takes in the save: a header, the run's exp, and the banks of the original
// game's roster. The extra spot's bank is saved with its record.
#define EXP_ALL_SAVE_SIZE (4 + 1 + 4 + (ORIGINAL_ROSTER_SIZE * 5 + 1) / 2)

// Counts exp the leader earns on a run, also at level 100.
void CountLeaderExp(Entity *target, int32_t exp);
// Gives a member its bank as it enters a dungeon.
void GrantBankedExp(EntityInfo *info, const DungeonMon *member);
// Banks a share of the run for the Pokémon at home, then gathers the team as the game does.
void GatherTeamWithExpAll(bool succeeded);
// Adds a Pokémon to the roster with an empty bank.
Pokemon *AddToRoster(Pokemon *pokemon);
// Evolves a Pokémon in town. Its bank moves with it to its new place in the roster.
Pokemon *EvolveKeepingBank(Pokemon *pokemon, int16_t species);
// Empties the roster for a new game, with every bank.
void ClearRosterAndBanks(void);
// The bank of the Pokémon at a roster index, for the extra spot's record in the save.
uint32_t GetBankedExp(int32_t index);
void SetBankedExp(int32_t index, uint32_t amount);

void SaveExpAll(uint8_t *destination);
void RestoreExpAll(const uint8_t *source);

#endif // EXP_ALL_H
