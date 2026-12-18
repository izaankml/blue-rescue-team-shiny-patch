#ifndef SETTINGS_H
#define SETTINGS_H

#include <stdbool.h>
#include <stdint.h>

#define CUSTOM_RATE_MIN 1
#define CUSTOM_RATE_MAX 8192

enum ShinyRate
{
    SHINY_RATE_PURIST,
    SHINY_RATE_BALANCED,
    SHINY_RATE_PARENT,
    SHINY_RATE_CUSTOM,
    SHINY_RATE_COUNT,
};

enum ShinyGroup
{
    SHINY_GROUP_NORMAL,
    SHINY_GROUP_LEGENDARY,
    SHINY_GROUP_MYTHICAL, // Celebi and Jirachi
    SHINY_GROUP_COUNT,
};

enum ExpAllMode
{
    EXP_ALL_OFF,
    EXP_ALL_HALF,
    EXP_ALL_FULL,
    EXP_ALL_COUNT,
};

typedef struct Settings
{
    uint8_t shinyRate;
    uint8_t expAllMode;
    bool recruitNonShiny;
    bool permanentRecruits;
    bool teamControlManual;
    bool persistentParty;
    bool noWindWait;
    uint16_t customRates[SHINY_GROUP_COUNT]; // Each is the N in "1 in N"
} Settings;

extern Settings gSettings;

void ResetSettings(void);
// Replaces out-of-range values with their defaults.
void RepairSettings(void);
// The N in "1 in N" for a group under the chosen rate.
uint16_t GetShinyRate(enum ShinyRate rate, enum ShinyGroup group);

#endif // SETTINGS_H
