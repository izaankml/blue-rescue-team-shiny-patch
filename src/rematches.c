// Boss rematches after the story, as in the Red patch: Skarmory, Team Meanies, and Latios fight
// again in the rooms the original game leaves empty once the story has passed them.

#include "dungeon.h"
#include "rematches.h"
#include "roster.h"

enum FixedRoom
{
    FIXED_ROOM_MT_STEEL_SKARMORY = 1,
    FIXED_ROOM_SINISTER_WOODS_TEAM_MEANIES = 2,
    FIXED_ROOM_NORTHERN_RANGE_LATIOS = 16,
};

enum Cutscene
{
    CUTSCENE_NONE = 0,
    CUTSCENE_MT_STEEL_LATER_ATTEMPT = 2,
    CUTSCENE_MT_STEEL_AFTER_STORY = 3,
    CUTSCENE_SINISTER_WOODS_LATER_ATTEMPT = 5,
    CUTSCENE_SINISTER_WOODS_AFTER_STORY = 6,
};

#define CUTSCENE_FLAG_NORTHERN_RANGE_COMPLETE 28
#define SPECIES_LATIAS 408
#define SPECIES_LATIOS 409
#define BEHAVIOR_LATIOS 22
#define DIRECTION_NORTH 4
#define LATIOS_BOSS_HP 600
#define MUSIC_BOSS_BATTLE 11
#define CAMERA_STEPS 16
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

// The data the game uses to make a Pokémon that joins through the story
typedef struct StoryPokemon
{
    const char *name;
    int16_t species;
    uint8_t item;
    uint8_t joinedAt;
    uint8_t joinedAtFloor;
    uint8_t unk9;
    uint16_t moves[4];
    int16_t hp;
    int16_t level;
    int16_t iq;
    int16_t attack[2];
    int16_t defense[2];
    uint32_t exp;
} StoryPokemon;

_Static_assert(sizeof(StoryPokemon) == 36, "StoryPokemon");

extern char gFormatBuffer_Monsters[];
extern const char *const gText_PokemonJoinedForAdventures;

// The game's own handler: completes Mt. Steel once Skarmory faints in a fight with a scene
void HandleSkarmoryBossFaint(uint8_t behavior, uint8_t cutscene);
bool GetCutsceneFlag(int32_t flag);
bool HasRecruitedMon(int32_t species);
void HandleFaint(Entity *entity, int32_t exitReason, Entity *by);
void SetFacingDirection(Entity *entity, int32_t direction);
void ShowLatiosAbsent(void);
Entity *CutsceneGetLeader(void);
Entity *GetEntityFromMonsterBehavior(int32_t behavior);
void PanCameraUp(void);
void TurnTeamToFaceSouth(void);
void DisplayDungeonDialogue(const DungeonDialogue *dialogue);
void LatiosScreenFlash(void);
void DungeonWaitFrames(int32_t frames, int32_t kind);
void SetupBossFightHP(Entity *boss, int32_t hp, int32_t music);
void ShiftCameraToPosition(const int32_t *pixelPos, int32_t steps);
const char *GetMonSpecies(int32_t species);
void CopyCyanMonsterNameToBuffer(char *buffer, int32_t species);
void ConvertStoryPokemon(Pokemon *pokemon, const StoryPokemon *story);
void IncrementAdventureNumJoined(void);
void LogMessageWithPopupCheckUser(Entity *entity, const char *text);

static const DungeonDialogue sLatiosRematchDialogue[] = {
    {0, 0, 0, 13, SPECIES_LATIOS, 0, " You~27re back?#P But!#P I thought you did not\nneed our help?"},
    {0, 0, 0, 13, SPECIES_LATIOS, 0, " If you really want our\naid..."},
    {0, 0, 0, 13, SPECIES_LATIOS, 0, " You~27ll have to prove\nyourselves!"},
};

// Latias as she joins in the story, at Pokémon Square
static const StoryPokemon sLatias = {
    .species = SPECIES_LATIAS,
    .joinedAt = JOINED_AT_POKEMON_SQUARE,
    .moves = {108, 225, 185, 134},
    .hp = 120,
    .level = 28,
    .iq = 1,
    .attack = {58, 57},
    .defense = {40, 43},
    .exp = 245400,
};

