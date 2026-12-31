// Lists IQ skills in groups, with a divider between them. Skills of one group switch each other off.

#include "iq_skills.h"
#include "roster.h"

#define DIVIDER_HEIGHT 3
#define DIVIDER_X 8
#define DIVIDER_OFFSET -2
#define TOWN_DIVIDER_WIDTH 112

// The town's list of IQ skills
typedef struct TownIQList
{
    int16_t rosterIndex;
    Pokemon *pokemon;
    uint8_t skills[IQ_SKILL_SLOTS];
    int32_t slotCount;
    MenuInput menu;
} TownIQList;

_Static_assert(offsetof(TownIQList, menu) == 0x24, "TownIQList.menu");

extern TownIQList *gTownIQList;
extern const int32_t gIQSkillGroups[IQ_SKILL_SLOTS];

int32_t GetNumAvailableIQSkills(uint8_t *skills, int32_t iq);
void ResetUnusedInputStruct(void);
void MemoryFree(void *memory);

// The menu whose entries make room for dividers, and the dividers above each of them
static const MenuInput *sSpacedMenu;
static uint8_t sDividersAbove[IQ_SKILLS_PER_PAGE];

int32_t ListGroupedIQSkills(uint8_t *skills, int32_t iq)
{
    uint8_t available[IQ_SKILL_SLOTS];
    int32_t availableCount = GetNumAvailableIQSkills(available, iq);
    int32_t slot = 0;

    for (int32_t index = 0; index < IQ_SKILL_SLOTS; index++) {
        skills[index] = 0;
    }
    for (int32_t first = 0; first < availableCount; first++) {
        int32_t group = gIQSkillGroups[available[first]];
        int32_t groupSize = 0;
        bool isListed = false;

        for (int32_t index = 0; index < availableCount; index++) {
            if (gIQSkillGroups[available[index]] == group) {
                isListed |= index < first;
                groupSize++;
            }
        }
        if (isListed) {
            continue;
        }
        if (slot % IQ_SKILLS_PER_PAGE + groupSize > IQ_SKILLS_PER_PAGE) {
            slot += IQ_SKILLS_PER_PAGE - slot % IQ_SKILLS_PER_PAGE;
        }
        for (int32_t index = first; index < availableCount; index++) {
            if (gIQSkillGroups[available[index]] == group && slot < IQ_SKILL_SLOTS) {
                skills[slot++] = available[index];
            }
        }
    }
    return slot;
}

int32_t SpaceOutIQPage(MenuInput *menu, const uint8_t *pageSkills)
{
    int32_t skillCount = 0;

    sDividersAbove[0] = 0;
    while (skillCount < IQ_SKILLS_PER_PAGE && pageSkills[skillCount] != 0) {
        if (skillCount != 0) {
            bool startsGroup = gIQSkillGroups[pageSkills[skillCount]] != gIQSkillGroups[pageSkills[skillCount - 1]];

            sDividersAbove[skillCount] = sDividersAbove[skillCount - 1] + startsGroup;
        }
        skillCount++;
    }
    menu->currPageEntries = skillCount;
    if (menu->menuIndex >= skillCount) {
        menu->menuIndex = skillCount == 0 ? 0 : skillCount - 1;
    }
    sSpacedMenu = menu;
    return skillCount;
}

void StopSpacingOutIQPage(void)
{
    sSpacedMenu = NULL;
}

int32_t GetIQPageHeight(int32_t skillCount)
{
    int32_t dividerCount = skillCount == 0 ? 0 : sDividersAbove[skillCount - 1];

    return CalcEntriesTotalHeight(skillCount * MENU_ENTRY_HEIGHT + dividerCount * DIVIDER_HEIGHT, 1);
}

// The cursor, taps, and the text all ask this function where an entry is.
int32_t GetSpacedMenuEntryY(const MenuInput *menu, int32_t entry)
{
    int32_t y = menu->firstEntryY + entry * menu->entryHeight / 256;

    if (menu == sSpacedMenu && entry >= 0 && entry < IQ_SKILLS_PER_PAGE) {
        y += sDividersAbove[entry] * DIVIDER_HEIGHT;
    }
    return y;
}

int32_t DrawIQDivider(MenuInput *menu, int32_t entry, int32_t width)
{
    int32_t y = GetMenuEntryYCoord(menu, entry);

    if (entry != 0 && sDividersAbove[entry] != sDividersAbove[entry - 1]) {
        AddDoubleUnderScoreHighlight(menu->windowId, DIVIDER_X, y + DIVIDER_OFFSET, width, COLOR_WHITE);
    }
    return y;
}

// Runs before the town's list is fitted to its page.
void PrepareTownIQPage(void)
{
    MenuInput *menu = &gTownIQList->menu;

    SpaceOutIQPage(menu, &gTownIQList->skills[menu->currPage * IQ_SKILLS_PER_PAGE]);
    ResetUnusedInputStruct();
}

int32_t DrawTownIQDivider(MenuInput *menu, int32_t entry)
{
    return DrawIQDivider(menu, entry, TOWN_DIVIDER_WIDTH);
}

void FreeTownIQList(void *list)
{
    StopSpacingOutIQPage();
    MemoryFree(list);
}
