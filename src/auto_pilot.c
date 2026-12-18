// Auto-pilot, as in the Red patch: the leader explores rooms until it finds the stairs, attacks what stands
// beside it, and takes the stairs. R+A turns it on, and any other button or a touch turns it off.

#include "auto_pilot.h"
#include "dungeon_menu.h"
#include "menu.h"
#include "move_shortcuts.h"
#include "team_control.h"
#include "top_screen_team.h"

#define CONTROL_BUTTONS (BUTTON_A | BUTTON_B | BUTTON_X | BUTTON_Y | BUTTON_L | BUTTON_START | BUTTON_SELECT)
#define STOP_BUTTONS (CONTROL_BUTTONS | BUTTONS_DPAD)

#define HUNGRY_BELLY 1
#define NO_PATH 0xFF
#define NO_TARGET -1
// Longer than the game takes between two updates of a dialogue
#define DIALOGUE_FRAMES 4

typedef struct MapPosition
{
    uint8_t x;
    uint8_t y;
} MapPosition;

static const int8_t sStepOffsets[DIRECTION_COUNT][2] = {
    [DIRECTION_SOUTH] = {0, 1},
    [DIRECTION_SOUTHEAST] = {1, 1},
    [DIRECTION_EAST] = {1, 0},
    [DIRECTION_NORTHEAST] = {1, -1},
    [DIRECTION_NORTH] = {0, -1},
    [DIRECTION_NORTHWEST] = {-1, -1},
    [DIRECTION_WEST] = {-1, 0},
    [DIRECTION_SOUTHWEST] = {-1, 1},
};

// Straight steps first, so that a path turns diagonal only where that is shorter.
static const uint8_t sStepOrder[DIRECTION_COUNT] = {
    DIRECTION_SOUTH, DIRECTION_EAST, DIRECTION_NORTH, DIRECTION_WEST,
    DIRECTION_SOUTHEAST, DIRECTION_NORTHEAST, DIRECTION_NORTHWEST, DIRECTION_SOUTHWEST,
};

static bool sIsOn = false;
static volatile bool sStopRequested = false;
// Set until the button or the touch that turned auto-pilot off is released, so that it does nothing else.
static bool sIsAwaitingRelease = false;
// Counts down to zero once a dialogue has closed.
static volatile uint8_t sDialogueFrames = 0;

static uint8_t sFloor = 0;
// Whether auto-pilot has taken this floor's stairs. Meteor Cave keeps them closed until Deoxys is beaten.
static bool sHasTriedStairs = false;
static uint32_t sEnteredRooms = 0;
static int32_t sTargetX = NO_TARGET;
static int32_t sTargetY = NO_TARGET;

// The step handed to the game, until an action comes of it.
static bool sIsStepPending = false;
static int32_t sPendingStep = 0;
// Steps the game refused this turn, one bit per direction.
static uint32_t sRefusedSteps = 0;

// For each tile that can be reached, the first step of the shortest way there.
static uint8_t sFirstSteps[MAP_HEIGHT][MAP_WIDTH];
static MapPosition sReached[MAP_HEIGHT * MAP_WIDTH];

// The buttons as last read, before the game takes them over into gRealInputs once per frame.
extern volatile Inputs gLatestInputs;

int32_t DungeonRandInt(int32_t maxExclusive);
bool CannotAttack(Entity *entity, bool skipSleep);
bool CanAttackInDirection(Entity *entity, int32_t direction);
bool ContinueDash(void);
int32_t UpdateMenuDialogue(int32_t *choice); // Zero once the dialogue is over
void ShowDungeonStairsMenu(Entity *leader);
void UnpressButtons(void);

bool IsAutoPilotOn(void)
{
    return sIsOn;
}

void ForgetAutoPilot(void)
{
    sIsOn = false;
}

static void ForgetFloor(void)
{
    sFloor = gDungeon->floor;
    sHasTriedStairs = false;
    sEnteredRooms = 0;
    sTargetX = NO_TARGET;
}

static void SetAutoPilot(Entity *leader, bool isOn, const char *message)
{
    sIsOn = isOn;
    sStopRequested = false;
    sIsStepPending = false;
    sRefusedSteps = 0;
    ForgetTappedDestination();
    UnpressButtons();
    // In Manual, the panels show whose turn it is only while the player chooses.
    InvalidateTopScreenTeam();
    DrawTopScreenTeam();
    LogMessageWithPopupCheckUser(leader, message);
}

static bool IsScreenTouched(void)
{
    Position touch;

    GetTouchPosition(&touch);
    return touch.x != TOUCH_POSITION_NONE;
}

int32_t UpdateDungeonDialogue(int32_t *choice)
{
    sDialogueFrames = DIALOGUE_FRAMES;
    return UpdateMenuDialogue(choice);
}

void WatchForAutoPilotStop(void)
{
    // Buttons that answer a dialogue do not count.
    if (sDialogueFrames != 0) {
        sDialogueFrames--;
        return;
    }
    if (sIsOn && ((gLatestInputs.pressed & STOP_BUTTONS) || IsScreenTouched())) {
        sStopRequested = true;
    }
}

