// Decides which Pokémon are shiny, announces them, lets each one join, and keeps
// them shiny as they move between the dungeon and the team.

#include "dungeon_menu.h"
#include "recruiting.h"
#include "rematches.h"
#include "settings.h"
#include "shiny.h"

#define SOUND_NOTICE 207
#define VOLUME_FULL 256

#define MISSION_RESCUE_FRIEND 1

#define DUNGEON_NORMAL_MAZE 52
#define DUNGEON_POISON_MAZE 55
#define DUNGEON_FIRST_MAZE 75
#define DUNGEON_LAST_MAZE 91

#define FIXED_ROOM_TEAM_SHIFTY_BOSS 44
#define FIXED_ROOM_RESCUE_TEAM_2_BOSS 48
#define FIXED_ROOM_RESCUE_TEAM_MAZE_BOSS 49

// Above the highest random number, with room for a leader whose level lowers the rate
#define JOIN_RATE_CERTAIN 10000

enum Species
{
    SPECIES_ARTICUNO = 144,
    SPECIES_ZAPDOS = 145,
    SPECIES_MOLTRES = 146,
    SPECIES_MEWTWO = 150,
    SPECIES_MEW = 151,
    SPECIES_RAIKOU = 268,
    SPECIES_ENTEI = 269,
    SPECIES_SUICUNE = 270,
    SPECIES_LUGIA = 274,
    SPECIES_HO_OH = 275,
    SPECIES_CELEBI = 276,
    SPECIES_REGIROCK = 405,
    SPECIES_REGICE = 406,
    SPECIES_REGISTEEL = 407,
    SPECIES_LATIAS = 408,
    SPECIES_LATIOS = 409,
    SPECIES_KYOGRE = 410,
    SPECIES_GROUDON = 411,
    SPECIES_RAYQUAZA = 412,
    SPECIES_JIRACHI = 413,
    SPECIES_DEOXYS = 414,
    SPECIES_DEOXYS_ATTACK = 417,
    SPECIES_DEOXYS_DEFENSE = 418,
    SPECIES_DEOXYS_SPEED = 419,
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

int32_t RandInt(int32_t maxExclusive);
int32_t DungeonRandInt(int32_t maxExclusive);
void PlayFanfareSE(int32_t sound, int32_t volume);
bool IsFloorwideFixedRoom(void);
bool HasEverJoined(int32_t species);
bool IsStoryBossBeaten(int32_t species); // Also true for a species that is no story boss
void RecordRecruit(RecruitInfo *recruitInfo, Entity *entity);
bool IsRecruitingEnabled(int32_t dungeonId);
bool IsMonsterRecruitable(int32_t species);
void ApplyBellyItem(Entity *entity);
void ResetEntityFromSpawnInfo(bool onTeam, Entity *entity, const void *spawnInfo, void *position);

static const char sShinyNotice[] = "A rare and unusual presence is on this\nfloor.";

static enum ShinyGroup GetShinyGroup(int32_t species)
{
    switch (species) {
        case SPECIES_CELEBI:
        case SPECIES_JIRACHI:
            return SHINY_GROUP_MYTHICAL;
        case SPECIES_ARTICUNO ... SPECIES_MOLTRES:
        case SPECIES_MEWTWO:
        case SPECIES_MEW:
        case SPECIES_RAIKOU ... SPECIES_SUICUNE:
        case SPECIES_LUGIA:
        case SPECIES_HO_OH:
        case SPECIES_REGIROCK ... SPECIES_RAYQUAZA:
        case SPECIES_DEOXYS:
            return SHINY_GROUP_LEGENDARY;
        default:
            return SHINY_GROUP_NORMAL;
    }
}

// The opponents in the Makuhita Dojo are not wild and never join.
static bool IsDojoMaze(int32_t dungeonId)
{
    return dungeonId == DUNGEON_NORMAL_MAZE || dungeonId == DUNGEON_POISON_MAZE
        || (dungeonId >= DUNGEON_FIRST_MAZE && dungeonId <= DUNGEON_LAST_MAZE);
}

// The rescue teams at the end of the last mazes join only later in the game.
static bool IsRefusingBossRoom(void)
{
    int32_t room = gDungeon->fixedRoomNumber;

    if (room >= FIXED_ROOM_TEAM_SHIFTY_BOSS && room <= FIXED_ROOM_RESCUE_TEAM_2_BOSS) {
        return !gDungeon->canChangeLeader;
    }
    return room == FIXED_ROOM_RESCUE_TEAM_MAZE_BOSS
        && !(gDungeon->canRecruitFinalMazeBosses && HasEverJoined(SPECIES_DEOXYS));
}

// A story boss joins only after it has been beaten once, except Mewtwo.
bool IsStoryReadyToJoin(int32_t species)
{
    return species == SPECIES_MEWTWO || IsStoryBossBeaten(species);
}

// The Regis follow the items that the player carries in place of the story, so a shiny
// one may join at any time.
static bool IsFirstStoryFight(int32_t species)
{
    return IsFloorwideFixedRoom()
        && !(species >= SPECIES_REGIROCK && species <= SPECIES_REGISTEEL)
        && !IsStoryReadyToJoin(species);
}

static bool IsBystander(int32_t behavior)
{
    switch (behavior) {
        case BEHAVIOR_RESCUE_TARGET:
        case BEHAVIOR_DIGLETT:
        case BEHAVIOR_ALAKAZAM_1:
        case BEHAVIOR_GROUDON_1:
        case BEHAVIOR_ALAKAZAM_2:
            return true;
        default:
            return false;
    }
}

// A shiny needs neither its Friend Area nor the story to be ready for it.
static bool CanShinyJoin(int32_t species)
{
    switch (species) {
        case SPECIES_MEW:
            return gDungeon->missionKind != MISSION_RESCUE_FRIEND;
        case SPECIES_LATIOS:
            return IsLatiosRematch();
        case SPECIES_DEOXYS_ATTACK:
        case SPECIES_DEOXYS_DEFENSE:
        case SPECIES_DEOXYS_SPEED:
            return false;
        default:
            return true;
    }
}

int32_t GetShinyOdds(int32_t species)
{
    return GetShinyRate(gSettings.shinyRate, GetShinyGroup(species));
}

static bool IsShiny(const EntityInfo *info)
{
    return (info->visualFlags & VISUAL_FLAG_SHINY) != 0;
}

Entity *RollWildShiny(Entity *entity, const SpawnInfo *spawnInfo)
{
    int32_t species = entity->info->id;

    // A shiny always offers to join, so a Pokémon that cannot join is never one.
    if (gDungeon->recruitingClosed
        || IsBystander(spawnInfo->behavior)
        || IsDojoMaze(gDungeon->dungeonId)
        || IsRefusingBossRoom()
        || IsFirstStoryFight(species)
        || !CanShinyJoin(species)) {
        return entity;
    }
    if (DungeonRandInt(GetShinyOdds(species)) != 0) {
        return entity;
    }
    entity->info->visualFlags |= VISUAL_FLAG_SHINY;
    // A boss is in plain view, so its room needs no notice.
    if (!IsFloorwideFixedRoom()) {
        PlayFanfareSE(SOUND_NOTICE, VOLUME_FULL);
        DisplayDungeonMessage(NULL, sShinyNotice, true);
        LogMessageWithPopupCheckUser(GetLeader(), sShinyNotice);
    }
    return entity;
}

uint32_t RollNewPokemonFlags(int32_t species, uint32_t flags)
{
    return RandInt(GetShinyOdds(species)) == 0 ? flags | POKEMON_FLAG_SHINY : flags;
}

void RecordRecruitWithColors(RecruitInfo *recruitInfo, Entity *entity)
{
    RecordRecruit(recruitInfo, entity);
    recruitInfo->isShiny = IsShiny(entity->info);
}

// Some dungeons have no recruiting, but a shiny joins anywhere.
bool IsJoiningAllowed(int32_t dungeonId, const EntityInfo *info)
{
    return IsShiny(info) || IsRecruitingEnabled(dungeonId);
}

// Recruiting is closed for the fugitive part of the story.
bool RefusesToJoin(const EntityInfo *info)
{
    return gDungeon->recruitingClosed || (!IsShiny(info) && !gSettings.recruitNonShiny);
}

// Latios joins whenever it is beaten in its rematch, as in Red.
static bool IsRematchLatios(int32_t species)
{
    return species == SPECIES_LATIOS && IsLatiosRematch();
}

bool CanJoin(int32_t species, const EntityInfo *info)
{
    if (IsShiny(info) || IsRematchLatios(species)) {
        return CanShinyJoin(species);
    }
    return IsMonsterRecruitable(species);
}

int32_t GetJoinRate(int32_t species, const EntityInfo *info)
{
    return IsShiny(info) || IsRematchLatios(species) ? JOIN_RATE_CERTAIN : GetRecruitRateForAll(species);
}

void FinishTeamMember(Entity *entity, const DungeonMon *member)
{
    if (member->flags & POKEMON_FLAG_SHINY) {
        entity->info->visualFlags |= VISUAL_FLAG_SHINY;
    }
    ApplyBellyItem(entity);
}

// Changing species clears everything about a Pokémon, including its colors.
void ResetChangedPokemon(bool onTeam, Entity *entity, const void *spawnInfo, void *position)
{
    uint16_t shinyFlag = entity->info->visualFlags & VISUAL_FLAG_SHINY;

    ResetEntityFromSpawnInfo(onTeam, entity, spawnInfo, position);
    entity->info->visualFlags |= shinyFlag;
}

void CopyShininessToTeam(const EntityInfo *info, DungeonMon *member)
{
    if (IsShiny(info)) {
        member->flags |= POKEMON_FLAG_SHINY;
    }
    else {
        member->flags &= ~POKEMON_FLAG_SHINY;
    }
}
