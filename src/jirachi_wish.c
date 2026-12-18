// Jirachi's wish for shiny starters, as in the Red patch. Blue keeps the Friend Area wish beside it,
// because Friend Areas are earned here.

#include "dungeon.h"
#include "jirachi_wish.h"
#include "roster.h"

#define WISH_SHINY_STARTERS 6
#define WISH_SOUND 0xD4
#define WAIT_FRAMES 10
#define WAIT_FRAME_KIND 70

typedef struct DungeonDialogue
{
    uint8_t type;
    uint8_t spriteId;
    uint8_t unk2;
    uint8_t spritePlacement;
    int16_t species;
    uint16_t allowType;
    const char *text;
} DungeonDialogue;

typedef struct MenuItem
{
    const char *text;
    int32_t action;
} MenuItem;

_Static_assert(sizeof(DungeonDialogue) == 12, "DungeonDialogue");

extern const char gText_WishMoney[];
extern const char gText_WishItems[];
extern const char gText_WishFriendArea[];
extern const char gText_WishStrength[];
extern const char gText_WishSomethingGood[];

void DisplayDungeonDialogue(const DungeonDialogue *dialogue);
void DungeonWaitFrames(int32_t frames, int32_t kind);
void ShowJirachiGrantingWish(Entity *jirachi);
void PlaySoundEffect(int32_t sound);

// In place of the game's list, with the new wish after the Friend Area
const MenuItem gJirachiWishes[] = {
    {gText_WishMoney, 1},
    {gText_WishItems, 2},
    {gText_WishFriendArea, 3},
    {"Shiny team founders.", WISH_SHINY_STARTERS},
    {gText_WishStrength, 4},
    {gText_WishSomethingGood, 5},
    {NULL, -1},
};

static const DungeonDialogue sAsked = {
    0, 0, 0, 13, JIRACHI_SPECIES, 0,
    " You want your starter and partner\nto become shiny?#P As you wish.#W\nNow...#W\nHere goes!",
};
static const DungeonDialogue sGranted = {
    0, 0, 0, 13, JIRACHI_SPECIES, 0,
    " Your wish has been granted.#P You and your partner~27s\ntrue colors show!",
};
static const DungeonDialogue sCameTrue = {4, 0, 0, 0, 0, 0, "#+The wish came true!"};

// The roster entry, any copy in the dungeon team, and any team member on the floor
static void MakeShiny(uint8_t joinedAt)
{
    for (int32_t index = 0; index < ROSTER_SIZE; index++) {
        Pokemon *pokemon = &gRecruitedPokemon->pokemon[index];

        if (!(pokemon->flags & POKEMON_FLAG_EXISTS) || pokemon->joinedAt != joinedAt) {
            continue;
        }
        pokemon->flags |= POKEMON_FLAG_SHINY;
        for (int32_t slot = 0; slot < MAX_TEAM_MEMBERS; slot++) {
            DungeonMon *member = &gRecruitedPokemon->dungeonTeam[slot];
            Entity *entity = gDungeon->teamPokemon[slot];

            if ((member->flags & POKEMON_FLAG_EXISTS) && member->rosterIndex == index) {
                member->flags |= POKEMON_FLAG_SHINY;
            }
            if (EntityIsValid(entity)) {
                const DungeonMon *entityMember = &gRecruitedPokemon->dungeonTeam[entity->info->teamIndex];

                if ((entityMember->flags & POKEMON_FLAG_EXISTS) && entityMember->rosterIndex == index) {
                    entity->info->visualFlags |= VISUAL_FLAG_SHINY;
                }
            }
        }
        return;
    }
}

// Called where every wish meets, with the player's choice
void GrantNewWish(int32_t wish, Entity *jirachi)
{
    if (wish != WISH_SHINY_STARTERS) {
        return;
    }
    DisplayDungeonDialogue(&sAsked);
    DungeonWaitFrames(WAIT_FRAMES, WAIT_FRAME_KIND);
    ShowJirachiGrantingWish(jirachi);
    MakeShiny(JOINED_AT_HERO);
    MakeShiny(JOINED_AT_PARTNER);
    jirachi->info->wishMotion = 0;
    DisplayDungeonDialogue(&sGranted);
    PlaySoundEffect(WISH_SOUND);
    DisplayDungeonDialogue(&sCameTrue);
}
