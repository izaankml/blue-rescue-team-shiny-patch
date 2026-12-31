// The tactic "Fight beside me": an ally stays with the leader, attacks foes near the leader, and leaves
// foes that cannot act alone. It takes the place of "All for one", which the original game never offers.

#include "fight_beside_me.h"

#define TACTIC_FIGHT_BESIDE_ME 4
#define LEADER_RANGE 3 // How close to the leader a foe has to be
#define SIGHT_THROUGH_WALLS 5 // How far Pokémon that cross walls notice others

#define SHOP_OWNER 1
#define BEHAVIOR_ORDINARY 0
#define TREATMENT_ENEMY 1
#define TREATMENT_IGNORE 2

#define ITEM_SNEAK_SCARF 24
#define ASLEEP_SINCE_ARRIVAL 0x7F // Turns of sleep of a foe that sleeps until someone comes near

// The area around a Pokémon that is searched for a way around sleeping foes
#define SEARCH_RADIUS 10
#define SEARCH_SIZE (SEARCH_RADIUS * 2 + 1)
#define SEARCH_QUEUE_SIZE 256 // A power of 2
#define MAX_SEARCH_STEPS 40
#define SLEEPER_RANGE 8
#define NOT_REACHED 0
#define WAKES_FOE 0xFF

#define FAR_AWAY 9999

enum Objective
{
    OBJECTIVE_CHASE = 1,
    OBJECTIVE_CHASE_REMEMBERED = 2,
    OBJECTIVE_RUN_AWAY = 5,
};

enum SleepStatus
{
    SLEEP_ASLEEP = 1,
    SLEEP_NIGHTMARE = 3,
    SLEEP_NAPPING = 5,
};

enum FrozenStatus
{
    FROZEN_SOLID = 1,
    FROZEN_PETRIFIED = 6,
};

const char gFightBesideMeName[] = "Fight beside me";
const char gFightBesideMeDescription[] =
    "The Pok\xe9" "mon will stay with the leader\nand attack foes near the leader.\n"
    "It will ignore foes that are asleep or\nunable to move.";

extern const TilePosition gDirectionSteps[DIRECTION_COUNT];
extern const int32_t gTurnOrder[DIRECTION_COUNT]; // Straight on, then ever further to both sides

bool ChooseTargetPosition(Entity *pokemon);
bool CanWalkInDirection(Entity *pokemon, int32_t direction, bool *pokemonInFront);
bool IsTargetEligible(int32_t range, Entity *user, Entity *target, Move *move, bool checkAllConditions);
int32_t GetTreatment(Entity *pokemon, Entity *target, bool seesThroughDisguise, bool checkPetrified);
bool IsTacticSet(Entity *pokemon, int32_t tactic);
bool ActsInBossFight(Entity *pokemon);
bool CanCrossWalls(Entity *pokemon);
bool CanTargetEntity(Entity *pokemon, Entity *target);
bool HasHeldItem(Entity *pokemon, int32_t itemId);
int32_t GetCrossableTerrain(int32_t species);

// Steps from the start of the search plus 1 for each tile, NOT_REACHED, or WAKES_FOE. The Pokémon is in the center.
static uint8_t sSteps[SEARCH_SIZE][SEARCH_SIZE];
static uint16_t sSearchQueue[SEARCH_QUEUE_SIZE];
static bool sWalksQuietly;

static int32_t Distance(int32_t fromX, int32_t fromY, int32_t toX, int32_t toY)
{
    int32_t distanceX = fromX < toX ? toX - fromX : fromX - toX;
    int32_t distanceY = fromY < toY ? toY - fromY : fromY - toY;

    return distanceX < distanceY ? distanceY : distanceX;
}

static int32_t DistanceBetween(const Entity *first, const Entity *second)
{
    return Distance(first->posX, first->posY, second->posX, second->posY);
}

