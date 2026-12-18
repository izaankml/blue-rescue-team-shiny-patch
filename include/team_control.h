#ifndef TEAM_CONTROL_H
#define TEAM_CONTROL_H

#include "dungeon.h"

// Whether the player chooses the actions of every member at the moment.
bool IsTeamControlManual(void);
// Ends a walk to a place the player tapped.
void ForgetTappedDestination(void);
// True while the other members take their turns in Manual.
bool IsFirstMemberWaiting(void);
// Whether the player is choosing, or has just chosen, this member's action.
bool HasPlayerTurn(const EntityInfo *info);

// Turns
void UpdateTeamControlToggle(void);
bool RunFirstMemberTurn(bool resuming);
void RunTeamTurns(void);
void ApplyTurnStartEffects(Entity *entity);
bool IsTurnOver(void);
void RestartRoundsAfterSpeedBoost(void);
bool ExecuteControlledAction(Entity *entity);

// Rules that depend on who is in control
bool KeepsFacing(const Entity *entity);
void FaceTargetAfterWaiting(Entity *entity, int32_t direction);
bool IsTrapActiveFor(const Entity *trap, const Entity *entity);
bool KeepsNextTurn(const Entity *actor, const Entity *recipient);
bool ChoosesOwnDirection(const Entity *entity);
bool IsInViewWithoutCamera(Entity *entity);

// Menus
void SetGuestMovesUnusable(int32_t action);
void FinishTeamSubMenu(void);
int32_t AskToQuickSaveOnFirstTurn(void);

#endif // TEAM_CONTROL_H
