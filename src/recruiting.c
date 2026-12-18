// Recruiting rules. Every species may join. With permanent recruits, a new member is
// written to the roster as soon as it joins, so it stays even if it faints or the run
// is lost. A shiny is never turned away by a full Friend Area: the player chooses which
// Pokémon leaves instead.

#include "dungeon_menu.h"
#include "exp_all.h"
#include "friend_area.h"
#include "recruiting.h"
#include "settings.h"

#define RECRUIT_RATE_NEVER -999
#define RECRUIT_RATE_RARE -339 // Red's rate for the same species

// Room for the largest Friend Area, and the marker that ends the list
#define AREA_LIST_LENGTH 17
#define AREA_LIST_END 0xFFFF

extern char gFormatBuffer_Items[];
extern const char *const gText_ThePokemonCouldntJoinTeam;
extern const char *const gText_FriendAreaIsFull;
extern const char *const gText_ReleaseForever;

int32_t GetRecruitRate(int32_t species);
void DungeonMonToPokemon(Pokemon *pokemon, const DungeonMon *member);
void DungeonMonToRecruitedPokemon(int32_t rosterIndex, const DungeonMon *member);
void ShowRecruitReleaseMenu(uint8_t area, int32_t releaseCount, int32_t pokemonCount, Pokemon **pokemon);
int32_t DisplayDungeonYesNoMessage(const void *speaker, const char *text, bool defaultYes); // 1 for yes
void FormatTeamMemberName(char *buffer, const DungeonMon *member, int32_t mode);

// Set when a shiny may join a full Friend Area, until it is written to the roster
static bool sMustRelease;

int32_t GetRecruitRateForAll(int32_t species)
{
    int32_t rate = GetRecruitRate(species);

    return rate == RECRUIT_RATE_NEVER ? RECRUIT_RATE_RARE : rate;
}

static bool IsRosterIndex(int32_t index)
{
    return index >= 0 && index < ROSTER_SIZE;
}

static int32_t ListAreaPokemon(uint8_t area, uint16_t *rosterIndexes)
{
    int32_t count = 0;

    ListFriendAreaPokemon(area, rosterIndexes, true, true);
    while (rosterIndexes[count] != AREA_LIST_END) {
        count++;
    }
    return count;
}

// Team members are in the dungeon, and the hero and partner never leave.
static bool CanLeaveForNewcomer(const Pokemon *pokemon)
{
    return !(pokemon->flags & POKEMON_FLAG_ON_TEAM)
        && !pokemon->isTeamLeader
        && pokemon->joinedAt != JOINED_AT_HERO
        && pokemon->joinedAt != JOINED_AT_PARTNER;
}

static bool JoinsOnlyThroughStory(const Pokemon *pokemon)
{
    return pokemon->joinedAt == JOINED_AT_HOWLING_FOREST || pokemon->joinedAt == JOINED_AT_POKEMON_SQUARE;
}

bool HasRoomToJoin(Entity *recruiter, int32_t species, bool isShiny)
{
    uint8_t area = GetFriendArea(species);
    uint16_t rosterIndexes[AREA_LIST_LENGTH];
    FriendAreaCapacity capacity;
    int32_t count;
    int32_t i;

    sMustRelease = false;
    // An area that is not owned yet opens for the newcomer, empty.
    if (!gSettings.permanentRecruits || !IsFriendAreaOwned(area)) {
        return true;
    }
    GetFriendAreaCapacity(area, &capacity, false, false);
    count = ListAreaPokemon(area, rosterIndexes);
    if (count < capacity.maxPokemon) {
        return true;
    }
    if (isShiny) {
        for (i = 0; i < count; i++) {
            if (CanLeaveForNewcomer(&gRecruitedPokemon->pokemon[rosterIndexes[i]])) {
                sMustRelease = true;
                return true;
            }
        }
    }
    LogMessageWithPopupCheckUser(recruiter, gText_ThePokemonCouldntJoinTeam);
    return false;
}

static bool ReleasesStoryPokemon(Pokemon *const *choices, int32_t count)
{
    int32_t i;

    for (i = 0; i < count; i++) {
        if ((choices[i]->flags & POKEMON_FLAG_RELEASE) && JoinsOnlyThroughStory(choices[i])) {
            return true;
        }
    }
    return false;
}

// Shows the original game's release menu with the newcomer and the area's Pokémon at
// home. Returns whether the newcomer stays.
static bool ReleaseForNewcomer(const DungeonMon *member)
{
    uint8_t area = GetFriendArea(member->species);
    uint16_t rosterIndexes[AREA_LIST_LENGTH];
    Pokemon *choices[AREA_LIST_LENGTH + 1];
    Pokemon newcomer;
    int32_t count = 0;
    int32_t i;

    ListAreaPokemon(area, rosterIndexes);
    for (i = 0; rosterIndexes[i] != AREA_LIST_END; i++) {
        Pokemon *pokemon = &gRecruitedPokemon->pokemon[rosterIndexes[i]];

        if (CanLeaveForNewcomer(pokemon)) {
            choices[count++] = pokemon;
        }
    }
    DungeonMonToPokemon(&newcomer, member);
    newcomer.flags |= POKEMON_FLAG_NEW;
    choices[count++] = &newcomer;

    WriteFriendAreaName(gFormatBuffer_Items, area, false);
    DisplayDungeonMessage(NULL, gText_FriendAreaIsFull, true);
    do {
        ShowRecruitReleaseMenu(area, 1, count, choices);
    } while (ReleasesStoryPokemon(choices, count)
        && DisplayDungeonYesNoMessage(NULL, gText_ReleaseForever, true) != 1);

    for (i = 0; i < count; i++) {
        if (choices[i] != &newcomer && (choices[i]->flags & POKEMON_FLAG_RELEASE)) {
            choices[i]->flags = 0;
        }
    }
    return !(newcomer.flags & POKEMON_FLAG_RELEASE);
}

bool CommitRecruit(DungeonMon *member)
{
    bool mustRelease = sMustRelease;
    Pokemon recruit;
    Pokemon *rosterEntry;

    sMustRelease = false;
    if (!gSettings.permanentRecruits) {
        return true;
    }
    if (mustRelease && !ReleaseForNewcomer(member)) {
        return false;
    }
    DungeonMonToPokemon(&recruit, member);
    recruit.unk8[0] = 0;
    recruit.unk8[1] = 0;
    rosterEntry = AddToRoster(&recruit);
    member->rosterIndex = rosterEntry == NULL ? -1 : rosterEntry - gRecruitedPokemon->pokemon;
    return true;
}

void DropRecruit(DungeonMon *member)
{
    if (IsRosterIndex(member->rosterIndex)) {
        gRecruitedPokemon->pokemon[member->rosterIndex].flags = 0;
    }
    member->rosterIndex = -1;
}

void FormatJoinedMemberName(char *buffer, DungeonMon *member, int32_t mode)
{
    if (IsRosterIndex(member->rosterIndex)) {
        DungeonMonToRecruitedPokemon(member->rosterIndex, member);
    }
    FormatTeamMemberName(buffer, member, mode);
}

void LogFailedJoin(Entity *recruiter, const char *text, DungeonMon *member)
{
    DropRecruit(member);
    LogMessageWithPopupCheckUser(recruiter, text);
}
