// Lets a team of any body size into a dungeon. The game gives the team six sprite slots of
// 16 tiles, one per star of body size, followed by sixteen slots for wild Pokémon. A larger
// team borrows slots from the top of the wild ones and marks them as taken. Wild Pokémon
// take the lowest free slots and do not spawn when none are left, so no two Pokémon ever
// share sprite memory.

#include <stdbool.h>

#include "team_sprites.h"
#include "top_screen_team.h"

#define TEAM_SLOTS 6
#define WILD_SLOTS 16
#define TILES_PER_SLOT 16
#define TEAM_FIRST_TILE 0x40
#define WILD_FIRST_TILE (TEAM_FIRST_TILE + TEAM_SLOTS * TILES_PER_SLOT)

// The game marks a member's slots as the team table plus its slot number. The wild table
// starts 8 bytes after the team table, so a borrowed slot is numbered 8 plus its wild slot.
#define FIRST_BORROWED_SLOT 8

extern uint8_t gTeamSpriteSlots[TEAM_SLOTS];
extern uint8_t gWildSpriteSlots[WILD_SLOTS];

int32_t GetBodySize(int32_t species);
int32_t ChooseMonsterAnimation(Entity *entity);
// Restarting an animation loads the sprite's tiles into its slots.
void StartMonsterAnimation(Entity *entity, int32_t animation);

static bool AreFree(const uint8_t *slots, int32_t first, int32_t count)
{
    int32_t index;

    for (index = first; index < first + count; index++) {
        if (slots[index] != 0) {
            return false;
        }
    }
    return true;
}

int32_t FindTeamSpriteSlots(int32_t size)
{
    int32_t first;

    for (first = 0; first + size <= TEAM_SLOTS; first++) {
        if (AreFree(gTeamSpriteSlots, first, size)) {
            return first;
        }
    }
    // Wild Pokémon reach the top slots last.
    for (first = WILD_SLOTS - size; first >= 0; first--) {
        if (AreFree(gWildSpriteSlots, first, size)) {
            return FIRST_BORROWED_SLOT + first;
        }
    }
    return -1;
}

static void MarkWildSlots(int32_t first, int32_t count, uint8_t value)
{
    int32_t slot;

    for (slot = first; slot < first + count; slot++) {
        gWildSpriteSlots[slot] = value;
    }
}

int32_t FindRecruitSpriteSlots(int32_t size, const EntityInfo *recruit)
{
    bool ownsWildSlots = recruit->isNotTeamMember
        && recruit->spriteSlot + recruit->spriteSlotCount <= WILD_SLOTS;
    int32_t slot;

    if (ownsWildSlots) {
        MarkWildSlots(recruit->spriteSlot, recruit->spriteSlotCount, 0);
    }
    slot = FindTeamSpriteSlots(size);
    if (ownsWildSlots) {
        MarkWildSlots(recruit->spriteSlot, recruit->spriteSlotCount, 1);
    }
    return slot;
}

uint16_t GetTeamSpriteTile(int32_t slot)
{
    if (slot < FIRST_BORROWED_SLOT) {
        return TEAM_FIRST_TILE + slot * TILES_PER_SLOT;
    }
    return WILD_FIRST_TILE + (slot - FIRST_BORROWED_SLOT) * TILES_PER_SLOT;
}

static uint8_t *GetSlotMark(int32_t slot)
{
    return slot < FIRST_BORROWED_SLOT ? &gTeamSpriteSlots[slot] : &gWildSpriteSlots[slot - FIRST_BORROWED_SLOT];
}

static void MarkSlots(int32_t first, int32_t count, uint8_t value)
{
    int32_t slot;

    for (slot = first; slot < first + count; slot++) {
        *GetSlotMark(slot) = value;
    }
}

// The slots follow from the sprite's first tile, because restoring a quicksave copies a saved
// slot number over the one the member was given.
void FreeTeamSpriteSlots(const Entity *entity)
{
    uint16_t tile = entity->spriteTile;
    int32_t count = entity->info->spriteSlotCount;
    int32_t first;

    if (tile < TEAM_FIRST_TILE || (tile - TEAM_FIRST_TILE) % TILES_PER_SLOT != 0) {
        return;
    }
    if (tile < WILD_FIRST_TILE) {
        first = (tile - TEAM_FIRST_TILE) / TILES_PER_SLOT;
        if (first + count > TEAM_SLOTS) {
            return;
        }
    } else {
        first = (tile - WILD_FIRST_TILE) / TILES_PER_SLOT;
        if (first + count > WILD_SLOTS) {
            return;
        }
        first += FIRST_BORROWED_SLOT;
    }
    MarkSlots(first, count, 0);
}

static void CopySlotTables(uint8_t *teamTo, uint8_t *wildTo, const uint8_t *teamFrom, const uint8_t *wildFrom)
{
    int32_t index;

    for (index = 0; index < TEAM_SLOTS; index++) {
        teamTo[index] = teamFrom[index];
    }
    for (index = 0; index < WILD_SLOTS; index++) {
        wildTo[index] = wildFrom[index];
    }
}

void PackTeamSprites(void)
{
    uint8_t savedTeamSlots[TEAM_SLOTS];
    uint8_t savedWildSlots[WILD_SLOTS];
    int32_t newSlots[MAX_TEAM_MEMBERS];
    int32_t member;

    CopySlotTables(savedTeamSlots, savedWildSlots, gTeamSpriteSlots, gWildSpriteSlots);
    for (member = 0; member < MAX_TEAM_MEMBERS; member++) {
        if (EntityIsValid(gDungeon->teamPokemon[member])) {
            FreeTeamSpriteSlots(gDungeon->teamPokemon[member]);
        }
    }
    // Only team members hold team slots.
    MarkSlots(0, TEAM_SLOTS, 0);

    for (member = 0; member < MAX_TEAM_MEMBERS; member++) {
        Entity *entity = gDungeon->teamPokemon[member];
        int32_t size;

        if (!EntityIsValid(entity)) {
            continue;
        }
        size = GetBodySize(entity->info->apparentId);
        newSlots[member] = FindTeamSpriteSlots(size);
        // Wild Pokémon between borrowed slots can leave no room for the new order.
        if (newSlots[member] < 0) {
            CopySlotTables(gTeamSpriteSlots, gWildSpriteSlots, savedTeamSlots, savedWildSlots);
            DrawTopScreenTeam();
            return;
        }
        MarkSlots(newSlots[member], size, 1);
    }

    for (member = 0; member < MAX_TEAM_MEMBERS; member++) {
        Entity *entity = gDungeon->teamPokemon[member];

        if (!EntityIsValid(entity)) {
            continue;
        }
        entity->spriteTile = GetTeamSpriteTile(newSlots[member]);
        entity->info->spriteSlot = newSlots[member];
        entity->info->spriteSlotCount = GetBodySize(entity->info->apparentId);
        StartMonsterAnimation(entity, ChooseMonsterAnimation(entity));
    }
    DrawTopScreenTeam();
}
