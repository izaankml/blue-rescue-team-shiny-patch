// Manual team control. The behavior follows Cipnit's Complete Team Control for
// Explorers of Sky: each member becomes the leader while the player picks its
// action, and the first member is the leader again while that action runs.

#include "auto_pilot.h"
#include "dungeon_menu.h"
#include "move_shortcuts.h"
#include "settings.h"
#include "team_control.h"
#include "top_screen_team.h"

// Where a guest is recorded as having joined the team.
#define JOINED_FROM_TEAM_BASE 71
#define JOINED_AS_CLIENT 74

// Entries of the Team submenu
#define TEAM_ACTION_TACTICS 26
#define TEAM_ACTION_FAREWELL 52
#define TEAM_ACTION_CHANGE_LEADER 59

#define QUICKSAVE_REFUSED 1

// The member whose usual role is leader, set during the turns of the others.
static Entity *sFirstMember = NULL;
static Entity *sControlledAlly = NULL;
// Team slots whose latest step was chosen by the player.
static uint32_t sChosenSteps = 0;

static void PassLeadership(Entity *from, Entity *to)
{
    from->info->isTeamLeader = false;
    to->info->isTeamLeader = true;
    gLeaderPointer = to;
}

// Returns the ally that was leading, for ResumeAllyLeadership.
static Entity *LetFirstMemberLead(void)
{
    Entity *ally = gLeaderPointer;

    if (sFirstMember == NULL || ally == sFirstMember) {
        return NULL;
    }
    PassLeadership(ally, sFirstMember);
    return ally;
}

static void ResumeAllyLeadership(Entity *ally)
{
    if (ally != NULL && EntityIsValid(ally) && EntityIsValid(sFirstMember)) {
        PassLeadership(sFirstMember, ally);
    }
}

// A round belongs to every Pokémon of normal speed or only to faster ones. Any
// action other than a step takes away the faster rounds until the next normal one.
static bool HasTurnNow(Entity *entity)
{
    return gSpeedTurns[CalcSpeedStage(entity)][gDungeon->fractionalTurn] != 0 && !entity->info->attacking;
}

// Uses up a pending skipped turn. Returns whether there was one.
static bool TakeSkippedTurn(Entity *entity)
{
    if (!(entity->info->flags & MOVEMENT_FLAG_SKIP_NEXT_TURN)) {
        return false;
    }
    entity->info->flags &= ~MOVEMENT_FLAG_SKIP_NEXT_TURN;
    return true;
}

static bool IsGuest(const EntityInfo *info)
{
    return info->joinedAt == JOINED_AS_CLIENT || info->joinedAt == JOINED_FROM_TEAM_BASE;
}

static uint32_t GetTeamSlotBit(const Entity *entity)
{
    for (int32_t slot = 0; slot < MAX_TEAM_MEMBERS; slot++) {
        if (gDungeon->teamPokemon[slot] == entity) {
            return 1 << slot;
        }
    }
    return 0;
}

// Auto-pilot moves the leader only, so the other members act by themselves while it is on.
bool IsTeamControlManual(void)
{
    return gSettings.teamControlManual && !IsAutoPilotOn();
}

bool IsFirstMemberWaiting(void)
{
    return sFirstMember != NULL;
}

bool HasPlayerTurn(const EntityInfo *info)
{
    return sControlledAlly != NULL ? info == sControlledAlly->info : info->isTeamLeader;
}

// START toggles with the DS buttons. With the GBA buttons START turns in place, so L+START toggles.
void UpdateTeamControlToggle(void)
{
    if (IsFirstMemberWaiting() || !(gRealInputs.pressed & BUTTON_START)) {
        return;
    }
    if (!gGameOptionsRef->controlsDS && !(gRealInputs.held & BUTTON_L)) {
        return;
    }
    gSettings.teamControlManual = !gSettings.teamControlManual;
    InvalidateTopScreenTeam();
    DrawTopScreenTeam();
    LogMessageWithPopupCheckUser(
        GetLeader(),
        gSettings.teamControlManual ? "Control mode set to #C6manual#R." : "Control mode set to #C6automatic#R."
    );
}

bool RunFirstMemberTurn(bool resuming)
{
    Entity *leader = GetLeader();

    if (IsTeamControlManual() && leader != NULL && HasTurnNow(leader) && TakeSkippedTurn(leader)) {
        return false;
    }
    return RunLeaderTurn(resuming);
}

void ForgetTappedDestination(void)
{
    gDungeon->tappedPosX = -1;
    gDungeon->tappedPosY = -1;
}

