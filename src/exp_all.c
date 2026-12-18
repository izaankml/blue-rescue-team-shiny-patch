// Exp All: the Pokémon at home bank a share of the exp the leader earns on a run, Half or
// Full, and receive it the next time they enter a dungeon. Follows Red's design, with the
// leader's exp counted as it is earned, so a bank received on the run is not shared again
// and a leader at level 100 still earns for the others.

#include "exp_all.h"
#include "auto_pilot.h"
#include "dungeon_menu.h"
#include "settings.h"

#define EXP_ALL_SAVE_MAGIC 0x4B4E4258 // "XBNK"
#define EXP_ALL_SAVE_VERSION 1
#define BANK_NIBBLES 5
#define MAX_LEVEL 100
#define JOINED_AT_CLIENT 71
#define JOINED_AT_GUEST 74

void GatherTeam(bool succeeded);
Pokemon *EvolveInTown(Pokemon *pokemon, int16_t species);
void InitializeRecruitedPokemon(void);
bool IsLevelResetDungeon(int32_t dungeonId);

static uint32_t sBankedExp[ROSTER_SIZE] IN_OLD_ROSTER_BLOCK;
static uint32_t sRunExp;

static const char sFriendsGainedExpText[] = "Your friends back home gained Exp.";

static bool IsRosterIndex(int32_t index)
{
    return index >= 0 && index < ROSTER_SIZE;
}

static uint32_t TakeBankedExp(int32_t index)
{
    uint32_t amount;

    if (!IsRosterIndex(index)) {
        return 0;
    }
    amount = sBankedExp[index];
    sBankedExp[index] = 0;
    return amount;
}

static void AddBankedExp(int32_t index, uint32_t amount)
{
    uint32_t total;

    if (!IsRosterIndex(index)) {
        return;
    }
    total = sBankedExp[index] + amount;
    if (total > EXP_ALL_BANK_MAX || total < sBankedExp[index]) {
        total = EXP_ALL_BANK_MAX;
    }
    sBankedExp[index] = total;
}

static int32_t RosterIndexOf(const Pokemon *pokemon)
{
    const Pokemon *first = gRecruitedPokemon->pokemon;

    if (pokemon < first || pokemon >= first + ROSTER_SIZE) {
        return -1;
    }
    return pokemon - first;
}

void CountLeaderExp(Entity *target, int32_t exp)
{
    const EntityInfo *info = target->info;
    uint32_t total;

    if (!info->isTeamLeader || exp <= 0 || info->joinedAt == JOINED_AT_CLIENT || info->joinedAt == JOINED_AT_GUEST) {
        return;
    }
    total = sRunExp + (uint32_t)exp;
    sRunExp = total < sRunExp ? UINT32_MAX : total;
}

void GrantBankedExp(EntityInfo *info, const DungeonMon *member)
{
    uint32_t amount;

    if (gSettings.expAllMode == EXP_ALL_OFF || IsLevelResetDungeon(gDungeon->dungeonId)) {
        return;
    }
    // Taking the bank makes this happen once, on the first floor the member is on.
    amount = TakeBankedExp(member->rosterIndex);
    if (amount != 0) {
        info->expGainedInTurn += amount;
        gDungeon->expGained = true;
    }
}

static bool IsInDungeonTeam(int32_t index)
{
    int32_t member;

    for (member = 0; member < MAX_TEAM_MEMBERS; member++) {
        const DungeonMon *teamMember = &gRecruitedPokemon->dungeonTeam[member];
        if ((teamMember->flags & POKEMON_FLAG_EXISTS) && teamMember->rosterIndex == index) {
            return true;
        }
    }
    return false;
}

static bool BankRunExp(void)
{
    uint32_t share = sRunExp;
    bool banked = false;
    int32_t index;

    sRunExp = 0;
    if (gSettings.expAllMode == EXP_ALL_OFF || IsLevelResetDungeon(gDungeon->dungeonId)) {
        return false;
    }
    if (gSettings.expAllMode == EXP_ALL_HALF) {
        share /= 2;
    }
    if (share == 0) {
        return false;
    }
    for (index = 0; index < ROSTER_SIZE; index++) {
        const Pokemon *pokemon = &gRecruitedPokemon->pokemon[index];
        if ((pokemon->flags & POKEMON_FLAG_EXISTS) && !(pokemon->flags & POKEMON_FLAG_ON_TEAM)
            && pokemon->level < MAX_LEVEL && !IsInDungeonTeam(index)) {
            AddBankedExp(index, share);
            banked = true;
        }
    }
    return banked;
}

