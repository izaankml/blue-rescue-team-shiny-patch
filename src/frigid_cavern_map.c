// Frigid Cavern's map with an eighth place, for the Pokémon in the extra roster spot. The map's
// overlay lists seven places and their walk areas; its header points at these lists in their stead.

#include <stddef.h>
#include <stdint.h>

// One Pokémon's place on a Friend Area map
typedef struct MapPlace
{
    int16_t id;
    uint8_t x;
    uint8_t y;
    uint8_t unk4[4];
    const void *scripts[4];
} MapPlace;

// The box a Pokémon walks around in
typedef struct WalkArea
{
    uint8_t x;
    uint8_t y;
    uint8_t unk2[2];
    uint8_t width;
    uint8_t height;
    uint8_t unk6[2];
} WalkArea;

typedef struct ScriptCommand
{
    uint8_t op;
    uint8_t unk1;
    int16_t argument;
    int32_t unk4[2];
    const void *text;
} ScriptCommand;

_Static_assert(sizeof(MapPlace) == 24, "MapPlace");
_Static_assert(sizeof(WalkArea) == 8, "WalkArea");
_Static_assert(sizeof(ScriptCommand) == 16, "ScriptCommand");

#define SCRIPT_DEBUG_LINE 0xF6
#define SCRIPT_SET_WALK_AREA 0x51
#define SCRIPT_JUMP_COMMON 0xE9
#define COMMON_SCRIPT_HABITAT_MOVE 14
#define MAP_SOURCE_NAME ((const void *)0x02166574)
#define FIRST_PLACE_TALK_SCRIPT ((const void *)0x021665B4)

// The eighth place is in front of the snowflake, on the line through the center place.
#define EIGHTH_PLACE_ID 21
#define EIGHTH_PLACE_X 30
#define EIGHTH_PLACE_Y 29
#define EIGHTH_WALK_AREA 7

#define FRIGID_CAVERN_PLACE(id, x, y, moveScript, talkScript) \
    {id, x, y, {0, 2, 0, 0}, {NULL, (const void *)(moveScript), (const void *)(talkScript), NULL}}
// A walk area is a 6 by 6 box, 3 tiles left of and 2 tiles above its Pokémon.
#define FRIGID_CAVERN_WALK_AREA(x, y) {x, y, {0, 0}, 6, 6, {3, 2}}

// The eighth place walks in its own area, then joins the other places' common script.
static const ScriptCommand sEighthPlaceMoveScript[] = {
    {SCRIPT_DEBUG_LINE, 0, 0x63, {0, 0}, MAP_SOURCE_NAME},
    {SCRIPT_SET_WALK_AREA, 0, EIGHTH_WALK_AREA, {0, 0}, NULL},
    {SCRIPT_JUMP_COMMON, 0, COMMON_SCRIPT_HABITAT_MOVE, {0, 0}, NULL},
};

const MapPlace gFrigidCavernPlaces[] = {
    FRIGID_CAVERN_PLACE(14, 30, 23, 0x0216675C, 0x021665B4),
    FRIGID_CAVERN_PLACE(15, 24, 20, 0x0216681C, 0x02166614),
    FRIGID_CAVERN_PLACE(16, 36, 20, 0x021667BC, 0x021665D4),
    FRIGID_CAVERN_PLACE(17, 17, 29, 0x0216684C, 0x021665F4),
    FRIGID_CAVERN_PLACE(18, 43, 29, 0x021668AC, 0x02166634),
    FRIGID_CAVERN_PLACE(19, 17, 22, 0x0216669C, 0x02166594),
    FRIGID_CAVERN_PLACE(20, 43, 22, 0x0216672C, 0x02166654),
    FRIGID_CAVERN_PLACE(EIGHTH_PLACE_ID, EIGHTH_PLACE_X, EIGHTH_PLACE_Y, sEighthPlaceMoveScript, FIRST_PLACE_TALK_SCRIPT),
};

const WalkArea gFrigidCavernWalkAreas[] = {
    FRIGID_CAVERN_WALK_AREA(40, 20),
    FRIGID_CAVERN_WALK_AREA(14, 20),
    FRIGID_CAVERN_WALK_AREA(40, 27),
    FRIGID_CAVERN_WALK_AREA(14, 27),
    FRIGID_CAVERN_WALK_AREA(33, 18),
    FRIGID_CAVERN_WALK_AREA(21, 18),
    FRIGID_CAVERN_WALK_AREA(27, 21),
    FRIGID_CAVERN_WALK_AREA(EIGHTH_PLACE_X - 3, EIGHTH_PLACE_Y - 2),
};

_Static_assert(sizeof(gFrigidCavernPlaces) / sizeof(gFrigidCavernPlaces[0]) == 8, "Frigid Cavern's places");
_Static_assert(sizeof(gFrigidCavernWalkAreas) / sizeof(gFrigidCavernWalkAreas[0]) == EIGHTH_WALK_AREA + 1,
    "Frigid Cavern's walk areas");
