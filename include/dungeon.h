#ifndef DUNGEON_H
#define DUNGEON_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define MAX_TEAM_MEMBERS 4
#define MAX_WILD_POKEMON 16
#define MAX_DUNGEON_POKEMON 20
#define MAX_MON_MOVES 4

#define MOVEMENT_FLAG_SKIP_NEXT_TURN 0x4000
#define VISUAL_FLAG_SHINY 0x8000

enum ButtonMask
{
    BUTTON_A = 1 << 0,
    BUTTON_B = 1 << 1,
    BUTTON_SELECT = 1 << 2,
    BUTTON_START = 1 << 3,
    BUTTON_RIGHT = 1 << 4,
    BUTTON_LEFT = 1 << 5,
    BUTTON_UP = 1 << 6,
    BUTTON_DOWN = 1 << 7,
    BUTTON_R = 1 << 8,
    BUTTON_L = 1 << 9,
    BUTTON_X = 1 << 10,
    BUTTON_Y = 1 << 11,
    BUTTONS_DPAD = BUTTON_RIGHT | BUTTON_LEFT | BUTTON_UP | BUTTON_DOWN,
};

typedef struct Inputs
{
    uint16_t held;
    uint16_t pressed;
    uint16_t repeated; // Pressed, or held long enough to repeat
    uint16_t shortPress; // B or R, released soon after it was pressed
} Inputs;

// A number with a fraction, high half first
typedef struct FixedPoint
{
    uint16_t halves[2];
} FixedPoint;

typedef struct GameOptions
{
    uint8_t unk0[4];
    uint8_t displayMode; // What each screen shows in a dungeon, A to G in the options
    uint8_t unk5;
    uint8_t controlsDS; // 0 is the GBA button layout
} GameOptions;

enum ActionId
{
    ACTION_NOTHING = 0,
    ACTION_WALK = 2,
    ACTION_USE_MOVE = 20,
    ACTION_STRUGGLE = 23,
};

enum Direction
{
    DIRECTION_SOUTH,
    DIRECTION_SOUTHEAST,
    DIRECTION_EAST,
    DIRECTION_NORTHEAST,
    DIRECTION_NORTH,
    DIRECTION_NORTHWEST,
    DIRECTION_WEST,
    DIRECTION_SOUTHWEST,
};

typedef struct ActionContainer
{
    uint16_t id;
    uint8_t direction;
    uint8_t unk3;
    uint8_t teamSlot;
    uint8_t unk5[5];
    uint8_t moveSlot;
    uint8_t unkB[5];
} ActionContainer;

#define MOVE_FLAG_EXISTS (1 << 0)
#define MOVE_FLAG_LINKED_TO_PREVIOUS (1 << 1)
#define MOVE_FLAG_ENABLED_FOR_AI (1 << 2)
#define MOVE_FLAG_SET (1 << 3)

typedef struct Move
{
    uint8_t flags;
    uint8_t unk1;
    uint16_t id;
    uint8_t pp;
    uint8_t ginseng;
} Move;

#define TOOLBOX_SIZE 20
#define ITEM_FLAG_EXISTS (1 << 0)
#define ITEM_FLAG_SET (1 << 4) // L+R throws it
#define ITEM_POKE 105 // Money

typedef struct Item
{
    uint8_t flags;
    uint8_t quantity;
    uint8_t id;
} Item;

// Roles of Pokémon that take no part in a fight
enum Behavior
{
    BEHAVIOR_RESCUE_TARGET = 1,
    BEHAVIOR_DIGLETT = 4, // At Skarmory's side
    BEHAVIOR_ALAKAZAM_1 = 10,
    BEHAVIOR_GROUDON_1 = 11, // In the scene before its fight
    BEHAVIOR_ALAKAZAM_2 = 12,
};

typedef struct TilePosition
{
    int16_t x;
    int16_t y;
} TilePosition;

// What a Pokémon that acts on its own is after
typedef struct Target
{
    uint8_t objective;
    bool isBlocked; // Another Pokémon stands in the way
    bool isEnemy;
    bool turnsAway;
    uint16_t spawnId; // Tells whether the target is still the same Pokémon
    uint8_t unk6[2];
    struct Entity *entity;
    uint8_t unkC[4];
    TilePosition position;
} Target;