static int32_t WaitForRelease(void)
{
    if (!(gRealInputs.held & CONTROL_BUTTONS) && !IsScreenTouched()) {
        sIsAwaitingRelease = false;
    }
    return SHORTCUT_WAIT;
}

void FinishAutoPilotChoice(void)
{
    sIsStepPending = false;
    sRefusedSteps = 0;
    if (sIsOn) {
        ForgetTappedDestination();
    }
}

static bool IsTurnOnPressed(void)
{
    uint16_t both = BUTTON_R | BUTTON_A;

    return (gRealInputs.held & both) == both && (gRealInputs.pressed & both)
        && !(gRealInputs.held & (BUTTON_B | BUTTON_L)) && !gDungeon->isTurningInPlace;
}

static bool IsHungry(const Entity *leader)
{
    return FixedPointToInt(leader->info->belly) <= HUNGRY_BELLY;
}

static bool IsEnemy(const Entity *entity)
{
    return entity->type == ENTITY_TYPE_MONSTER && entity->info->isNotTeamMember
        && entity->info->shopkeeperMode == SHOPKEEPER_MODE_NONE && entity->info->behavior != BEHAVIOR_RESCUE_TARGET;
}

// Shopkeepers and Pokémon that wait for a rescue stay where they are.
static bool IsObstacle(const Entity *entity)
{
    return entity->type == ENTITY_TYPE_MONSTER && entity->info->isNotTeamMember && !IsEnemy(entity);
}

static int32_t FindEnemyBeside(Entity *leader)
{
    if (CannotAttack(leader, false)) {
        return -1;
    }
    for (int32_t direction = 0; direction < DIRECTION_COUNT; direction++) {
        const int8_t *offset = sStepOffsets[direction];
        const Entity *other = GetTile(leader->posX + offset[0], leader->posY + offset[1])->monster;

        if (other != NULL && IsEnemy(other) && CanAttackInDirection(leader, direction)) {
            return direction;
        }
    }
    return -1;
}

// Whether the leader has to wait for a status to pass.
static bool HasToWait(const EntityInfo *info)
{
    return info->burnStatus == STATUS_PARALYSIS || info->cringeStatus == STATUS_CRINGE
        || info->cringeStatus == STATUS_COWERING || info->cringeStatus == STATUS_CONFUSED;
}

static bool IsFirstStepOpen(const Tile *tile, int32_t direction)
{
    return !(sRefusedSteps & (1 << direction)) && (tile->monster == NULL || !IsEnemy(tile->monster));
}

// Fills sFirstSteps from the leader outward. Returns how many tiles can be reached.
static int32_t FindPaths(const Entity *leader)
{
    int32_t reachedCount = 1;

    for (int32_t y = 0; y < MAP_HEIGHT; y++) {
        for (int32_t x = 0; x < MAP_WIDTH; x++) {
            sFirstSteps[y][x] = NO_PATH;
        }
    }
    sReached[0] = (MapPosition){leader->posX, leader->posY};
    sFirstSteps[leader->posY][leader->posX] = DIRECTION_COUNT;

    for (int32_t index = 0; index < reachedCount; index++) {
        MapPosition from = sReached[index];
        uint32_t walkable = GetTile(from.x, from.y)->walkableDirections[0];

        for (int32_t step = 0; step < DIRECTION_COUNT; step++) {
            int32_t direction = sStepOrder[step];
            int32_t x = from.x + sStepOffsets[direction][0];
            int32_t y = from.y + sStepOffsets[direction][1];
            const Tile *tile;

            if (!(walkable & (1 << direction)) || x < 0 || y < 0 || x >= MAP_WIDTH || y >= MAP_HEIGHT) {
                continue;
            }
            tile = GetTile(x, y);
            if (sFirstSteps[y][x] != NO_PATH || (tile->terrainFlags & TERRAIN_IMPASSABLE_WALL)
                || (tile->monster != NULL && IsObstacle(tile->monster))
                || (index == 0 && !IsFirstStepOpen(tile, direction))) {
                continue;
            }
            sFirstSteps[y][x] = index == 0 ? direction : sFirstSteps[from.y][from.x];
            sReached[reachedCount++] = (MapPosition){x, y};
        }
    }
    return reachedCount;
}

static bool IsUnexplored(const Tile *tile)
{
    return tile->room < MAX_ROOMS && !(sEnteredRooms & (1u << tile->room)) && !(tile->visibility & VISIBILITY_REVEALED);
}

static void SetTarget(MapPosition position)
{
    sTargetX = position.x;
    sTargetY = position.y;
}

