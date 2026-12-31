#ifndef JOB_WARNINGS_H
#define JOB_WARNINGS_H

#include "dungeon.h"

void ShowStairsMenuWithWarning(Entity *entity);
int32_t AskToLeaveAfterJob(const void *speaker, const char *text, bool startsAtYes);

#endif // JOB_WARNINGS_H
