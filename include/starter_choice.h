#ifndef STARTER_CHOICE_H
#define STARTER_CHOICE_H

#include <stdint.h>

#define STARTER_MENU_OPEN -1
#define STARTER_MENU_BACK -2

void ResetStarterChoice(void);

// Lists every Pokémon that can be the hero, or the partner once a hero is given.
void OpenStarterMenu(int32_t hero);
// Returns the chosen species, STARTER_MENU_OPEN while the player is choosing, or STARTER_MENU_BACK.
int32_t UpdateStarterMenu(void);
void CloseStarterMenu(void);

// Makes the species the hero and goes on to the quiz's reveal of the hero.
void StartWithHero(int32_t species);

void ShowStarterPortraitIfAny(void);

// After the reveal: asks whether to keep the hero that the quiz chose, and lists every Pokémon if not.
void AwaitHeroConfirmation(void);

// The quiz's partner menu, replaced by the full list when the hero was picked from it.
void OpenPartnerMenuOrList(int32_t hero);
uint32_t HandlePartnerMenuOrList(void);
void ClosePartnerMenuOrList(void);

#endif // STARTER_CHOICE_H
