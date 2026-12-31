// The patch's settings, their defaults, and the fixed shiny rates.

#include "settings.h"

#define DEFAULT_SETTINGS { \
    .shinyRate = SHINY_RATE_PURIST, \
    .expAllMode = EXP_ALL_HALF, \
    .recruitNonShiny = true, \
    .permanentRecruits = true, \
    .teamControlManual = false, \
    .persistentParty = true, \
    .noWindWait = false, \
    .textSpeed = TEXT_SPEED_FAST, \
    .customRates = {1024, 128, 32}, \
}

static const Settings sDefaultSettings = DEFAULT_SETTINGS;

Settings gSettings = DEFAULT_SETTINGS;

static const uint16_t sFixedRates[SHINY_RATE_CUSTOM][SHINY_GROUP_COUNT] = {
    [SHINY_RATE_PURIST] = {2048, 2048, 2048},
    [SHINY_RATE_BALANCED] = {1024, 128, 32},
    [SHINY_RATE_PARENT] = {512, 64, 16},
};

void ResetSettings(void)
{
    gSettings = sDefaultSettings;
}

void RepairSettings(void)
{
    if (gSettings.shinyRate >= SHINY_RATE_COUNT) {
        gSettings.shinyRate = sDefaultSettings.shinyRate;
    }
    if (gSettings.expAllMode >= EXP_ALL_COUNT) {
        gSettings.expAllMode = sDefaultSettings.expAllMode;
    }
    if (gSettings.textSpeed >= TEXT_SPEED_COUNT) {
        gSettings.textSpeed = sDefaultSettings.textSpeed;
    }
    for (int32_t group = 0; group < SHINY_GROUP_COUNT; group++) {
        uint16_t rate = gSettings.customRates[group];

        if (rate < CUSTOM_RATE_MIN || rate > CUSTOM_RATE_MAX) {
            gSettings.customRates[group] = sDefaultSettings.customRates[group];
        }
    }
}

uint16_t GetShinyRate(enum ShinyRate rate, enum ShinyGroup group)
{
    if (rate == SHINY_RATE_CUSTOM) {
        return gSettings.customRates[group];
    }
    return sFixedRates[rate][group];
}
