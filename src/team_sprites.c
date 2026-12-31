// Lets a team of any body size into a dungeon. The game gives the team six sprite slots of
// 16 tiles, one per star of body size. A member that finds no room there is drawn from spare
// sprite memory, so the sixteen slots for wild Pokémon always stay free for them.

#include <stdbool.h>

#include "full_team.h"
#include "spare_sprites.h"
#include "team_sprites.h"
#include "top_screen_team.h"

#define TEAM_SLOTS 6
#define TILES_PER_SLOT 16
#define TEAM_FIRST_TILE 0x40

// Members in spare memory are numbered from here, above both of the game's slot tables.
#define FIRST_SPARE_SLOT 32

extern uint8_t gTeamSpriteSlots[TEAM_SLOTS];

// The game marks a new member's slots by itself, also past the end of its table. Its two loops
// write here instead, and ClaimTeamSpriteSlots does the marking.
uint8_t gIgnoredSlotMarks[FIRST_SPARE_SLOT + SPARE_SPRITE_COUNT + 4];

int32_t GetBodySize(int32_t species);
int32_t ChooseMonsterAnimation(Entity *entity);
// Restarting an animation loads the sprite's tiles into its slots.
void StartMonsterAnimation(Entity *entity, int32_t animation);

static bool AreFree(int32_t first, int32_t count)
{
    int32_t slot;

    for (slot = first; slot < first + count; slot++) {
        if (gTeamSpriteSlots[slot] != 0) {
            return false;
        }
    }
    return true;
}

static void MarkSlots(int32_t first, int32_t count, uint8_t value)
{
    int32_t slot;

    for (slot = first; slot < first + count; slot++) {
        gTeamSpriteSlots[slot] = value;
    }
}

static int32_t FindSlots(int32_t size)
{
    int32_t first;

    for (first = 0; first + size <= TEAM_SLOTS; first++) {
        if (AreFree(first, size)) {
            return first;
        }
    }
    return -1;
}

static bool IsSpareSpriteFree(int32_t spare)
{
    int32_t member;

    for (member = 0; member < MAX_TEAM_MEMBERS; member++) {
        Entity *entity = gDungeon->teamPokemon[member];

        if (EntityIsValid(entity) && entity->spriteTile == FIRST_SPARE_TILE + spare) {
            return false;
        }
    }
    return true;
}

int32_t FindTeamSpriteSlots(int32_t size)
{
    int32_t first = FindSlots(size);
    int32_t spare;

    if (first >= 0) {
        return first;
    }
    for (spare = 0; spare < SPARE_SPRITE_COUNT; spare++) {
        if (IsSpareSpriteFree(spare)) {
            return FIRST_SPARE_SLOT + spare;
        }
    }
    return -1;
}

int32_t FindRecruitSpriteSlots(int32_t size)
{
    return IsTeamFull() ? 0 : FindTeamSpriteSlots(size);
}

static uint16_t GetTeamSpriteTile(int32_t slot)
{
    return slot < FIRST_SPARE_SLOT ? TEAM_FIRST_TILE + slot * TILES_PER_SLOT : FIRST_SPARE_TILE + slot - FIRST_SPARE_SLOT;
}

uint16_t ClaimTeamSpriteSlots(int32_t slot, int32_t size)
{
    if (slot < FIRST_SPARE_SLOT) {
        MarkSlots(slot, size, 1);
    }
    return GetTeamSpriteTile(slot);
}

// The slots follow from the sprite's first tile, because restoring a quicksave copies a saved
// slot number over the one the member was given.
void FreeTeamSpriteSlots(const Entity *entity)
{
    int32_t first = (entity->spriteTile - TEAM_FIRST_TILE) / TILES_PER_SLOT;
    int32_t count = entity->info->spriteSlotCount;

    if (entity->spriteTile >= TEAM_FIRST_TILE && first + count <= TEAM_SLOTS) {
        MarkSlots(first, count, 0);
    }
}

void PackTeamSprites(void)
{
    int32_t nextSpare = 0;
    int32_t member;

    MarkSlots(0, TEAM_SLOTS, 0);
    for (member = 0; member < MAX_TEAM_MEMBERS; member++) {
        Entity *entity = gDungeon->teamPokemon[member];
        int32_t size;
        int32_t slot;

        if (!EntityIsValid(entity)) {
            continue;
        }
        size = GetBodySize(entity->info->apparentId);
        slot = FindSlots(size);
        if (slot < 0) {
            slot = FIRST_SPARE_SLOT + nextSpare++;
        }
        entity->spriteTile = ClaimTeamSpriteSlots(slot, size);
        entity->info->spriteSlot = slot;
        entity->info->spriteSlotCount = size;
        StartMonsterAnimation(entity, ChooseMonsterAnimation(entity));
    }
    DrawTopScreenTeam();
}