// Latios fights again after the story while neither twin is on the roster.
bool IsLatiosRematch(void)
{
    return gDungeon->fixedRoomNumber == FIXED_ROOM_NORTHERN_RANGE_LATIOS
        && GetCutsceneFlag(CUTSCENE_FLAG_NORTHERN_RANGE_COMPLETE)
        && !HasRecruitedMon(SPECIES_LATIOS)
        && !HasRecruitedMon(SPECIES_LATIAS);
}

// In place of the call that takes Latios out of its room after the story
void KeepLatiosForRematch(Entity *latios, int32_t exitReason, Entity *by)
{
    if (IsLatiosRematch()) {
        SetFacingDirection(latios, DIRECTION_NORTH);
    }
    else {
        HandleFaint(latios, exitReason, by);
    }
}

// In place of the scene where no one is in Latios's room after the story
void ShowLatiosAfterStory(void)
{
    Entity *leader;
    Entity *latios;

    if (!IsLatiosRematch()) {
        ShowLatiosAbsent();
        return;
    }
    leader = CutsceneGetLeader();
    latios = GetEntityFromMonsterBehavior(BEHAVIOR_LATIOS);
    PanCameraUp();
    TurnTeamToFaceSouth();
    DisplayDungeonDialogue(&sLatiosRematchDialogue[0]);
    LatiosScreenFlash();
    DisplayDungeonDialogue(&sLatiosRematchDialogue[1]);
    LatiosScreenFlash();
    DisplayDungeonDialogue(&sLatiosRematchDialogue[2]);
    DungeonWaitFrames(WAIT_FRAMES, WAIT_FRAME_KIND);
    SetupBossFightHP(latios, LATIOS_BOSS_HP, MUSIC_BOSS_BATTLE);
    ShiftCameraToPosition(leader->pixelPos, CAMERA_STEPS);
}

// Latias comes along with a Latios that joins in the rematch, with the same colors.
static void BringLatias(Entity *recruiter, bool shiny)
{
    StoryPokemon story = sLatias;
    Pokemon latias;

    story.name = GetMonSpecies(SPECIES_LATIAS);
    ConvertStoryPokemon(&latias, &story);
    if (shiny) {
        latias.flags |= POKEMON_FLAG_SHINY;
    }
    else {
        latias.flags &= ~POKEMON_FLAG_SHINY;
    }
    if (TryAddPokemonToRecruited(&latias) == NULL) {
        return;
    }
    IncrementAdventureNumJoined();
    CopyCyanMonsterNameToBuffer(gFormatBuffer_Monsters, SPECIES_LATIAS);
    LogMessageWithPopupCheckUser(recruiter, gText_PokemonJoinedForAdventures);
}

// In place of the message that a Pokémon joined after a battle
void LogJoinWithTwin(Entity *recruiter, const char *text, const DungeonMon *member)
{
    LogMessageWithPopupCheckUser(recruiter, text);
    if (member->species == SPECIES_LATIOS
        && gDungeon->fixedRoomNumber == FIXED_ROOM_NORTHERN_RANGE_LATIOS
        && !HasRecruitedMon(SPECIES_LATIAS)) {
        BringLatias(recruiter, member->flags & POKEMON_FLAG_SHINY);
    }
}

// Called once the game has chosen the scene for a boss room. Returns whether to skip the rest of the room's setup.
bool StartBossRematch(const FixedRoomCutscenes *room)
{
    if (room->fixedRoom == FIXED_ROOM_MT_STEEL_SKARMORY && gDungeon->cutscene == CUTSCENE_MT_STEEL_AFTER_STORY) {
        // Skarmory stays for the fight, with no scene and none of the boss fight's rules
        gDungeon->cutscene = CUTSCENE_NONE;
        gDungeon->weakBlastSeeds = false;
        return true;
    }
    if (room->fixedRoom == FIXED_ROOM_SINISTER_WOODS_TEAM_MEANIES
        && gDungeon->cutscene == CUTSCENE_SINISTER_WOODS_AFTER_STORY) {
        // The scene of a later attempt puts Team Meanies in their places for the fight
        gDungeon->cutscene = CUTSCENE_SINISTER_WOODS_LATER_ATTEMPT;
    }
    return false;
}

// Called when a boss faints in a room with no scene, so that beating Skarmory again completes Mt. Steel
void HandleRematchBossFaint(uint8_t behavior)
{
    if (gDungeon->fixedRoomNumber == FIXED_ROOM_MT_STEEL_SKARMORY) {
        HandleSkarmoryBossFaint(behavior, CUTSCENE_MT_STEEL_LATER_ATTEMPT);
    }
}
