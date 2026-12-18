// Stops A+B from passing turns once the wind that ends a floor has started to stir.

#include "dungeon.h"
#include "settings.h"
#include "wind_wait.h"

int32_t FixedPointToInt(uint32_t number);

// The game passes a turn only when this is not zero.
int32_t GetBellyForWaiting(uint32_t belly)
{
    if (gSettings.noWindWait && gDungeon->windPhase != 0) {
        return 0;
    }
    return FixedPointToInt(belly);
}