// Sudowoodo that poses as a tree is asleep too. A foe that is already hurt is part of a fight.
static bool ShouldLeaveAlone(Entity *pokemon, Entity *target)
{
    const EntityInfo *info = target->info;

    if (!IsTacticSet(pokemon, TACTIC_FIGHT_BESIDE_ME) || !info->isNotTeamMember || info->hp < info->maxHp) {
        return false;
    }
    return info->sleepStatus == SLEEP_ASLEEP
        || info->sleepStatus == SLEEP_NIGHTMARE
        || info->sleepStatus == SLEEP_NAPPING
        || info->frozenStatus == FROZEN_SOLID
        || info->frozenStatus == FROZEN_PETRIFIED;
}

// Clients of missions and characters in a scene have a behavior of their own as well, but are no foes.
static bool IsBoss(Entity *pokemon, Entity *target)
{
    return ActsInBossFight(target) && GetTreatment(pokemon, target, false, true) == TREATMENT_ENEMY;
}

static bool IsFoeInReach(Entity *pokemon, Entity *target, bool crossesWalls)
{
    const EntityInfo *info = target->info;

    if ((info->behavior != BEHAVIOR_ORDINARY && !IsBoss(pokemon, target))
        || info->shopRole == SHOP_OWNER
        || info->frozenStatus == FROZEN_PETRIFIED
        || ShouldLeaveAlone(pokemon, target)
        || (gDungeon->hasDecoy && GetTreatment(pokemon, target, false, true) != TREATMENT_ENEMY)) {
        return false;
    }
    return (crossesWalls && DistanceBetween(pokemon, target) <= SIGHT_THROUGH_WALLS) || CanTargetEntity(pokemon, target);
}

// The foe closest to the leader. The Pokémon's own distance decides between foes that are equally close.
static Entity *FindFoeNearLeader(Entity *pokemon, const Entity *leader)
{
    Entity **candidates = gDungeon->hasDecoy ? gDungeon->allPokemon : gDungeon->wildPokemon;
    int32_t count = gDungeon->hasDecoy ? MAX_DUNGEON_POKEMON : MAX_WILD_POKEMON;
    bool crossesWalls = CanCrossWalls(pokemon);
    Entity *closest = NULL;
    int32_t shortestDistance = FAR_AWAY;

    for (int32_t index = 0; index < count; index++) {
        Entity *target = candidates[index];

        if (!EntityIsValid(target)) {
            continue;
        }
        int32_t leaderDistance = DistanceBetween(leader, target);
        int32_t distance = leaderDistance * DUNGEON_WIDTH + DistanceBetween(pokemon, target);

        if (leaderDistance <= LEADER_RANGE && distance < shortestDistance && IsFoeInReach(pokemon, target, crossesWalls)) {
            shortestDistance = distance;
            closest = target;
        }
    }
    return closest;
}

bool ChooseTargetNearLeader(Entity *pokemon)
{
    Target *target = &pokemon->info->target;
    Entity *leader = GetLeader();

    if (!IsTacticSet(pokemon, TACTIC_FIGHT_BESIDE_ME) || leader == NULL) {
        return ChooseTargetPosition(pokemon);
    }

    Entity *foe = FindFoeNearLeader(pokemon, leader);

    if (foe != NULL) {
        target->objective = OBJECTIVE_CHASE;
        target->position = (TilePosition) { foe->posX, foe->posY };
        target->entity = foe;
        target->spawnId = foe->spawnId;
        target->isEnemy = true;
        pokemon->info->wanders = false;
        return true;
    }
    // Follow the leader's trail in place of the trail of a foe that got away.
    if ((target->objective == OBJECTIVE_CHASE || target->objective == OBJECTIVE_CHASE_REMEMBERED) && target->entity != leader) {
        target->entity = leader;
        target->spawnId = leader->spawnId;
    }
    return ChooseTargetPosition(pokemon);
}

