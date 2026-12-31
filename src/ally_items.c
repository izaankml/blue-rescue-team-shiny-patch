// Lets an ally eat an item from the toolbox without giving up the item it holds, and puts down the
// item that a team member holds where that member stands.

#include "ally_items.h"
#include "dungeon_menu.h"
#include "toolbox.h"

#define ACTION_PLACE_ITEM 8
#define ACTION_EAT 13
#define ACTION_EAT_GUMMI 14
#define TEAM_SLOT_PARAMETER 0x90 // The action parameter that stands for team slot 0

#define ITEM_GINSENG 73
#define ITEM_MAX_ELIXIR 77
#define ITEM_FLAG_STICKY (1 << 3)

#define TILE_TERRAIN_MASK 3
#define TILE_IS_GROUND 1
#define TILE_HAS_STAIRS (1 << 9)

#define FEED_WAIT_FRAMES 30
#define FEED_WAIT_KIND 17
#define PLACE_SOUND 333
#define EATEN_ITEM_KIND 8 // Kinds that the game passes for an item that is eaten
#define USED_UP_ITEM_KIND 102
#define IS_MUZZLED 1

enum MemberMenuPanel
{
    MEMBER_MENU_NAMES = 0,
    MEMBER_MENU_MOVES = 2,
};

extern char gFormatBuffer_Items[];
extern char gFormatBuffer_Monsters[];
extern int32_t gMemberMenuCursor; // Where the menu that asks for a team member starts
extern const char *const gText_StickyDoesntWork;
extern const char *const gText_CantPutDownHere;
extern const char *const gText_PutItemOnGround;

void AddActionToDungeonSubMenu(int32_t action, int32_t itemId);
void ConsumeOwnItem(Entity *entity);
void PlaceOwnItem(Entity *entity);
Entity *ShowMemberMenu(int32_t *teamSlot, int32_t panel);
Item *GetActionItem(Entity *entity, int32_t parameter, int32_t kind);
void UseUpActionItem(Entity *entity, int32_t parameter, int32_t kind);
bool CannotAct(Entity *entity);
bool IsEdibleItem(uint8_t itemId);
bool CanConsumeItem(Entity *entity, const Item *item);
const char *GetConsumeMessage(const Item *item);
void ApplyItemEffect(
    bool wasThrown,
    bool wasThrownByTrap,
    int32_t unk2,
    Entity *user,
    Entity *target,
    const Item *item
);
bool SpawnItemOnFloor(const int16_t *position, const Item *item, bool isVisible);
void WriteItemName(char *buffer, const Item *item);
void SubstitutePlaceholderStringTags(char *buffer, Entity *entity, int32_t unk2);
void StartMonsterHouse(Entity *entity, bool isForced);
void DungeonWaitFrames(int32_t frames, int32_t kind);
void PlaySoundEffect(int32_t sound);

static bool IsTeamSlotParameter(uint8_t parameter)
{
    return parameter >= TEAM_SLOT_PARAMETER && parameter < TEAM_SLOT_PARAMETER + MAX_TEAM_MEMBERS;
}

// Marks the members that can be chosen, and starts at the leader. Returns the number of members.
static int32_t PrepareMemberMenu(uint8_t itemId)
{
    int32_t memberCount = 0;

    for (int32_t slot = 0; slot < MAX_TEAM_MEMBERS; slot++) {
        Entity *member = gDungeon->teamPokemon[slot];

        if (!EntityIsValid(member)) {
            continue;
        }
        if (member->info->isTeamLeader) {
            member->info->canBeChosen = true;
            gMemberMenuCursor = memberCount;
        }
        else {
            member->info->canBeChosen = itemId != ITEM_GINSENG
                && !CannotAct(member)
                && !(member->info->muzzledStatus == IS_MUZZLED && IsEdibleItem(itemId));
        }
        memberCount++;
    }
    return memberCount;
}

// Runs once an action was chosen in the item menu. Returns false to go back to that menu.
bool AskWhoConsumesItem(EntityInfo *leader)
{
    if (leader->action.id != ACTION_EAT && leader->action.id != ACTION_EAT_GUMMI) {
        return true;
    }

    uint8_t itemId = GetActionItem(GetLeader(), 0, EATEN_ITEM_KIND)->id;
    int32_t teamSlot;

    if (PrepareMemberMenu(itemId) == 1) {
        return true;
    }
    Entity *consumer = ShowMemberMenu(
        &teamSlot,
        itemId == ITEM_MAX_ELIXIR ? MEMBER_MENU_MOVES : MEMBER_MENU_NAMES
    );
    if (consumer == NULL) {
        return false;
    }
    if (!consumer->info->isTeamLeader) {
        leader->action.moveSlot = TEAM_SLOT_PARAMETER + teamSlot;
    }
    return true;
}

