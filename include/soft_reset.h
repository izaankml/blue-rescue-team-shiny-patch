#ifndef SOFT_RESET_H
#define SOFT_RESET_H

#include <stdint.h>

void UpdateInputAndCheckReset(void);
void ReloadGame(void);
uint32_t WriteCardBackupSafely(uint32_t address, const void *src, uint32_t size);

#endif // SOFT_RESET_H