// Marks the tiles beside foes that would wake up. Returns false if there are none nearby.
static bool MarkSleepers(Entity *pokemon)
{
    Entity *leader = GetLeader();
    bool isAnyoneAsleep = false;

    if (HasHeldItem(pokemon, ITEM_SNEAK_SCARF)) {
        return false;
    }
    for (int32_t index = 0; index < MAX_WILD_POKEMON; index++) {
        Entity *foe = gDungeon->wildPokemon[index];

        if (!EntityIsValid(foe)
            || foe->info->sleepStatus != SLEEP_ASLEEP
            || foe->info->sleepTurns != ASLEEP_SINCE_ARRIVAL
            || DistanceBetween(pokemon, foe) > SLEEPER_RANGE) {
            continue;
        }
        // The leader wakes this one up in any case.
        if (leader != NULL && DistanceBetween(leader, foe) <= 1 && !HasHeldItem(leader, ITEM_SNEAK_SCARF)) {
            continue;
        }
        if (!isAnyoneAsleep) {
            for (int32_t tile = 0; tile < SEARCH_SIZE * SEARCH_SIZE; tile++) {
                sSteps[tile / SEARCH_SIZE][tile % SEARCH_SIZE] = NOT_REACHED;
            }
            isAnyoneAsleep = true;
        }

        int32_t foeColumn = foe->posX - pokemon->posX + SEARCH_RADIUS;
        int32_t foeRow = foe->posY - pokemon->posY + SEARCH_RADIUS;

        // SLEEPER_RANGE keeps these tiles inside the searched area.
        for (int32_t row = foeRow - 1; row <= foeRow + 1; row++) {
            for (int32_t column = foeColumn - 1; column <= foeColumn + 1; column++) {
                sSteps[row][column] = WAKES_FOE;
            }
        }
    }
    return isAnyoneAsleep;
}

// Counts the steps from a tile to the others in the searched area. Returns the tile it reaches that is closest
// to the goal, as a column and a row of that area.
static TilePosition CountSteps(Entity *pokemon, TilePosition start, TilePosition goal)
{
    int32_t left = pokemon->posX - SEARCH_RADIUS;
    int32_t top = pokemon->posY - SEARCH_RADIUS;
    int32_t terrain = GetCrossableTerrain(pokemon->info->id);
    uint32_t firstWaiting = 0;
    uint32_t afterLast = 0;
    int32_t shortestDistance = FAR_AWAY;
    TilePosition closest = start;

    sSteps[start.y][start.x] = 1;
    sSearchQueue[afterLast++] = start.y * SEARCH_SIZE + start.x;
    while (firstWaiting != afterLast) {
        int32_t tile = sSearchQueue[firstWaiting++ % SEARCH_QUEUE_SIZE];
        int32_t column = tile % SEARCH_SIZE;
        int32_t row = tile / SEARCH_SIZE;
        int32_t steps = sSteps[row][column];
        int32_t distance = Distance(column + left, row + top, goal.x, goal.y);

        if (distance < shortestDistance) {
            shortestDistance = distance;
            closest = (TilePosition) { column, row };
        }
        if (steps > MAX_SEARCH_STEPS) {
            continue;
        }
        for (int32_t direction = 0; direction < DIRECTION_COUNT; direction++) {
            int32_t fromColumn = column - gDirectionSteps[direction].x;
            int32_t fromRow = row - gDirectionSteps[direction].y;
            int32_t posX = fromColumn + left;
            int32_t posY = fromRow + top;

            if (fromColumn < 0 || fromRow < 0 || fromColumn >= SEARCH_SIZE || fromRow >= SEARCH_SIZE
                || posX < 0 || posY < 0 || posX >= DUNGEON_WIDTH || posY >= DUNGEON_HEIGHT
                || sSteps[fromRow][fromColumn] != NOT_REACHED
                || !(GetTile(posX, posY)->openDirections[terrain] & (1 << direction))) {
                continue;
            }
            if (afterLast - firstWaiting >= SEARCH_QUEUE_SIZE) {
                return closest;
            }
            sSteps[fromRow][fromColumn] = steps + 1;
            sSearchQueue[afterLast++ % SEARCH_QUEUE_SIZE] = fromRow * SEARCH_SIZE + fromColumn;
        }
    }
    return closest;
}

static uint8_t StepsAfterTurning(int32_t direction)
{
    TilePosition step = gDirectionSteps[direction];

    return sSteps[SEARCH_RADIUS + step.y][SEARCH_RADIUS + step.x];
}

