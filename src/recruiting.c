// Recruiting rules. Every species may join. With permanent recruits, a new member is
// written to the roster as soon as it joins, so it stays even if it faints or the run
// is lost. A shiny is never turned away by a full Friend Area: the player chooses which
// Pokémon leaves instead. With a full team, a recruit or an ally goes home during the run
// (see src/full_team.c), and without permanent recruits a failed run still loses that recruit.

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

#define RUN_RECRUITS_MAGIC 0x4852 // "RH"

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
// Set while a Pokémon joins and goes home, with its entry outside the dungeon team
static bool sNewcomerGoesHome;
static DungeonMon sNewcomer;

// Roster places of the recruits that this run sent home without permanent recruits
static uint16_t sRunRecruits[RUN_RECRUITS_MAX];
static int32_t sRunRecruitCount;

static const char sJoinedAndWentHomeText[] = "$m0 joined and went\nhome to $i0.";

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

// Whether a Friend Area can take one more Pokémon, and whether another has to leave it for that.
static bool FindPlaceInArea(int32_t species, bool isShiny, bool *mustRelease)
{
    uint8_t area = GetFriendArea(species);
    uint16_t rosterIndexes[AREA_LIST_LENGTH];
    FriendAreaCapacity capacity;
    int32_t count;
    int32_t i;

    *mustRelease = false;
    // An area that is not owned yet opens for the newcomer, empty.
    if (!IsFriendAreaOwned(area)) {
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
                *mustRelease = true;
                return true;
            }
        }
    }
    return false;
}

bool HasRoomToJoin(Entity *recruiter, int32_t species, bool isShiny)
{
    sMustRelease = false;
    sNewcomerGoesHome = false;
    if (!gSettings.permanentRecruits || FindPlaceInArea(species, isShiny, &sMustRelease)) {
        return true;
    }
    LogMessageWithPopupCheckUser(recruiter, gText_ThePokemonCouldntJoinTeam);
    return false;
}

static bool FindPlaceAtHome(int32_t species, bool isShiny, bool *mustRelease)
{
    return FindPlaceInArea(species, isShiny, mustRelease)
        && (gSettings.permanentRecruits || sRunRecruitCount < RUN_RECRUITS_MAX);
}

bool HasPlaceAtHome(int32_t species, bool isShiny)
{
    bool mustRelease;

    return FindPlaceAtHome(species, isShiny, &mustRelease);
}

bool HasRoomToJoinFullTeam(Entity *recruiter, int32_t species, bool isShiny)
{
    sNewcomerGoesHome = false;
    if (FindPlaceAtHome(species, isShiny, &sMustRelease)) {
        return true;
    }
    LogMessageWithPopupCheckUser(recruiter, gText_ThePokemonCouldntJoinTeam);
    return false;
}

void SendNewcomerHome(void)
{
    sNewcomerGoesHome = true;
}

bool IsNewcomerGoingHome(void)
{
    return sNewcomerGoesHome;
}

uint8_t *GetNewMemberBase(uint8_t *roster, int32_t offset)
{
    return sNewcomerGoesHome ? (uint8_t *)&sNewcomer - offset : roster;
}

static void NoteRunRecruit(int32_t rosterIndex)
{
    if (!gSettings.permanentRecruits && sRunRecruitCount < RUN_RECRUITS_MAX) {
        sRunRecruits[sRunRecruitCount++] = rosterIndex;
    }
}

static void ForgetRunRecruit(int32_t rosterIndex)
{
    int32_t i;

    for (i = 0; i < sRunRecruitCount; i++) {
        if (sRunRecruits[i] == rosterIndex) {
            sRunRecruits[i] = sRunRecruits[--sRunRecruitCount];
            return;
        }
    }
}

void SettleRunRecruits(bool succeeded)
{
    int32_t i;

    for (i = 0; !succeeded && i < sRunRecruitCount; i++) {
        gRecruitedPokemon->pokemon[sRunRecruits[i]].flags = 0;
    }
    sRunRecruitCount = 0;
}

static void WriteU16(uint8_t *destination, uint16_t value)
{
    destination[0] = value;
    destination[1] = value >> 8;
}

static uint16_t ReadU16(const uint8_t *source)
{
    return source[0] | (source[1] << 8);
}

void SaveRunRecruits(uint8_t *destination)
{
    int32_t i;

    WriteU16(destination, RUN_RECRUITS_MAGIC);
    for (i = 0; i < RUN_RECRUITS_MAX; i++) {
        WriteU16(destination + 2 + i * 2, i < sRunRecruitCount ? sRunRecruits[i] : AREA_LIST_END);
    }
}

void RestoreRunRecruits(const uint8_t *source)
{
    int32_t i;

    sRunRecruitCount = 0;
    if (ReadU16(source) != RUN_RECRUITS_MAGIC) {
        return;
    }
    for (i = 0; i < RUN_RECRUITS_MAX; i++) {
        uint16_t rosterIndex = ReadU16(source + 2 + i * 2);

        if (IsRosterIndex(rosterIndex)) {
            sRunRecruits[sRunRecruitCount++] = rosterIndex;
        }
    }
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
            ForgetRunRecruit(choices[i] - gRecruitedPokemon->pokemon);
        }
    }
    return !(newcomer.flags & POKEMON_FLAG_RELEASE);
}

static void WriteToRoster(DungeonMon *member)
{
    Pokemon recruit;
    Pokemon *rosterEntry;

    DungeonMonToPokemon(&recruit, member);
    recruit.unk8[0] = 0;
    recruit.unk8[1] = 0;
    rosterEntry = AddToRoster(&recruit);
    member->rosterIndex = rosterEntry == NULL ? -1 : rosterEntry - gRecruitedPokemon->pokemon;
}

void KeepMemberAtHome(DungeonMon *member)
{
    if (!IsRosterIndex(member->rosterIndex)) {
        WriteToRoster(member);
        if (IsRosterIndex(member->rosterIndex)) {
            NoteRunRecruit(member->rosterIndex);
        }
    }
}

bool CommitRecruit(DungeonMon *member)
{
    bool mustRelease = sMustRelease;

    sMustRelease = false;
    if (!gSettings.permanentRecruits && !sNewcomerGoesHome) {
        return true;
    }
    if (mustRelease && !ReleaseForNewcomer(member)) {
        return false;
    }
    if (!sNewcomerGoesHome) {
        WriteToRoster(member);
        return true;
    }
    member->flags &= ~POKEMON_FLAG_ON_TEAM;
    KeepMemberAtHome(member);
    return IsRosterIndex(member->rosterIndex);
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

void LogJoined(Entity *recruiter, const char *text, const DungeonMon *member)
{
    if (sNewcomerGoesHome) {
        WriteFriendAreaName(gFormatBuffer_Items, GetFriendArea(member->species), false);
        text = sJoinedAndWentHomeText;
    }
    LogMessageWithPopupCheckUser(recruiter, text);
}

void LogFailedJoin(Entity *recruiter, const char *text, DungeonMon *member)
{
    DropRecruit(member);
    LogMessageWithPopupCheckUser(recruiter, text);
}
