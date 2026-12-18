// Offers the Name entry of the friend list for every Pokémon in a Friend Area, as the Red patch does.
// The original game offers it only for a Shedinja that has not been named, and the naming screen works
// for any Pokémon.

#include "rename.h"

#define MONSTER_SHEDINJA 317
#define FRIEND_LIST_TEAM 0 // The other modes list the Pokémon in Friend Areas

typedef struct FriendListMenu
{
    int32_t mode;
} FriendListMenu;

extern FriendListMenu *gFriendListMenu;

// Whether the Pokémon still has its species' name.
bool HasSpeciesName(const Pokemon *pokemon);

const char gRenameEntryText[] = "Rename";

bool CanRenameFriend(const Pokemon *pokemon)
{
    if (gFriendListMenu->mode != FRIEND_LIST_TEAM) {
        return true;
    }
    return pokemon->species == MONSTER_SHEDINJA && HasSpeciesName(pokemon);
}