// The first step of the shortest way to the target that wakes nobody, or -1 if there is nothing to walk around
// or no way around it.
static int32_t FindQuietDirection(Entity *pokemon, int32_t preferredDirection)
{
    const TilePosition center = { SEARCH_RADIUS, SEARCH_RADIUS };
    TilePosition target = pokemon->info->target.position;
    TilePosition goal;
    int32_t bestDirection = -1;
    int32_t fewestSteps = WAKES_FOE;

    if (!MarkSleepers(pokemon)) {
        return -1;
    }
    sSteps[center.y][center.x] = NOT_REACHED;
    if (Distance(pokemon->posX, pokemon->posY, target.x, target.y) <= SEARCH_RADIUS) {
        goal.x = target.x - pokemon->posX + SEARCH_RADIUS;
        goal.y = target.y - pokemon->posY + SEARCH_RADIUS;
        // The Pokémon stops beside a target that stands somewhere, so only an empty tile rules the way out.
        if (sSteps[goal.y][goal.x] == WAKES_FOE && GetTile(target.x, target.y)->monster == NULL) {
            return -1;
        }
    }
    else {
        goal = CountSteps(pokemon, center, target);
        for (int32_t tile = 0; tile < SEARCH_SIZE * SEARCH_SIZE; tile++) {
            uint8_t *steps = &sSteps[tile / SEARCH_SIZE][tile % SEARCH_SIZE];

            if (*steps != WAKES_FOE) {
                *steps = NOT_REACHED;
            }
        }
    }
    if (goal.x == center.x && goal.y == center.y) {
        return -1;
    }

    // From the goal back to the Pokémon, which gives the steps that are left from every tile around it.
    CountSteps(pokemon, goal, target);
    if (sSteps[center.y][center.x] == NOT_REACHED) {
        return -1;
    }
    for (int32_t turn = 0; turn < DIRECTION_COUNT; turn++) {
        int32_t direction = (preferredDirection + gTurnOrder[turn]) % DIRECTION_COUNT;
        int32_t steps;
        bool pokemonInFront;

        direction = (direction + DIRECTION_COUNT) % DIRECTION_COUNT;
        steps = StepsAfterTurning(direction);
        if (steps != NOT_REACHED && steps < fewestSteps
            && (CanWalkInDirection(pokemon, direction, &pokemonInFront) || pokemonInFront)) {
            fewestSteps = steps;
            bestDirection = direction;
        }
    }
    return bestDirection;
}

int32_t ChooseQuietDirection(Entity *pokemon, int32_t direction)
{
    int32_t quietDirection = -1;

    if (IsTacticSet(pokemon, TACTIC_FIGHT_BESIDE_ME) && pokemon->info->target.objective != OBJECTIVE_RUN_AWAY) {
        quietDirection = FindQuietDirection(pokemon, direction);
    }
    sWalksQuietly = quietDirection >= 0;
    return sWalksQuietly ? quietDirection : direction;
}

bool CanTurnQuietly(Entity *pokemon, int32_t direction, bool *pokemonInFront)
{
    bool canWalk = CanWalkInDirection(pokemon, direction, pokemonInFront);

    return canWalk && !(sWalksQuietly && StepsAfterTurning(direction) == WAKES_FOE);
}

int32_t GetTreatmentForAttack(Entity *pokemon, Entity *target, bool seesThroughDisguise, bool checkPetrified)
{
    if (ShouldLeaveAlone(pokemon, target)) {
        return TREATMENT_IGNORE;
    }
    return GetTreatment(pokemon, target, seesThroughDisguise, checkPetrified);
}

bool IsMoveTargetEligible(int32_t range, Entity *user, Entity *target, Move *move, bool checkAllConditions)
{
    return !ShouldLeaveAlone(user, target) && IsTargetEligible(range, user, target, move, checkAllConditions);
}

int32_t GetTreatmentForThrow(Entity *pokemon, Entity *target, bool seesThroughDisguise, bool checkPetrified)
{
    // A throw that the player ordered goes at any foe.
    if (pokemon->info->usesHeldItem) {
        return GetTreatment(pokemon, target, seesThroughDisguise, checkPetrified);
    }
    return GetTreatmentForAttack(pokemon, target, seesThroughDisguise, checkPetrified);
}
