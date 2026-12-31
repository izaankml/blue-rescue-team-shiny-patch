// Lets a job be deleted from the mailbox. The game deletes a job only once it was accepted.

#include "mailbox.h"

#define MAIL_KIND_NEWS 1
#define ACTION_DELETE 10 // Follows the game's own actions
#define DELETE_ENTRY 1 // Between Accept and Info

#define ANSWER_YES 4
#define ANSWER_NO 5
#define QUESTION_FLAGS 0x300 // As the game's own yes or no questions

extern char gFormatBuffer_Monsters[];

void ListMailActions(void);
void HandleMailActionMenu(void);
const Mail *GetMail(uint8_t index);
void ClearMail(uint8_t index);
void FillMailboxGaps(void);
bool IsMailboxEmpty(void);
void CloseMailList(void);
void CopyCyanMonsterNameToBuffer(char *buffer, int32_t species);

static const MenuItem sAnswers[] = {
    {"Yes", ANSWER_YES},
    {"No", ANSWER_NO},
    {NULL, MENU_ACTION_CANCEL},
};

void ListMailActionsWithDelete(void)
{
    ListMailActions();
    if (GetMail(gMailbox->mailIndex)->kind == MAIL_KIND_NEWS) {
        return;
    }
    for (int32_t index = MAILBOX_MAX_ENTRIES - 1; index > DELETE_ENTRY; index--) {
        gMailbox->items[index] = gMailbox->items[index - 1];
    }
    gMailbox->items[DELETE_ENTRY] = (MenuItem){"Delete", ACTION_DELETE};
}

void UpdateMailActionMenu(void)
{
    HandleMailActionMenu();
    // The game notes the chosen action and does nothing for one it doesn't know.
    if (gMailbox->selectedMailAction != ACTION_DELETE) {
        return;
    }
    gMailbox->selectedMailAction = 0;
    SetMailboxState(MAILBOX_STATE_CONFIRM_DELETE);
    CopyCyanMonsterNameToBuffer(gFormatBuffer_Monsters, GetMail(gMailbox->mailIndex)->clientSpecies);
    OpenMenuDialogue("#+Delete the job from\n#+$m0?", 0, ANSWER_NO, sAnswers, NULL, 3, 0, NULL, QUESTION_FLAGS);
}

static void DeleteMail(void)
{
    ClearMail(gMailbox->mailIndex);
    FillMailboxGaps();
    if (IsMailboxEmpty()) {
        CloseMailList();
        SetMailboxState(MAILBOX_STATE_MAIN);
    }
    else {
        SetMailboxState(MAILBOX_STATE_LIST_AGAIN);
    }
}

// Runs for a state that the mailbox doesn't know. Returns 0 to go on, or the state that ends it.
int32_t UpdateMailDeletion(void)
{
    int32_t answer;

    if (gMailbox->state != MAILBOX_STATE_CONFIRM_DELETE) {
        return MAILBOX_STATE_EXIT;
    }
    if (UpdateMenuDialogue(&answer) != 0) {
        return 0;
    }
    if (answer == ANSWER_YES) {
        DeleteMail();
    }
    else {
        SetMailboxState(MAILBOX_STATE_LIST_AGAIN);
    }
    return 0;
}
