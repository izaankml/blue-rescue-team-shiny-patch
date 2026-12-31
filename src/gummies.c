// Lets the team eat a Gummi from the item list of the town's main menu. The game does so only from
// the menu of one Pokémon, whose own steps are used for the Pokémon that is chosen here.

#include "gummies.h"
#include "roster.h"
#include "toolbox.h"

#define QUESTION_FLAGS 0x300 // As the game's own yes or no questions
#define NAME_LENGTH 40
#define NAME_BUFFER_SIZE 80

enum ItemListState
{
    ITEM_LIST_AGAIN = 1,
    ITEM_LIST_CLOSED = 22,
    // The game's own states end at 22.
    ITEM_LIST_CHOOSE_EATER,
};

enum ItemListAction
{
    ACTION_CANCEL = 1,
    ACTION_FIRST_EATER = 4,
    ACTION_EAT = 8, // Follows the game's own actions
};

enum NameColor
{
    NAME_YELLOW = 6,
    NAME_WHITE = 7,
};

typedef struct TownItemList
{
    int32_t state;
    uint8_t unk4[0x44];
    Pokemon *pokemon; // Whose menu the list belongs to, or NULL from the main menu
    int32_t itemIndex;
    Item item;
    uint8_t unk53[0x99];
    int32_t chosenAction; // Where the cursor starts
    MenuItem actions[8];
} TownItemList;

_Static_assert(offsetof(TownItemList, pokemon) == 0x48, "TownItemList.pokemon");
_Static_assert(offsetof(TownItemList, actions) == 0xF0, "TownItemList.actions");

extern TownItemList *gTownItemList;
extern char gFormatBuffer_Monsters[];
extern char gFormatBuffer_Items[];

void ListItemActions(void);
void ChooseItemAction(MenuInput *menu, int32_t *action);
void UpdateItemListMessage(void);
void SetItemListState(int32_t state);
void CloseItemList(void);
void EatGummiOriginal(void);
void WritePokemonName(char *buffer, const Pokemon *pokemon, int32_t color);
bool IsGummiItem(uint8_t itemId);

static Pokemon *sEaters[MAX_TEAM_MEMBERS];
static char sNames[MAX_TEAM_MEMBERS][NAME_LENGTH];
static MenuItem sChoices[MAX_TEAM_MEMBERS + 1];
static bool sIsEatingFromList;

void ListItemActionsWithEat(void)
{
    ListItemActions();
    if (gTownItemList->pokemon != NULL || !IsGummiItem(gTownItemList->item.id)) {
        return;
    }
    for (int32_t index = 6; index >= 0; index--) {
        gTownItemList->actions[index + 1] = gTownItemList->actions[index];
    }
    gTownItemList->actions[0] = (MenuItem){"Eat", ACTION_EAT};
    gTownItemList->chosenAction = ACTION_EAT;
}

static int32_t FindEaters(void)
{
    int32_t count = 0;

    for (int32_t index = 0; index < ROSTER_SIZE; index++) {
        Pokemon *pokemon = &gRecruitedPokemon->pokemon[index];

        if (!(pokemon->flags & POKEMON_FLAG_EXISTS) || count == MAX_TEAM_MEMBERS) {
            continue;
        }
        if (pokemon->isTeamLeader) {
            // The leader comes first, as in the game's own lists.
            for (int32_t place = count; place > 0; place--) {
                sEaters[place] = sEaters[place - 1];
            }
            sEaters[0] = pokemon;
            count++;
        }
        else if (pokemon->flags & POKEMON_FLAG_ON_TEAM) {
            sEaters[count++] = pokemon;
        }
    }
    return count;
}

static void Eat(Pokemon *eater)
{
    gTownItemList->pokemon = eater;
    sIsEatingFromList = true;
    WritePokemonName(gFormatBuffer_Monsters, eater, NAME_WHITE);
    WritePokemonName(&gFormatBuffer_Monsters[NAME_BUFFER_SIZE], eater, NAME_YELLOW);
    EatGummiOriginal();
}

static void AskWhoEats(int32_t eaterCount)
{
    for (int32_t index = 0; index < eaterCount; index++) {
        WritePokemonName(sNames[index], sEaters[index], NAME_WHITE);
        sChoices[index] = (MenuItem){sNames[index], ACTION_FIRST_EATER + index};
    }
    sChoices[eaterCount] = (MenuItem){NULL, MENU_ACTION_CANCEL};
    SetItemListState(ITEM_LIST_CHOOSE_EATER);
    WriteTownItemName(gFormatBuffer_Items, &gTownItemList->item, NULL);
    OpenMenuDialogue("#+Who will eat the\n#+$i0?", 0, ACTION_FIRST_EATER, sChoices, NULL, 3, 0, NULL, QUESTION_FLAGS);
}

void ChooseItemActionWithEat(MenuInput *menu, int32_t *action)
{
    int32_t eaterCount;

    ChooseItemAction(menu, action);
    if (*action != ACTION_EAT) {
        return;
    }
    // The game's own menu has nothing left to do.
    *action = 0;
    SetListTouchInput(false);
    eaterCount = FindEaters();
    if (eaterCount == 1) {
        Eat(sEaters[0]);
    }
    else {
        AskWhoEats(eaterCount);
    }
}

void UpdateItemListDialogue(void)
{
    int32_t answer;

    if (gTownItemList->state != ITEM_LIST_CHOOSE_EATER) {
        UpdateItemListMessage();
        return;
    }
    if (UpdateMenuDialogue(&answer) != 0) {
        return;
    }
    if (answer >= ACTION_FIRST_EATER) {
        Eat(sEaters[answer - ACTION_FIRST_EATER]);
    }
    else {
        SetItemListState(ITEM_LIST_AGAIN);
    }
}

// Goes back to the list after a meal, for as long as it has items.
void CloseItemListAfterEating(void)
{
    if (gTownItemList->state == ITEM_LIST_CHOOSE_EATER) {
        return;
    }
    if (sIsEatingFromList) {
        sIsEatingFromList = false;
        gTownItemList->pokemon = NULL;
        if (GetNumberOfFilledInventorySlots() != 0) {
            SetItemListState(ITEM_LIST_AGAIN);
            return;
        }
    }
    CloseItemList();
}
