// Lets a Pokémon join a team of four, as in Explorers of Sky. The player chooses who goes home, the
// newcomer or an ally, and both stay recruited.

#include "dungeon_menu.h"
#include "full_team.h"
#include "menu.h"
#include "recruiting.h"

#define EXIT_WENT_AWAY 541
#define MENU_FRAME_ACTION 55

extern MenuInput gDungeonMenu;
extern char gFormatBuffer_Items[];
extern char gFormatBuffer_Monsters[];

void DungeonShowWindows(const WindowTemplates *templates, bool clearFirst);
void ResetDungeonWindows(int32_t kind, const char *name);
int32_t DisplayDungeonYesNoMessage(const void *speaker, const char *text, bool defaultYes); // 1 for yes
void CopyCyanMonsterNameToBuffer(char *buffer, int32_t species);
void FormatTeamMemberName(char *buffer, const DungeonMon *member, int32_t mode);
void WriteItemName(char *buffer, const Item *item);
void HandleFaint(Entity *entity, int32_t exitReason, Entity *by);
void GrantGainedExp(Entity *recipient);
bool AddItemToInventory(const Item *item); // Returns true when the Toolbox is full
void SpawnDroppedItem(Entity *entity, const Position *position, Item *item);
void AddToTeamMoney(int32_t amount);
int32_t GetMoneyValue(const Item *item);

static const char sTeamIsFullText[] = "Your team is full.\nChoose who goes home.";
static const char sSendHomeText[] = "Send $m0 home?";
static const char sWentHomeText[] = "$m0 went home.";
static const char sItemKeptText[] = "The $i0 went into the Toolbox.";

static const WindowHeader sMenuHeader = {.count = 1, .width = 13};

bool IsTeamFull(void)
{
    int32_t slot;

    for (slot = 0; slot < MAX_TEAM_MEMBERS; slot++) {
        if (!(gRecruitedPokemon->dungeonTeam[slot].flags & POKEMON_FLAG_EXISTS)) {
            return false;
        }
    }
    return true;
}

bool MayJoinFullTeam(const Entity *newcomer)
{
    const EntityInfo *info = newcomer->info;

    return HasPlaceAtHome(info->id, (info->visualFlags & VISUAL_FLAG_SHINY) != 0);
}

static DungeonMon *GetTeamEntry(const Entity *member)
{
    return &gRecruitedPokemon->dungeonTeam[member->info->teamIndex];
}

// Follows the game's own rules for sending a member home. A member that joined on this run also
// needs a place in its Friend Area.
static bool CanGoHome(const Entity *member)
{
    const EntityInfo *info = member->info;
    const DungeonMon *entry = GetTeamEntry(member);

    if (info->isTeamLeader || info->joinedAt == JOINED_AT_CLIENT || info->joinedAt == JOINED_AT_GUEST
        || entry->rosterIndex >= ROSTER_SIZE
        || (info->joinedAt == JOINED_AT_PARTNER && !gDungeon->canChangeLeader)) {
        return false;
    }
    return entry->rosterIndex >= 0 || HasPlaceAtHome(entry->species, false);
}

// The newcomer, as NULL, comes before the allies.
static int32_t ListChoices(Entity **choices)
{
    int32_t count = 0;
    int32_t index;

    choices[count++] = NULL;
    for (index = 0; index < MAX_TEAM_MEMBERS; index++) {
        Entity *member = gDungeon->teamPokemon[index];

        if (EntityIsValid(member) && CanGoHome(member)) {
            choices[count++] = member;
        }
    }
    return count;
}

static void FormatChoiceName(const Entity *choice, int32_t newcomerSpecies)
{
    if (choice == NULL) {
        CopyCyanMonsterNameToBuffer(gFormatBuffer_Monsters, newcomerSpecies);
    }
    else {
        FormatTeamMemberName(gFormatBuffer_Monsters, GetTeamEntry(choice), 0);
    }
}

static void DrawChoices(Entity *const *choices, int32_t count, int32_t selected, int32_t newcomerSpecies)
{
    WindowTemplates windows;
    int32_t height = CalcEntriesTotalHeight(count, MENU_ENTRY_HEIGHT) + 2;
    int32_t index;

    for (index = 0; index < MAX_WINDOWS; index++) {
        windows.id[index] = (WindowTemplate){.type = WINDOW_TYPE_NORMAL};
    }
    windows.id[0] = (WindowTemplate){
        .type = WINDOW_TYPE_WITH_HEADER,
        .pos = {2, 2},
        .width = 18,
        .height = height,
        .totalHeight = height,
        .header = &sMenuHeader,
    };
    DungeonShowWindows(&windows, true);
    CreateMenuOnWindow(&gDungeonMenu, count, count, 0);
    gDungeonMenu.menuIndex = selected;

    BeginWindowText(0);
    PrintFormattedStringOnWindow(16, 0, "Who goes home?", 0, '\0');
    for (index = 0; index < count; index++) {
        FormatChoiceName(choices[index], newcomerSpecies);
        PrintFormattedStringOnWindow(
            8, GetMenuEntryYCoord(&gDungeonMenu, index), choices[index] == NULL ? "$m0 (new)" : "$m0", 0, '\0'
        );
    }
    EndWindowText(0);
}