static void RunControlledTurn(Entity *ally)
{
    // A tapped destination belongs to the member that was being controlled.
    ForgetTappedDestination();
    // An ally joins a dash only if it already faces the way the dash goes.
    if (gDungeon->isDashing && ally->info->action.direction != sFirstMember->info->action.direction) {
        StopDashing();
    }

    sControlledAlly = ally;
    PassLeadership(sFirstMember, ally);
    InvalidateTopScreenTeam();
    TryPointCameraToMonster(ally, false);
    RunLeaderTurn(false);
    LetFirstMemberLead();
    sControlledAlly = NULL;

    ForgetTappedDestination();
    InvalidateTopScreenTeam();
}

void RunTeamTurns(void)
{
    sChosenSteps = 0;
    if (!IsTeamControlManual()) {
        RunAllyTurns();
        return;
    }

    sFirstMember = GetLeader();
    for (int32_t slot = 0; slot < MAX_TEAM_MEMBERS; slot++) {
        Entity *ally = gDungeon->teamPokemon[slot];

        // Play out the previous member's step while the first member still leads.
        DisplayActions(NULL);
        if (IsFloorOver()) {
            break;
        }
        if (ally == sFirstMember || !EntityIsValid(ally) || !HasTurnNow(ally)) {
            continue;
        }
        if (TakeSkippedTurn(ally)) {
            continue;
        }
        RunControlledTurn(ally);
    }
    sFirstMember = NULL;
}

void ApplyTurnStartEffects(Entity *entity)
{
    Entity *ally = LetFirstMemberLead();

    TickStatusAndHealthRegen(entity);
    ResumeAllyLeadership(ally);
}

// The member whose speed goes up repeats its turn. The game also starts a round for
// the fastest Pokémon, which in Manual would give the members before it extra turns.
void RestartRoundsAfterSpeedBoost(void)
{
    if (!IsTeamControlManual()) {
        gDungeon->fractionalTurn = 0;
    }
}

// An ally that faints at the start of its turn leaves the first member leading.
bool IsTurnOver(void)
{
    return IsFloorOver() || (sControlledAlly != NULL && gLeaderPointer == sFirstMember);
}

bool ExecuteControlledAction(Entity *entity)
{
    uint32_t slotBit = GetTeamSlotBit(entity);
    Entity *ally = LetFirstMemberLead();
    bool actAgain;

    if (entity == sControlledAlly && entity->info->action.id == ACTION_WALK) {
        sChosenSteps |= slotBit;
    }
    else {
        sChosenSteps &= ~slotBit;
    }
    // The next member's turn can start before the B of a dash is released.
    if (IsTeamControlManual() && entity->info->action.id == ACTION_WALK) {
        IgnoreReleaseOfDashB();
    }
    FinishAutoPilotChoice();
    actAgain = ExecuteEntityDungeonAction(entity);
    ResumeAllyLeadership(ally);
    return actAgain;
}

bool KeepsFacing(const Entity *entity)
{
    return entity->info->isTeamLeader || (IsTeamControlManual() && !entity->info->isNotTeamMember);
}

void FaceTargetAfterWaiting(Entity *entity, int32_t direction)
{
    if (!KeepsFacing(entity)) {
        TurnEntity(entity, direction);
    }
}

// Hidden traps catch an ally on a step the player chose, as they do the leader.
bool IsTrapActiveFor(const Entity *trap, const Entity *entity)
{
    return trap->isVisible || ((sChosenSteps & GetTeamSlotBit(entity)) && !IsGuest(entity->info));
}

// Whether a Pokémon still gets its next turn after an item was given to it or taken from it.
bool KeepsNextTurn(const Entity *actor, const Entity *recipient)
{
    return IsTeamControlManual() ? actor == recipient : recipient->info->isTeamLeader;
}

bool ChoosesOwnDirection(const Entity *entity)
{
    return entity->info->isTeamLeader || entity == sControlledAlly;
}

// The camera centers on every member that acts or is attacked in Manual, even one already in view.
bool IsInViewWithoutCamera(Entity *entity)
{
    return !IsTeamControlManual() && ShouldDisplayEntity(entity);
}

void SetGuestMovesUnusable(int32_t action)
{
    if (!IsTeamControlManual()) {
        SetActionUnusableInDungeonSubMenu(action);
    }
}

void FinishTeamSubMenu(void)
{
    if (IsTeamControlManual()) {
        SetActionUnusableInDungeonSubMenu(TEAM_ACTION_FAREWELL);
        SetActionUnusableInDungeonSubMenu(TEAM_ACTION_CHANGE_LEADER);
        SetActionUnusableInDungeonSubMenu(TEAM_ACTION_TACTICS);
    }
    SortDungeonSubMenu();
}

// A quicksave made during an ally's turn would resume with the wrong leader.
int32_t AskToQuickSaveOnFirstTurn(void)
{
    if (IsFirstMemberWaiting()) {
        DisplayDungeonMessage(NULL, "You can quicksave only on the turn\nof the first team member.", true);
        return QUICKSAVE_REFUSED;
    }
    return AskToQuickSave();
}
