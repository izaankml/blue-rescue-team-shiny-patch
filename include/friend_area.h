#ifndef FRIEND_AREA_H
#define FRIEND_AREA_H

#include <stdbool.h>
#include <stdint.h>

#define FRIEND_AREA_COUNT 58
#define FRIEND_AREA_FRIGID_CAVERN 48

typedef struct FriendAreaCapacity
{
    int16_t maxPokemon;
    int16_t currentPokemon;
    bool owned;
    int32_t firstRosterIndex;
} FriendAreaCapacity;

typedef struct FriendAreaSettings
{
    int16_t capacity;
    uint8_t unk2[6];
} FriendAreaSettings;

extern const FriendAreaSettings gFriendAreaSettings[FRIEND_AREA_COUNT];

uint8_t GetFriendArea(int32_t species);
bool IsFriendAreaOwned(uint8_t area);
// The game's count of an area's Pokémon, optionally leaving out the leader and the partner.
void GetFriendAreaCapacity(uint8_t area, FriendAreaCapacity *capacity, bool skipLeader, bool skipPartner);
// The game's count of an area's Pokémon for its menus, where the leader, and the partner
// unless included, take no spot.
void GetFriendAreaCapacityShown(uint8_t area, FriendAreaCapacity *capacity, bool includePartner);
void ListFriendAreaPokemon(uint8_t area, uint16_t *rosterIndexes, bool includeLeader, bool includePartner);
void WriteFriendAreaName(char *buffer, uint8_t area, bool colored);

#endif // FRIEND_AREA_H
