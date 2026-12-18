// Munchlax's own place: a 414th roster spot, counted as Frigid Cavern's eighth. The roster
// moves into the patch's memory with room for it, and the game's code that reaches past the
// recruits is moved by one recruit (see symbols/hooks_extra_roster_spot.toml). The original
// save format holds 413 Pokémon, so the extra spot keeps its own record in the save's unused space.

#include "exp_all.h"
#include "extra_roster_spot.h"
#include "friend_area.h"
#include "roster.h"

// The record: a magic number, the flags, the Exp All bank, and the Pokémon in the game's save format
#define RECORD_MAGIC 0x584D // "MX"
#define RECORD_FLAGS_OFFSET 2
#define RECORD_BANK_OFFSET 3
#define RECORD_POKEMON_OFFSET 6
#define PACKED_POKEMON_SIZE 41
#define RECORD_EXISTS (1 << 0)
#define RECORD_ON_TEAM (1 << 1)
#define RECORD_LEADER (1 << 2)
#define RECORD_SHINY (1 << 3)

#define SPECIES_COUNT 424
#define MAX_LEVEL 100

typedef struct DataSerializer
{
    uint8_t *stream;
    uint8_t *end;
    uint32_t count;
    uint32_t unkC;
} DataSerializer;

void InitBitWriter(DataSerializer *serializer, uint8_t *buffer, int32_t size);
void InitBitReader(DataSerializer *serializer, uint8_t *buffer, int32_t size);
void FinishBitSerializer(DataSerializer *serializer);
void WritePoke1Bits(DataSerializer *serializer, Pokemon *pokemon);
void ReadPoke1Bits(DataSerializer *serializer, Pokemon *pokemon);
void GetFriendAreaCapacityShownOriginal(uint8_t area, FriendAreaCapacity *capacity, bool includePartner);
void GetFriendAreaCapacityOriginal(uint8_t area, FriendAreaCapacity *capacity, bool skipLeader, bool skipPartner);

_Static_assert(EXTRA_SPOT_SAVE_SIZE == RECORD_POKEMON_OFFSET + PACKED_POKEMON_SIZE, "The extra spot's record");

// The roster, with room for the extra spot. The game reaches it through gRecruitedPokemon.
Roster gRosterBlock;

static Pokemon *GetExtraSpot(void)
{
    return &gRecruitedPokemon->pokemon[EXTRA_ROSTER_INDEX];
}

// Replaces the game's function that gives the Friend Area of a roster spot. The spots are
// numbered through the areas in order, and the extra spot comes after all of them.
uint8_t FriendAreaOfRosterIndex(int32_t index)
{
    int32_t total = 0;
    int32_t area;

    if (index == EXTRA_ROSTER_INDEX) {
        return FRIEND_AREA_FRIGID_CAVERN;
    }
    for (area = 0; area < FRIEND_AREA_COUNT; area++) {
        total += gFriendAreaSettings[area].capacity;
        if (total > index) {
            return area;
        }
    }
    return 0;
}

// The game reports an area the player does not own as holding no Pokémon.
static bool HasExtraSpot(uint8_t area, const FriendAreaCapacity *capacity)
{
    return area == FRIEND_AREA_FRIGID_CAVERN && capacity->owned;
}

// Replaces the game's two capacity functions, so that Frigid Cavern holds the extra spot.
void GetFriendAreaCapacityShownWithExtraSpot(uint8_t area, FriendAreaCapacity *capacity, bool includePartner)
{
    const Pokemon *extra = GetExtraSpot();

    GetFriendAreaCapacityShownOriginal(area, capacity, includePartner);
    if (!HasExtraSpot(area, capacity)) {
        return;
    }
    capacity->maxPokemon++;
    if (!(extra->flags & POKEMON_FLAG_EXISTS)) {
        return;
    }
    // As in the game's count, the leader and an excluded partner take no spot.
    if (extra->isTeamLeader || (!includePartner && extra->joinedAt == JOINED_AT_PARTNER)) {
        capacity->maxPokemon--;
    } else {
        capacity->currentPokemon++;
    }
}

