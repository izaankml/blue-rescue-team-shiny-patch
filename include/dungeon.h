#ifndef DUNGEON_H
#define DUNGEON_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define MAX_TEAM_MEMBERS 4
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
    ACTION_TAKE_STAIRS = 38,
    ACTION_ATTACK = 50,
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
    DIRECTION_COUNT,
};

typedef struct ActionContainer
{
    uint16_t id;
    uint8_t direction;
    uint8_t unk3;
    uint8_t teamSlot;
    uint8_t unk5;
    int16_t position[2];
    uint8_t moveSlot;
    uint8_t unkB;
    int16_t secondPosition[2];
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

enum ShopkeeperMode
{
    SHOPKEEPER_MODE_NONE,
};

// Roles of Pokémon that take no part in a fight
enum Behavior
{
    BEHAVIOR_RESCUE_TARGET = 1,
    BEHAVIOR_DIGLETT = 4, // At Skarmory's side
    BEHAVIOR_ALAKAZAM_1 = 10,
    BEHAVIOR_GROUDON_1 = 11, // In the scene before its fight
    BEHAVIOR_ALAKAZAM_2 = 12,
};

enum BurnStatus
{
    STATUS_PARALYSIS = 4,
};

enum CringeStatus
{
    STATUS_CRINGE = 1,
    STATUS_CONFUSED = 2,
    STATUS_COWERING = 4,
};

typedef struct EntityInfo
{
    uint16_t flags;
    int16_t id;
    int16_t apparentId;
    bool isNotTeamMember;
    bool isTeamLeader;
    uint8_t shopkeeperMode;
    uint8_t level;
    uint8_t teamIndex; // Its place in the dungeon team, for a team member
    uint8_t unkB[0x35];
    uint8_t joinedAt;
    uint8_t unk41;
    ActionContainer action;
    uint8_t unk52[0x46];
    uint8_t behavior;
    uint8_t unk99[2];
    uint8_t burnStatus;
    uint8_t unk9C[0x10];
    uint8_t cringeStatus;
    uint8_t unkAD[0x47];
    Move moves[MAX_MON_MOVES];
    uint8_t unk10C[2];
    FixedPoint belly;
    uint8_t unk112[8];
    uint8_t attacking;
    uint8_t unk11B[5];
    uint16_t visualFlags;
    uint8_t unk122[0xC];
    uint8_t wishMotion; // Set while Jirachi grants a wish, and cleared once it is granted
    uint8_t unk12F[6];
    uint8_t spriteSlot; // The first of its sprite slots, in the team's or the wild table
    uint8_t spriteSlotCount; // One per star of body size
    uint8_t unk137[0x91];
    uint32_t expGainedInTurn; // Added to its exp, with a message, when the turn ends
} EntityInfo;

#define ENTITY_TYPE_MONSTER 1

typedef struct Entity
{
    uint32_t type;
    int16_t posX;
    int16_t posY;
    uint8_t unk8[4];
    int32_t pixelPos[2]; // Where it is drawn: x, then y
    uint8_t unk14[0xC];
    bool isVisible;
    uint8_t unk21[0x47];
    uint16_t spriteTile; // The first sprite tile of its slots
    uint8_t unk6A[6];
    EntityInfo *info;
} Entity;

#define MAP_WIDTH 56
#define MAP_HEIGHT 32
#define MAX_ROOMS 32 // Higher numbers stand for corridors and special tiles

#define TERRAIN_IMPASSABLE_WALL 0x10
#define TERRAIN_STAIRS 0x200

#define VISIBILITY_REVEALED 1

typedef struct Tile
{
    uint16_t terrainFlags;
    uint16_t visibility;
    uint8_t unk4;
    uint8_t room;
    uint8_t walkableDirections[4]; // One bit per direction, for normal ground first
    uint8_t unkA[2];
    Entity *monster;
    Entity *object;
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
    uint8_t unk66B[0x2E42];
    uint8_t cutscene; // The boss room's scene, chosen from the story's progress
    uint8_t unk34AE[6];
    int16_t fixedRoomNumber; // 0 on a generated floor
    uint8_t unk34B6[0xDE5E];
    Entity *teamPokemon[MAX_TEAM_MEMBERS];
    uint8_t unk11324[0x40];
    Entity *allPokemon[MAX_DUNGEON_POKEMON]; // The team first, then the wild ones
    uint8_t unk113B4[0x4BC8];
    OpenedFile *paletteFile; // The 14 palettes that sprites share
    uint8_t unk15F80[0x32];
    bool isTurningInPlace; // The player is choosing a direction to face
} Dungeon;

_Static_assert(offsetof(ActionContainer, teamSlot) == 4, "ActionContainer.teamSlot");
_Static_assert(offsetof(ActionContainer, moveSlot) == 10, "ActionContainer.moveSlot");
_Static_assert(sizeof(ActionContainer) == 16, "ActionContainer");
_Static_assert(sizeof(Move) == 6, "Move");
_Static_assert(sizeof(Tile) == 0x14, "Tile");
_Static_assert(offsetof(EntityInfo, behavior) == 0x98, "EntityInfo.behavior");
_Static_assert(offsetof(EntityInfo, burnStatus) == 0x9B, "EntityInfo.burnStatus");
_Static_assert(offsetof(EntityInfo, cringeStatus) == 0xAC, "EntityInfo.cringeStatus");
_Static_assert(offsetof(EntityInfo, belly) == 0x10E, "EntityInfo.belly");
_Static_assert(offsetof(Dungeon, floor) == 0x63D, "Dungeon.floor");
_Static_assert(offsetof(Dungeon, allPokemon) == 0x11364, "Dungeon.allPokemon");
_Static_assert(offsetof(Dungeon, isTurningInPlace) == 0x15FB2, "Dungeon.isTurningInPlace");
_Static_assert(offsetof(EntityInfo, joinedAt) == 0x40, "EntityInfo.joinedAt");
_Static_assert(offsetof(EntityInfo, action) == 0x42, "EntityInfo.action");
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
const Tile *GetTile(int32_t x, int32_t y);
int32_t FixedPointToInt(FixedPoint number);

#endif // DUNGEON_H
