#ifndef MAILBOX_H
#define MAILBOX_H

#include "menu.h"

#define MAILBOX_MAX_ENTRIES 8

enum MailboxState
{
    MAILBOX_STATE_MAIN = 1,
    MAILBOX_STATE_EXIT = 3,
    MAILBOX_STATE_LIST_AGAIN = 5,
    // The game's own states end at 11.
    MAILBOX_STATE_CONFIRM_DELETE = 12,
};

typedef struct Mail
{
    uint8_t kind;
    uint8_t unk1[0xB];
    int16_t clientSpecies;
} Mail;

typedef struct Mailbox
{
    int32_t state;
    uint8_t unk4[4];
    uint8_t mailIndex;
    uint8_t unk9[0x5B];
    int32_t selectedAction; // In the main menu
    int32_t selectedMailAction;
    uint8_t unk6C[0x4C];
    MenuItem items[MAILBOX_MAX_ENTRIES];
    uint16_t isDisabled[MAILBOX_MAX_ENTRIES];
} Mailbox;

_Static_assert(offsetof(Mail, clientSpecies) == 0xC, "Mail.clientSpecies");
_Static_assert(offsetof(Mailbox, mailIndex) == 0x8, "Mailbox.mailIndex");
_Static_assert(offsetof(Mailbox, selectedAction) == 0x64, "Mailbox.selectedAction");
_Static_assert(offsetof(Mailbox, selectedMailAction) == 0x68, "Mailbox.selectedMailAction");
_Static_assert(offsetof(Mailbox, items) == 0xB8, "Mailbox.items");
_Static_assert(offsetof(Mailbox, isDisabled) == 0xF8, "Mailbox.isDisabled");

extern Mailbox *gMailbox;

void SetMailboxState(int32_t state);

void ListMailActionsWithDelete(void);
void UpdateMailActionMenu(void);
int32_t UpdateMailDeletion(void);

#endif // MAILBOX_H