void GatherTeamWithExpAll(bool succeeded)
{
    ForgetAutoPilot();
    if (BankRunExp()) {
        DisplayDungeonMessage(NULL, sFriendsGainedExpText, true);
    }
    GatherTeam(succeeded);
}

Pokemon *AddToRoster(Pokemon *pokemon)
{
    Pokemon *added = TryAddPokemonToRecruited(pokemon);

    if (added != NULL) {
        TakeBankedExp(RosterIndexOf(added));
    }
    return added;
}

Pokemon *EvolveKeepingBank(Pokemon *pokemon, int16_t species)
{
    int32_t oldIndex = RosterIndexOf(pokemon);
    uint32_t bank = TakeBankedExp(oldIndex);
    Pokemon *evolved = EvolveInTown(pokemon, species);

    AddBankedExp(evolved != NULL ? RosterIndexOf(evolved) : oldIndex, bank);
    return evolved;
}

uint32_t GetBankedExp(int32_t index)
{
    return IsRosterIndex(index) ? sBankedExp[index] : 0;
}

void SetBankedExp(int32_t index, uint32_t amount)
{
    if (IsRosterIndex(index)) {
        sBankedExp[index] = amount > EXP_ALL_BANK_MAX ? EXP_ALL_BANK_MAX : amount;
    }
}

void ClearRosterAndBanks(void)
{
    int32_t index;

    InitializeRecruitedPokemon();
    for (index = 0; index < ROSTER_SIZE; index++) {
        sBankedExp[index] = 0;
    }
    sRunExp = 0;
}

static void WriteU32(uint8_t *destination, uint32_t value)
{
    int32_t index;

    for (index = 0; index < 4; index++) {
        destination[index] = value >> (index * 8);
    }
}

static uint32_t ReadU32(const uint8_t *source)
{
    return source[0] | (source[1] << 8) | (source[2] << 16) | ((uint32_t)source[3] << 24);
}

static void WriteNibble(uint8_t *packed, int32_t nibble, uint32_t value)
{
    uint8_t *byte = &packed[nibble / 2];

    if (nibble & 1) {
        *byte = (*byte & 0x0F) | ((value & 0xF) << 4);
    } else {
        *byte = (*byte & 0xF0) | (value & 0xF);
    }
}

static uint32_t ReadNibble(const uint8_t *packed, int32_t nibble)
{
    return nibble & 1 ? packed[nibble / 2] >> 4 : packed[nibble / 2] & 0xF;
}

void SaveExpAll(uint8_t *destination)
{
    uint8_t *packed = destination + 9;
    int32_t index;
    int32_t nibble;

    WriteU32(destination, EXP_ALL_SAVE_MAGIC);
    destination[4] = EXP_ALL_SAVE_VERSION;
    WriteU32(destination + 5, sRunExp);
    for (index = 0; index < ORIGINAL_ROSTER_SIZE; index++) {
        for (nibble = 0; nibble < BANK_NIBBLES; nibble++) {
            WriteNibble(packed, index * BANK_NIBBLES + nibble, sBankedExp[index] >> (nibble * 4));
        }
    }
}

// Saves without Exp All's part start with no banks. The extra spot's bank is restored with its record.
void RestoreExpAll(const uint8_t *source)
{
    const uint8_t *packed = source + 9;
    bool valid = ReadU32(source) == EXP_ALL_SAVE_MAGIC && source[4] == EXP_ALL_SAVE_VERSION;
    int32_t index;
    int32_t nibble;

    sRunExp = valid ? ReadU32(source + 5) : 0;
    for (index = 0; index < ROSTER_SIZE; index++) {
        uint32_t value = 0;
        if (valid && index < ORIGINAL_ROSTER_SIZE) {
            for (nibble = 0; nibble < BANK_NIBBLES; nibble++) {
                value |= ReadNibble(packed, index * BANK_NIBBLES + nibble) << (nibble * 4);
            }
        }
        sBankedExp[index] = value;
    }
}
