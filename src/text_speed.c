// The text speed setting, and messages about levels and tactics that need their own button press.

#include "menu.h"
#include "settings.h"
#include "text_speed.h"

#define FAST_LETTERS_PER_FRAME 2
// How long a page stays at the faster speeds while B is held
#define HELD_PAGE_FRAMES 30

enum MessageFlag
{
    MESSAGE_FLAG_WAIT = 1 << 0,
    MESSAGE_FLAG_TIMED = 1 << 1, // Closes by itself, in step with a scene
    MESSAGE_FLAG_INSTANT = 1 << 5,
};

extern uint16_t gMessageFlags;
extern bool gIsMessageInstant;
extern int32_t gMessageLettersPerFrame;
extern const char *gMessageTextLeft;
extern uint8_t gMessagePageFrames; // Since the page began to wait

void UnpressButtons(void);
void DisplayDungeonLoggableMessage(Entity *entity, const char *text); // Waits for a press
void GrantGainedExpOriginal(Entity *recipient);
void LevelUpTargetOriginal(Entity *user, Entity *target, int32_t levels, bool showMessages, bool showStats);

static bool sIsFaster;
static bool sNeedsNewPress;

void ForgetPressesAndSetTextSpeed(void)
{
    UnpressButtons();
    sIsFaster = gSettings.textSpeed != TEXT_SPEED_NORMAL && !(gMessageFlags & (MESSAGE_FLAG_TIMED | MESSAGE_FLAG_INSTANT));
    if (!sIsFaster) {
        return;
    }
    if (gSettings.textSpeed == TEXT_SPEED_FAST) {
        gMessageLettersPerFrame = FAST_LETTERS_PER_FRAME;
    }
    else {
        gIsMessageInstant = true;
    }
}

// Some messages turn their pages without a press and leave time to read only through the slow text.
uint16_t GetMessageWaitFlags(void)
{
    if (sIsFaster && *gMessageTextLeft != '\0') {
        return gMessageFlags | MESSAGE_FLAG_WAIT;
    }
    return gMessageFlags;
}

bool MayHeldButtonTurnPage(void)
{
    return !sNeedsNewPress && (!sIsFaster || gMessagePageFrames >= HELD_PAGE_FRAMES);
}

void GrantGainedExpWithPresses(Entity *recipient)
{
    sNeedsNewPress = true;
    GrantGainedExpOriginal(recipient);
    sNeedsNewPress = false;
}

void LevelUpTargetWithPresses(Entity *user, Entity *target, int32_t levels, bool showMessages, bool showStats)
{
    sNeedsNewPress = true;
    LevelUpTargetOriginal(user, target, levels, showMessages, showStats);
    sNeedsNewPress = false;
}

void ShowNewTactic(Entity *user, Entity *target, const char *text)
{
    (void)user;
    DisplayDungeonLoggableMessage(target, text);
}
