// Warns about missions that would be given up: at the stairs of a floor with an unfinished one, and
// in the offer to leave the dungeon after a finished one.

#include "job_warnings.h"

#define JOB_COUNT 8
#define JOB_TAKEN 6 // A finished job has another state
#define JOB_KIND_FIND_ITEM 3 // Not tied to a floor

#define DUNGEON_FOR_JOBS 2
#define ANSWER_YES 1

#define ACTION_NOTHING 0
#define ACTION_STAIRS 38

typedef struct Job
{
    uint8_t state;
    uint8_t kind;
    uint8_t unk2[2];
    uint8_t dungeonId;
    uint8_t floor;
} Job;

extern int32_t gFormatArgs[];

const Job *GetJob(uint8_t index);
void ShowStairsMenu(Entity *entity);
int32_t DisplayDungeonYesNoMessage(const void *speaker, const char *text, bool startsAtYes);

static int32_t CountUnfinishedJobs(int32_t firstFloor, int32_t lastFloor)
{
    int32_t count = 0;

    for (int32_t index = 0; index < JOB_COUNT; index++) {
        const Job *job = GetJob(index);

        if (job->state == JOB_TAKEN
            && job->kind != JOB_KIND_FIND_ITEM
            && job->dungeonId == gDungeon->dungeonId
            && job->floor >= firstFloor
            && job->floor <= lastFloor) {
            count++;
        }
    }
    return count;
}

// A friend's rescue has no warning, as its floor has the Rescue Point in place of the stairs.
static bool HasUnfinishedJobOnFloor(void)
{
    return gDungeon->missionKind == DUNGEON_FOR_JOBS
        && CountUnfinishedJobs(gDungeon->floor, gDungeon->floor) != 0;
}

void ShowStairsMenuWithWarning(Entity *entity)
{
    static const char question[] = "Your mission on this floor isn~27t done.\nLeave anyway?";
    ActionContainer *action = &entity->info->action;

    ShowStairsMenu(entity);
    if (action->id == ACTION_STAIRS
        && HasUnfinishedJobOnFloor()
        && DisplayDungeonYesNoMessage(NULL, question, false) != ANSWER_YES) {
        SetMonsterActionFields(action, ACTION_NOTHING);
    }
}

// Asks in place of the game's own first question after a finished mission.
int32_t AskToLeaveAfterJob(const void *speaker, const char *text, bool startsAtYes)
{
    int32_t jobsAhead = CountUnfinishedJobs(gDungeon->floor, UINT8_MAX);

    gFormatArgs[0] = jobsAhead;
    if (jobsAhead == 0) {
        text = "A mission has been completed!\nYou have no more missions ahead.\nWould you like to leave now?";
    }
    else if (jobsAhead == 1) {
        text = "A mission has been completed!\nYou have 1 more mission ahead.\nWould you like to leave now?";
    }
    else {
        text = "A mission has been completed!\nYou have $d0 more missions ahead.\nWould you like to leave now?";
    }
    return DisplayDungeonYesNoMessage(speaker, text, startsAtYes);
}
