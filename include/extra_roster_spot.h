#ifndef EXTRA_ROSTER_SPOT_H
#define EXTRA_ROSTER_SPOT_H

#include <stdint.h>

// The bytes the extra spot's record takes in the save: a magic number, its flags, its Exp All
// bank, and the Pokémon in the game's save format.
#define EXTRA_SPOT_SAVE_SIZE 47

void SaveExtraSpot(uint8_t *destination);
void RestoreExtraSpot(uint8_t *source);

#endif // EXTRA_ROSTER_SPOT_H
