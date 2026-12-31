#ifndef FIGHT_BESIDE_ME_H
#define FIGHT_BESIDE_ME_H

#include "dungeon.h"

// The texts of the tactic, which the game's tables point to.
extern const char gFightBesideMeName[];
extern const char gFightBesideMeDescription[];

// Chooses where a Pokémon that acts on its own goes. With the tactic, foes near the leader come first,
// and the leader comes next.
bool ChooseTargetNearLeader(Entity *pokemon);

// The direction to walk in: the one given, or one that leads around foes that sleep nearby.
int32_t ChooseQuietDirection(Entity *pokemon, int32_t direction);

// Whether a Pokémon can walk around an obstacle this way, without waking a foe if it avoids that.
bool CanTurnQuietly(Entity *pokemon, int32_t direction, bool *pokemonInFront);

// In place of the game's tests for an attack, a move and a thrown item: with the tactic, foes that cannot act
// are no targets.
int32_t GetTreatmentForAttack(Entity *pokemon, Entity *target, bool seesThroughDisguise, bool checkPetrified);
bool IsMoveTargetEligible(int32_t range, Entity *user, Entity *target, Move *move, bool checkAllConditions);
int32_t GetTreatmentForThrow(Entity *pokemon, Entity *target, bool seesThroughDisguise, bool checkPetrified);

#endif // FIGHT_BESIDE_ME_H