// Stairs in the same room come first, then a tile in a room not seen yet, and then stairs anywhere.
static bool ChooseTarget(const Entity *leader, int32_t reachedCount)
{
    int32_t room = GetTile(leader->posX, leader->posY)->room;
    int32_t stairsIndex = -1;
    int32_t unexploredCount = 0;

    if (room < MAX_ROOMS) {
        sEnteredRooms |= 1u << room;
    }
    for (int32_t index = 0; index < reachedCount; index++) {
        const Tile *tile = GetTile(sReached[index].x, sReached[index].y);

        if (tile->terrainFlags & TERRAIN_STAIRS) {
            stairsIndex = index;
            if (index == 0 || (room < MAX_ROOMS && tile->room == room)) {
                SetTarget(sReached[index]);
                return true;
            }
        }
        unexploredCount += IsUnexplored(tile);
    }
    // Keeping the target until its room is reached avoids turning back halfway.
    if (sTargetX != NO_TARGET && sFirstSteps[sTargetY][sTargetX] != NO_PATH && IsUnexplored(GetTile(sTargetX, sTargetY))) {
        return true;
    }
    if (unexploredCount != 0) {
        int32_t choice = DungeonRandInt(unexploredCount);

        for (int32_t index = 0; index < reachedCount; index++) {
            if (IsUnexplored(GetTile(sReached[index].x, sReached[index].y)) && choice-- == 0) {
                SetTarget(sReached[index]);
                return true;
            }
        }
    }
    if (stairsIndex >= 0) {
        SetTarget(sReached[stairsIndex]);
        return true;
    }
    return false;
}

static void TakeStairs(Entity *leader)
{
    ActionContainer *action = &leader->info->action;

    sHasTriedStairs = true;
    SetMonsterActionFields(action, ACTION_TAKE_STAIRS);
    for (int32_t axis = 0; axis < 2; axis++) {
        action->position[axis] = 0;
        action->secondPosition[axis] = 0;
    }
}

static int32_t PassTurn(void)
{
    SetLeaderActionToNothing(true);
    gDungeon->passesTurn = true;
    return SHORTCUT_USED;
}

// Sends the leader to the next tile as a tap there would, so the rest of the input loop applies the game's rules.
static int32_t TakeStep(const Entity *leader, int32_t direction)
{
    gDungeon->tappedPosX = leader->posX + sStepOffsets[direction][0];
    gDungeon->tappedPosY = leader->posY + sStepOffsets[direction][1];
    gDungeon->isDashing = true;
    sIsStepPending = true;
    sPendingStep = direction;
    return SHORTCUT_NONE;
}

static int32_t ChooseAction(Entity *leader)
{
    int32_t enemyDirection;
    int32_t firstStep;

    if (HasToWait(leader->info)) {
        return PassTurn();
    }
    enemyDirection = FindEnemyBeside(leader);
    if (enemyDirection >= 0) {
        SetMonsterActionFields(&leader->info->action, ACTION_ATTACK);
        leader->info->action.direction = enemyDirection;
        return SHORTCUT_USED;
    }

    if (gDungeon->floor != sFloor) {
        ForgetFloor();
    }
    if (!ChooseTarget(leader, FindPaths(leader))) {
        SetAutoPilot(leader, false, "Auto-pilot stopped: no way to go on.");
        return SHORTCUT_WAIT;
    }
    firstStep = sFirstSteps[sTargetY][sTargetX];
    if (firstStep == DIRECTION_COUNT) {
        if (sHasTriedStairs) {
            SetAutoPilot(leader, false, "Auto-pilot stopped: the stairs are closed.");
            return SHORTCUT_WAIT;
        }
        TakeStairs(leader);
        return SHORTCUT_USED;
    }
    return TakeStep(leader, firstStep);
}

int32_t UpdateAutoPilot(Entity *leader)
{
    if (sIsAwaitingRelease) {
        return WaitForRelease();
    }
    if (!sIsOn) {
        if (!IsTurnOnPressed() || !leader->info->isTeamLeader || IsFirstMemberWaiting()) {
            return SHORTCUT_NONE;
        }
        ForgetFloor();
        SetAutoPilot(leader, true, "Auto-pilot is #C6on#R.");
        return SHORTCUT_WAIT;
    }
    if (sStopRequested) {
        SetAutoPilot(leader, false, "Auto-pilot is #C6off#R.");
        sIsAwaitingRelease = true;
        return SHORTCUT_WAIT;
    }
    // The game takes only diagonal steps while R is held.
    if (gRealInputs.held & BUTTON_R) {
        return SHORTCUT_WAIT;
    }
    if (IsHungry(leader)) {
        SetAutoPilot(leader, false, "Auto-pilot stopped: the leader is hungry.");
        return SHORTCUT_WAIT;
    }
    if (sIsStepPending) {
        sRefusedSteps |= 1 << sPendingStep;
        sIsStepPending = false;
    }
    return ChooseAction(leader);
}

// Each step is a new choice, so a dash never carries on by itself.
bool KeepsDashing(void)
{
    return !sIsOn && ContinueDash();
}

void AskOrTakeStairs(Entity *leader)
{
    if (!sIsOn || sStopRequested) {
        ShowDungeonStairsMenu(leader);
        return;
    }
    if (gDungeon->floor != sFloor) {
        ForgetFloor();
    }
    // Stairs that stayed closed are left to ChooseAction, which turns auto-pilot off.
    if (!sHasTriedStairs) {
        TakeStairs(leader);
    }
}