typedef struct EntityInfo
{
    uint16_t flags;
    int16_t id;
    int16_t apparentId;
    bool isNotTeamMember;
    bool isTeamLeader;
    uint8_t shopRole; // 1 for a shop's owner
    uint8_t level;
    uint8_t teamIndex; // Its place in the dungeon team, for a team member
    uint8_t unkB[3];
    int16_t hp;
    int16_t maxHp;
    uint8_t unk12[0x2E];
    uint8_t joinedAt;
    uint8_t unk41;
    ActionContainer action;
    uint8_t unk52[8];
    Item heldItem;
    uint8_t unk5D[0x13];
    Target target;
    uint8_t iqSkillMenuFlags[3]; // As chosen in the menu, for LoadIQSkills to put into use
    uint8_t unk87[3];
    uint8_t tactic;
    uint8_t unk8B[0xD];
    uint8_t behavior; // 0 for an ordinary Pokémon
    uint8_t sleepStatus;
    uint8_t sleepTurns;
    uint8_t unk9B[5];
    uint8_t frozenStatus;
    uint8_t unkA1[0x2A];
    uint8_t muzzledStatus; // 1 while muzzled
    uint8_t unkCC[0xD];
    bool usesHeldItem; // The player ordered it to
    uint8_t unkDA[0x16];
    int32_t wanders;
    Move moves[MAX_MON_MOVES];
    uint8_t unk10C[0xE];
    uint8_t attacking;
    uint8_t unk11B[5];
    uint16_t visualFlags;
    uint8_t unk122[7];
    bool canBeChosen; // In the menu that asks for a team member
    uint8_t unk12A[4];
    uint8_t wishMotion; // Set while Jirachi grants a wish, and cleared once it is granted
    uint8_t unk12F[6];
    uint8_t spriteSlot; // The first of its sprite slots, in the team's or the wild table
    uint8_t spriteSlotCount; // One per star of body size
    uint8_t unk137[0x91];
    uint32_t expGainedInTurn; // Added to its exp, with a message, when the turn ends
} EntityInfo;

typedef struct Entity
{
    uint32_t type;
    int16_t posX;
    int16_t posY;
    uint8_t unk8[4];
    int32_t pixelPos[2]; // Where it is drawn: x, then y
    uint8_t unk14[0xC];
    bool isVisible;
    uint8_t unk21[5];
    uint16_t spawnId;
    uint8_t unk28[0x40];
    uint16_t spriteTile; // The first sprite tile of its slots
    uint8_t unk6A[6];
    EntityInfo *info;
} Entity;

#define DUNGEON_WIDTH 56
#define DUNGEON_HEIGHT 32
#define DIRECTION_COUNT 8

typedef struct Tile
{
    uint16_t terrainFlags;
    uint8_t unk2[4];
    uint8_t openDirections[4]; // A bit for each direction, for each kind of terrain a Pokémon can cross
    uint8_t unkA[2];
    Entity *monster;
    Entity *object; // An item or a trap
} Tile;

// A file opened from one of the game's archives
typedef struct OpenedFile
{
    uint8_t unk0[12];
    uint8_t *data;
} OpenedFile;

