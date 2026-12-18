// Offers the patch's settings at the start of a new game, then the choice between picking the hero and
// taking the personality quiz.

#include "ground_settings.h"
#include "new_game_setup.h"
#include "quiz_background.h"
#include "settings.h"
#include "settings_menu.h"
#include "starter_choice.h"

#define LIST_END_ACTION -1
#define QUIZ_DIALOGUE_FLAGS 0x101

enum SetupStep
{
    SETUP_ASK,
    SETUP_AWAIT_ANSWER,
    SETUP_SETTINGS,
    SETUP_AWAIT_STARTER_ANSWER,
    SETUP_CHOOSE_HERO,
    SETUP_DONE,
};

enum SetupAnswer
{
    ANSWER_SET_OPTIONS,
    ANSWER_USE_DEFAULTS,
};

enum StarterAnswer
{
    ANSWER_PICK_HERO,
    ANSWER_TAKE_QUIZ,
};

void ResetQuiz(void);
void AskQuizQuestion(void);
void OpenMenuDialogue(
    const char *text, int32_t unk1, int32_t defaultAction, const MenuItem *items, const uint16_t *disabledItems,
    int32_t unk5, int32_t unk6, const void *portrait, uint16_t flags
);
// Returns 0 once the player has answered.
int32_t UpdateMenuDialogue(int32_t *chosenAction);

static const MenuItem sAnswers[] = {
    {"Set options now.", ANSWER_SET_OPTIONS},
    {"Use the defaults.", ANSWER_USE_DEFAULTS},
    {NULL, LIST_END_ACTION},
};

static const MenuItem sStarterAnswers[] = {
    {"Pick my player.", ANSWER_PICK_HERO},
    {"Personality quiz.", ANSWER_TAKE_QUIZ},
    {NULL, LIST_END_ACTION},
};

static uint8_t sStep = SETUP_DONE;

void ResetQuizAndSettings(void)
{
    ResetQuiz();
    ResetSettings();
    ResetStarterChoice();
    sStep = SETUP_ASK;
}

static void Ask(void)
{
    SaveTopWindows();
    ShowQuizBackgroundOnTop();
    ShowSettingsSummary("Default options");
    OpenMenuDialogue(
        "Would you like to set the Shiny Patch+\noptions now? You can change them\nlater in Others or at Wigglytuff~27s shop.",
        0, ANSWER_SET_OPTIONS, sAnswers, NULL, 3, 0, NULL, QUIZ_DIALOGUE_FLAGS
    );
    sStep = SETUP_AWAIT_ANSWER;
}

static void AskStarter(void)
{
    ShowQuizBackgroundOnTop();
    OpenMenuDialogue(
        "Would you like to pick your player\n(any Pok\xe9mon), or use the personality\nquiz?",
        0, ANSWER_PICK_HERO, sStarterAnswers, NULL, 3, 0, NULL, QUIZ_DIALOGUE_FLAGS
    );
    sStep = SETUP_AWAIT_STARTER_ANSWER;
}

static void AwaitAnswer(void)
{
    int32_t answer;

    UpdateQuizBackgroundOnTop();
    if (UpdateMenuDialogue(&answer) != 0) {
        return;
    }
    RestoreTopWindows();
    if (answer == ANSWER_SET_OPTIONS) {
        OpenGroundSettings();
        sStep = SETUP_SETTINGS;
    }
    else {
        AskStarter();
    }
}

static void AwaitStarterAnswer(void)
{
    int32_t answer;

    UpdateQuizBackgroundOnTop();
    if (UpdateMenuDialogue(&answer) != 0) {
        return;
    }
    if (answer == ANSWER_PICK_HERO) {
        OpenStarterMenu(0);
        sStep = SETUP_CHOOSE_HERO;
    }
    else if (answer == ANSWER_TAKE_QUIZ) {
        HideQuizBackgroundOnTop();
        sStep = SETUP_DONE;
    }
    else {
        AskStarter();
    }
}

static void ChooseHero(void)
{
    int32_t species = UpdateStarterMenu();

    if (species == STARTER_MENU_OPEN) {
        return;
    }
    CloseStarterMenu();
    if (species == STARTER_MENU_BACK) {
        AskStarter();
    }
    else {
        StartWithHero(species);
        sStep = SETUP_DONE;
    }
}

void SetUpOrAskQuizQuestion(void)
{
    switch (sStep) {
        case SETUP_ASK:
            Ask();
            break;
        case SETUP_AWAIT_ANSWER:
            AwaitAnswer();
            break;
        case SETUP_SETTINGS:
            UpdateQuizBackgroundOnTop();
            if (!UpdateGroundSettings()) {
                AskStarter();
            }
            break;
        case SETUP_AWAIT_STARTER_ANSWER:
            AwaitStarterAnswer();
            break;
        case SETUP_CHOOSE_HERO:
            ChooseHero();
            break;
        default:
            AskQuizQuestion();
            break;
    }
}