// Backing out chooses the newcomer, which leaves the team as it is.
static int32_t RunChoiceMenu(void)
{
    while (true) {
        AddMenuCursorSprite(&gDungeonMenu);
        DungeonRunFrameActions(MENU_FRAME_ACTION);
        if (gRealInputs.repeated & BUTTON_DOWN) {
            PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
            MoveMenuCursorDownWrapAround(&gDungeonMenu, true);
        }
        if (gRealInputs.repeated & BUTTON_UP) {
            PlayMenuSoundEffect(MENU_SOUND_NAVIGATE);
            MoveMenuCursorUpWrapAround(&gDungeonMenu, true);
        }
        if ((gRealInputs.pressed & BUTTON_A) || gDungeonMenu.touchScreen.accept) {
            PlayMenuSoundEffect(MENU_SOUND_ACCEPT);
            return gDungeonMenu.menuIndex;
        }
        if ((gRealInputs.pressed & BUTTON_B) || gDungeonMenu.touchScreen.back) {
            PlayMenuSoundEffect(MENU_SOUND_BACK);
            return 0;
        }
    }
}

static Entity *AskWhoGoesHome(Entity *const *choices, int32_t count, int32_t newcomerSpecies)
{
    int32_t selected = 0;

    DisplayDungeonMessage(NULL, sTeamIsFullText, true);
    do {
        DrawChoices(choices, count, selected, newcomerSpecies);
        selected = RunChoiceMenu();
        AddMenuCursorSprite(&gDungeonMenu);
        DungeonRunFrameActions(MENU_FRAME_ACTION);
        ResetDungeonWindows(0, NULL);
        FormatChoiceName(choices[selected], newcomerSpecies);
    } while (DisplayDungeonYesNoMessage(NULL, sSendHomeText, choices[selected] == NULL) != 1);
    return choices[selected];
}

// The game would lose the item of a Pokémon that goes home from a dungeon.
static void KeepHeldItem(Entity *recruiter, Item *heldItem, Position position)
{
    Item kept = *heldItem;

    *heldItem = (Item){0};
    if (!(kept.flags & ITEM_FLAG_EXISTS)) {
        return;
    }
    if (kept.id == ITEM_POKE) {
        AddToTeamMoney(GetMoneyValue(&kept));
    }
    else if (AddItemToInventory(&kept)) {
        SpawnDroppedItem(recruiter, &position, &kept);
    }
    else {
        WriteItemName(gFormatBuffer_Items, &kept);
        LogMessageWithPopupCheckUser(recruiter, sItemKeptText);
    }
}

// The game hands out exp at the end of the turn, after the member has left. The others wait for theirs.
static void GrantExpBeforeLeaving(Entity *recruiter, Entity *member)
{
    uint32_t exp[MAX_DUNGEON_POKEMON] = {0};
    int32_t index;

    if (member->info->expGainedInTurn == 0) {
        return;
    }
    for (index = 0; index < MAX_DUNGEON_POKEMON; index++) {
        Entity *entity = gDungeon->allPokemon[index];

        if (entity != member && EntityIsValid(entity)) {
            exp[index] = entity->info->expGainedInTurn;
            entity->info->expGainedInTurn = 0;
        }
    }
    gDungeon->expGained = true;
    GrantGainedExp(recruiter);
    for (index = 0; index < MAX_DUNGEON_POKEMON; index++) {
        if (exp[index] != 0) {
            gDungeon->allPokemon[index]->info->expGainedInTurn = exp[index];
            gDungeon->expGained = true;
        }
    }
}

static int32_t SendMemberHome(Entity *recruiter, Entity *member)
{
    DungeonMon *entry = GetTeamEntry(member);

    GrantExpBeforeLeaving(recruiter, member);
    KeepHeldItem(recruiter, &member->info->heldItem, (Position){member->posX, member->posY});
    KeepMemberAtHome(entry);
    HandleFaint(member, EXIT_WENT_AWAY, NULL);
    FormatTeamMemberName(gFormatBuffer_Monsters, entry, 0);
    LogMessageWithPopupCheckUser(recruiter, sWentHomeText);
    return entry - gRecruitedPokemon->dungeonTeam;
}

int32_t MakeRoomOnTeam(Entity *recruiter, RecruitInfo *newcomer)
{
    Entity *choices[MAX_TEAM_MEMBERS + 1];
    Entity *leaving = NULL;
    int32_t count;

    if (!HasRoomToJoinFullTeam(recruiter, newcomer->species, newcomer->isShiny)) {
        return TEAM_SLOT_NONE;
    }
    count = ListChoices(choices);
    if (count > 1) {
        leaving = AskWhoGoesHome(choices, count, newcomer->species);
    }
    if (leaving != NULL) {
        return SendMemberHome(recruiter, leaving);
    }
    KeepHeldItem(recruiter, &newcomer->heldItem, (Position){newcomer->posX, newcomer->posY});
    SendNewcomerHome();
    return MAX_TEAM_MEMBERS;
}
