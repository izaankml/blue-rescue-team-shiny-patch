#ifndef SUMMARY_H
#define SUMMARY_H

#include "menu.h"
#include "roster.h"

#define SUMMARY_NAME_LENGTH 20
#define SHOWN_STATUSES 8

enum SummaryTab
{
    SUMMARY_TAB_NONE,
    SUMMARY_TAB_STATUS,
    SUMMARY_TAB_STATS,
    SUMMARY_TAB_FEATURES,
    SUMMARY_TAB_IQ,
    SUMMARY_TAB_INFO,
};

// What a summary shows. The original game leaves isShiny unused.
typedef struct SummaryInfo
{
    int16_t species;
    char name[SUMMARY_NAME_LENGTH];
    uint8_t types[2];
    uint8_t abilities[2];
    uint8_t unk1A[6];
    int32_t hp;
    int32_t maxHp;
    int32_t level;
    int32_t exp;
    uint8_t unk30[9];
    bool isShiny;
    int16_t iq;
    int16_t firstIQSkill;
    uint8_t unk3E[3];
    uint8_t iqSkillFlags[3];
    uint8_t unk44[2];
    int16_t firstStatus; // How far the status problems are scrolled
    uint8_t unk48[0xC];
} SummaryInfo;

// What the open tab lists, with one entry more than it has room for
typedef struct SummaryTabContents
{
    uint8_t iqSkills[9];
    int32_t statuses[SHOWN_STATUSES + 1];
} SummaryTabContents;

_Static_assert(offsetof(SummaryInfo, isShiny) == 0x39, "SummaryInfo.isShiny");
_Static_assert(offsetof(SummaryInfo, iq) == 0x3A, "SummaryInfo.iq");
_Static_assert(offsetof(SummaryInfo, iqSkillFlags) == 0x41, "SummaryInfo.iqSkillFlags");
_Static_assert(offsetof(SummaryInfo, firstStatus) == 0x46, "SummaryInfo.firstStatus");
_Static_assert(sizeof(SummaryInfo) == 0x54, "SummaryInfo");
_Static_assert(offsetof(SummaryTabContents, statuses) == 0xC, "SummaryTabContents.statuses");
_Static_assert(sizeof(SummaryTabContents) == 0x30, "SummaryTabContents");

void ShowPokemonSummaryWindow(
    int32_t tab, int32_t tabIndex, const SummaryInfo *summary, SummaryTabContents *contents, int32_t windowId
);
void SetSummaryInfoWithColors(SummaryInfo *summary, const Pokemon *pokemon, bool unlockedEvolutions);
void SetSummaryInfoFromEntityWithColors(SummaryInfo *summary, const Entity *entity);

// A window beside the summary, with the species and the name
extern const WindowTemplate gSummaryNameWindow;
void PrintSummaryName(const SummaryInfo *summary, int32_t windowId);

#endif // SUMMARY_H
