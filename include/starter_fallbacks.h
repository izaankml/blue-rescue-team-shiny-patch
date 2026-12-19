#ifndef STARTER_FALLBACKS_H
#define STARTER_FALLBACKS_H

#include "town_sprite.h"

// Tells the hero, the partner, and the leader of the team in town from the other characters, which get 0.
uint8_t GetTeamPlace(int32_t character);
void StartTownAnimation(TownSprite *sprite, const SpriteAnimations *species, uint32_t animation, uint32_t direction,
                        uint32_t tile, uint32_t wait, bool repeats);
// Whether a character has the poses of sleeping and waking up in a scene. Takes its number in the list of characters.
bool HasWakingPoses(int32_t characterIndex);
// The pictures to draw a character in town from. They stay valid until the next call.
const SpritePart *const *GetTownPoses(const TownSprite *sprite);
void LoadDungeonTalk(char *text, int32_t species, int32_t mood, bool isPartner);

#endif // STARTER_FALLBACKS_H