void ConsumeItem(Entity *entity)
{
    uint8_t parameter = entity->info->action.moveSlot;

    if (!IsTeamSlotParameter(parameter)) {
        ConsumeOwnItem(entity);
        return;
    }

    Entity *consumer = gDungeon->teamPokemon[parameter - TEAM_SLOT_PARAMETER];
    const Item *item = GetActionItem(entity, 0, EATEN_ITEM_KIND);

    // Messages and animations are skipped for Pokémon out of view.
    if (!ShouldDisplayEntity(consumer)) {
        TryPointCameraToMonster(consumer, false);
    }
    WriteItemName(gFormatBuffer_Items, item);
    SubstitutePlaceholderStringTags(gFormatBuffer_Monsters, consumer, 0);
    if (CanConsumeItem(consumer, item)) {
        Item consumedItem = *item;

        LogMessageWithPopupCheckUser(consumer, GetConsumeMessage(item));
        UseUpActionItem(entity, 0, USED_UP_ITEM_KIND);
        DungeonWaitFrames(FEED_WAIT_FRAMES, FEED_WAIT_KIND);
        ApplyItemEffect(false, false, 0, consumer, consumer, &consumedItem);
    }

    // The leader can be hit by a Blast Seed that the ally eats.
    if (IsFloorOver() || !EntityIsValid(entity)) {
        return;
    }
    TryPointCameraToMonster(entity, true);
    StartMonsterHouse(entity, gDungeon->forcesMonsterHouse);
}

static Entity *FindEntity(const EntityInfo *info)
{
    for (int32_t slot = 0; slot < MAX_TEAM_MEMBERS; slot++) {
        Entity *member = gDungeon->teamPokemon[slot];

        if (EntityIsValid(member) && member->info == info) {
            return member;
        }
    }
    return NULL;
}

// Runs in the item menu before its other choices for an item that a team member holds.
// Returns whether that member is the leader, as the menu checks next.
bool AddHeldItemChoices(EntityInfo *holder, const Item *item, bool cannotAct)
{
    const Entity *entity = FindEntity(holder);

    if (entity != NULL && GetTile(entity->posX, entity->posY)->object == NULL) {
        AddActionToDungeonSubMenu(ACTION_PLACE_ITEM, item->id);
        if (cannotAct) {
            SetActionUnusableInDungeonSubMenu(ACTION_PLACE_ITEM);
        }
    }
    return holder->isTeamLeader;
}

static bool CanPutItemDownAt(const Entity *entity)
{
    const Tile *tile = GetTile(entity->posX, entity->posY);

    return !(tile->terrainFlags & TILE_HAS_STAIRS)
        && (tile->terrainFlags & TILE_TERRAIN_MASK) == TILE_IS_GROUND
        && tile->object == NULL;
}

void PlaceItem(Entity *entity)
{
    uint8_t parameter = entity->info->action.teamSlot;

    if (!IsTeamSlotParameter(parameter)) {
        PlaceOwnItem(entity);
        return;
    }

    Entity *holder = gDungeon->teamPokemon[parameter - TEAM_SLOT_PARAMETER];
    Item *item = &holder->info->heldItem;

    WriteItemName(gFormatBuffer_Items, item);
    if (item->flags & ITEM_FLAG_STICKY) {
        LogMessageWithPopupCheckUser(entity, gText_StickyDoesntWork);
        return;
    }
    item->flags &= ~ITEM_FLAG_SET;
    if (!CanPutItemDownAt(holder) || !SpawnItemOnFloor(&holder->posX, item, true)) {
        LogMessageWithPopupCheckUser(entity, gText_CantPutDownHere);
        return;
    }
    *item = (Item){ 0 };
    PlaySoundEffect(PLACE_SOUND);
    SubstitutePlaceholderStringTags(gFormatBuffer_Monsters, holder, 0);
    LogMessageWithPopupCheckUser(entity, gText_PutItemOnGround);
    if (holder != entity) {
        // As when its item is taken.
        holder->info->flags |= MOVEMENT_FLAG_SKIP_NEXT_TURN;
    }
    StartMonsterHouse(entity, gDungeon->forcesMonsterHouse);
}