typedef struct Dungeon
{
    uint8_t unk0[4];
    uint8_t exiting;
    uint8_t unk5[8];
    bool expGained; // Someone has exp to receive at the end of the turn
    uint8_t unkE[0x16E];
    int16_t tappedPosX; // Where a tap on the floor sends the leader, or -1
    int16_t tappedPosY;
    uint8_t unk180[0x4BC];
    uint8_t dungeonId;
    uint8_t floor;
    uint8_t unk63E[0xB];
    bool canRecruit;
    bool canRecruitFinalMazeBosses;
    uint8_t unk64B[2];
    bool canChangeLeader; // After the main story
    bool recruitingClosed; // For a part of the story
    uint8_t unk64F;
    int16_t fractionalTurn;
    uint8_t unk652[0xA];
    bool isDashing;
    uint8_t unk65D[6];
    bool passesTurn; // The player gave up this turn, or had to
    uint8_t unk664;
    bool weakBlastSeeds; // In a story boss fight
    uint8_t unk666[2];
    uint8_t missionKind;
    uint8_t unk669;
    uint8_t windPhase; // 0 until the first warning
    uint8_t unk66B[0x2CF1];
    bool hasDecoy;
    uint8_t unk335D[0x14B];
    bool forcesMonsterHouse;
    uint8_t unk34A9[4];
    uint8_t cutscene; // The boss room's scene, chosen from the story's progress
    uint8_t unk34AE[6];
    int16_t fixedRoomNumber; // 0 on a generated floor
    uint8_t unk34B6[0xDE5E];
    Entity *teamPokemon[MAX_TEAM_MEMBERS];
    Entity *wildPokemon[MAX_WILD_POKEMON];
    Entity *allPokemon[MAX_DUNGEON_POKEMON]; // The team first, then the wild ones
    uint8_t unk113B4[0x4BC8];
    OpenedFile *paletteFile; // The 14 palettes that sprites share
} Dungeon;