void GetFriendAreaCapacityWithExtraSpot(uint8_t area, FriendAreaCapacity *capacity, bool skipLeader, bool skipPartner)
{
    const Pokemon *extra = GetExtraSpot();

    GetFriendAreaCapacityOriginal(area, capacity, skipLeader, skipPartner);
    if (!HasExtraSpot(area, capacity)) {
        return;
    }
    capacity->maxPokemon++;
    if ((extra->flags & POKEMON_FLAG_EXISTS)
        && (!skipLeader || !extra->isTeamLeader)
        && (!skipPartner || extra->joinedAt != JOINED_AT_PARTNER)) {
        capacity->currentPokemon++;
    }
}

static void WriteBank(uint8_t *destination, uint32_t bank)
{
    destination[0] = bank;
    destination[1] = bank >> 8;
    destination[2] = bank >> 16;
}

static uint32_t ReadBank(const uint8_t *source)
{
    return source[0] | (source[1] << 8) | (source[2] << 16);
}

static void ClearExtraSpot(void)
{
    uint8_t *bytes = (uint8_t *)GetExtraSpot();
    uint32_t index;

    for (index = 0; index < sizeof(Pokemon); index++) {
        bytes[index] = 0;
    }
    SetBankedExp(EXTRA_ROSTER_INDEX, 0);
}

// The size of the last Pokémon packed for the record, which must fit its place in the save.
uint32_t gExtraSpotPackedSize;

void SaveExtraSpot(uint8_t *destination)
{
    Pokemon *extra = GetExtraSpot();
    DataSerializer serializer;
    uint32_t packed[PACKED_POKEMON_SIZE / 4 + 8] = {0};
    uint8_t flags = 0;
    int32_t index;

    for (index = 0; index < EXTRA_SPOT_SAVE_SIZE; index++) {
        destination[index] = 0;
    }
    destination[0] = RECORD_MAGIC & 0xFF;
    destination[1] = RECORD_MAGIC >> 8;
    if (extra->flags & POKEMON_FLAG_EXISTS) {
        flags |= RECORD_EXISTS;
        flags |= extra->flags & POKEMON_FLAG_ON_TEAM ? RECORD_ON_TEAM : 0;
        flags |= extra->isTeamLeader ? RECORD_LEADER : 0;
        flags |= extra->flags & POKEMON_FLAG_SHINY ? RECORD_SHINY : 0;
        WriteBank(destination + RECORD_BANK_OFFSET, GetBankedExp(EXTRA_ROSTER_INDEX));
        // Packed into a larger buffer first, so a size other than expected cannot spill.
        InitBitWriter(&serializer, (uint8_t *)packed, sizeof(packed));
        WritePoke1Bits(&serializer, extra);
        FinishBitSerializer(&serializer);
        gExtraSpotPackedSize = serializer.stream - (uint8_t *)packed;
        for (index = 0; index < PACKED_POKEMON_SIZE; index++) {
            destination[RECORD_POKEMON_OFFSET + index] = ((uint8_t *)packed)[index];
        }
    }
    destination[RECORD_FLAGS_OFFSET] = flags;
}

// A save without the record, from the original game or an earlier patch, leaves the spot empty.
void RestoreExtraSpot(uint8_t *source)
{
    Pokemon *extra = GetExtraSpot();
    DataSerializer serializer;
    bool hasRecord = (source[0] | (source[1] << 8)) == RECORD_MAGIC;
    uint8_t flags = hasRecord ? source[RECORD_FLAGS_OFFSET] : 0;

    ClearExtraSpot();
    if (!(flags & RECORD_EXISTS)) {
        return;
    }
    InitBitReader(&serializer, source + RECORD_POKEMON_OFFSET, PACKED_POKEMON_SIZE);
    ReadPoke1Bits(&serializer, extra);
    FinishBitSerializer(&serializer);
    if (!(extra->flags & POKEMON_FLAG_EXISTS) || extra->level > MAX_LEVEL
        || extra->species <= 0 || extra->species >= SPECIES_COUNT) {
        ClearExtraSpot();
        return;
    }
    extra->flags |= flags & RECORD_ON_TEAM ? POKEMON_FLAG_ON_TEAM : 0;
    extra->flags |= flags & RECORD_SHINY ? POKEMON_FLAG_SHINY : 0;
    extra->isTeamLeader = (flags & RECORD_LEADER) != 0;
    SetBankedExp(EXTRA_ROSTER_INDEX, ReadBank(source + RECORD_BANK_OFFSET));
}
