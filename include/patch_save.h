#ifndef PATCH_SAVE_H
#define PATCH_SAVE_H

#include <stdint.h>

uint32_t SaveMailAndSettings(uint8_t *buffer, uint32_t mailSize);
uint32_t RestoreMailAndSettings(uint8_t *buffer, uint32_t mailSize);
uint32_t SaveTeamAndShinies(uint8_t *buffer, uint32_t size);
uint32_t RestoreTeamAndShinies(uint8_t *buffer, uint32_t size);

#endif // PATCH_SAVE_H