_Static_assert(offsetof(ActionContainer, teamSlot) == 4, "ActionContainer.teamSlot");
_Static_assert(offsetof(ActionContainer, moveSlot) == 10, "ActionContainer.moveSlot");
_Static_assert(sizeof(ActionContainer) == 16, "ActionContainer");
_Static_assert(sizeof(Move) == 6, "Move");
_Static_assert(offsetof(Tile, openDirections) == 6, "Tile.openDirections");
_Static_assert(offsetof(Tile, object) == 0x10, "Tile.object");
_Static_assert(offsetof(Dungeon, allPokemon) == 0x11364, "Dungeon.allPokemon");
_Static_assert(offsetof(EntityInfo, joinedAt) == 0x40, "EntityInfo.joinedAt");
_Static_assert(offsetof(EntityInfo, action) == 0x42, "EntityInfo.action");
_Static_assert(sizeof(Item) == 3, "Item");
_Static_assert(offsetof(EntityInfo, heldItem) == 0x5A, "EntityInfo.heldItem");
_Static_assert(offsetof(EntityInfo, hp) == 0xE, "EntityInfo.hp");
_Static_assert(offsetof(Target, position) == 0x10, "Target.position");
_Static_assert(offsetof(EntityInfo, target) == 0x70, "EntityInfo.target");
_Static_assert(offsetof(EntityInfo, tactic) == 0x8A, "EntityInfo.tactic");
_Static_assert(offsetof(EntityInfo, behavior) == 0x98, "EntityInfo.behavior");
_Static_assert(offsetof(EntityInfo, frozenStatus) == 0xA0, "EntityInfo.frozenStatus");
_Static_assert(offsetof(EntityInfo, usesHeldItem) == 0xD9, "EntityInfo.usesHeldItem");
_Static_assert(offsetof(EntityInfo, wanders) == 0xF0, "EntityInfo.wanders");
_Static_assert(offsetof(Entity, spawnId) == 0x26, "Entity.spawnId");
_Static_assert(offsetof(Dungeon, hasDecoy) == 0x335C, "Dungeon.hasDecoy");
_Static_assert(offsetof(Dungeon, wildPokemon) == 0x11324, "Dungeon.wildPokemon");
_Static_assert(offsetof(EntityInfo, muzzledStatus) == 0xCB, "EntityInfo.muzzledStatus");
_Static_assert(offsetof(EntityInfo, canBeChosen) == 0x129, "EntityInfo.canBeChosen");
_Static_assert(offsetof(Dungeon, forcesMonsterHouse) == 0x34A8, "Dungeon.forcesMonsterHouse");
_Static_assert(offsetof(EntityInfo, moves) == 0xF4, "EntityInfo.moves");
_Static_assert(offsetof(EntityInfo, attacking) == 0x11A, "EntityInfo.attacking");
_Static_assert(offsetof(EntityInfo, visualFlags) == 0x120, "EntityInfo.visualFlags");
_Static_assert(offsetof(EntityInfo, level) == 0x9, "EntityInfo.level");
_Static_assert(offsetof(EntityInfo, teamIndex) == 0xA, "EntityInfo.teamIndex");
_Static_assert(offsetof(EntityInfo, wishMotion) == 0x12E, "EntityInfo.wishMotion");
_Static_assert(offsetof(EntityInfo, spriteSlot) == 0x135, "EntityInfo.spriteSlot");
_Static_assert(offsetof(EntityInfo, expGainedInTurn) == 0x1C8, "EntityInfo.expGainedInTurn");
_Static_assert(offsetof(Dungeon, expGained) == 0xD, "Dungeon.expGained");
_Static_assert(offsetof(Entity, pixelPos) == 0xC, "Entity.pixelPos");
_Static_assert(offsetof(Entity, isVisible) == 0x20, "Entity.isVisible");
_Static_assert(offsetof(Entity, spriteTile) == 0x68, "Entity.spriteTile");
_Static_assert(offsetof(Entity, info) == 0x70, "Entity.info");
_Static_assert(offsetof(Dungeon, tappedPosX) == 0x17C, "Dungeon.tappedPosX");
_Static_assert(offsetof(Dungeon, dungeonId) == 0x63C, "Dungeon.dungeonId");
_Static_assert(offsetof(Dungeon, canRecruit) == 0x649, "Dungeon.canRecruit");
_Static_assert(offsetof(Dungeon, canRecruitFinalMazeBosses) == 0x64A, "Dungeon.canRecruitFinalMazeBosses");
_Static_assert(offsetof(Dungeon, canChangeLeader) == 0x64D, "Dungeon.canChangeLeader");
_Static_assert(offsetof(Dungeon, recruitingClosed) == 0x64E, "Dungeon.recruitingClosed");
_Static_assert(offsetof(Dungeon, fixedRoomNumber) == 0x34B4, "Dungeon.fixedRoomNumber");
_Static_assert(offsetof(Dungeon, cutscene) == 0x34AD, "Dungeon.cutscene");
_Static_assert(offsetof(Dungeon, weakBlastSeeds) == 0x665, "Dungeon.weakBlastSeeds");
_Static_assert(offsetof(Dungeon, missionKind) == 0x668, "Dungeon.missionKind");
_Static_assert(offsetof(Dungeon, fractionalTurn) == 0x650, "Dungeon.fractionalTurn");
_Static_assert(offsetof(Dungeon, isDashing) == 0x65C, "Dungeon.isDashing");
_Static_assert(offsetof(Dungeon, passesTurn) == 0x663, "Dungeon.passesTurn");
_Static_assert(offsetof(Dungeon, windPhase) == 0x66A, "Dungeon.windPhase");
_Static_assert(offsetof(Dungeon, teamPokemon) == 0x11314, "Dungeon.teamPokemon");
_Static_assert(offsetof(Dungeon, paletteFile) == 0x15F7C, "Dungeon.paletteFile");

extern Dungeon *gDungeon;
extern GameOptions *gGameOptionsRef;
extern Inputs gRealInputs;
extern Entity *gLeaderPointer;
extern const int16_t gSpeedTurns[][25];

int32_t GetLeaderActionId(void);
void SetLeaderActionToNothing(bool resetParameters);
void SetMonsterActionFields(ActionContainer *action, int32_t actionId);
bool IsFloorOver(void);
const Tile *GetTile(int32_t posX, int32_t posY);
bool EntityIsValid(Entity *entity);
Entity *GetLeader(void);
int32_t CalcSpeedStage(Entity *entity);
bool RunLeaderTurn(bool resuming);
void RunAllyTurns(void);
bool ExecuteEntityDungeonAction(Entity *entity);
bool DisplayActions(Entity *entity);
void DungeonRunFrameActions(int32_t actionType);
void TryPointCameraToMonster(Entity *entity, bool pauseFirst);
bool ShouldDisplayEntity(Entity *entity);
void TurnEntity(Entity *entity, int32_t direction);
void TickStatusAndHealthRegen(Entity *entity);
void StopDashing(void);
int32_t FixedPointToInt(FixedPoint number);

#endif // DUNGEON_H
