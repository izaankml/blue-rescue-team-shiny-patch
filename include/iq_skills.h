#ifndef IQ_SKILLS_H
#define IQ_SKILLS_H

#include "menu.h"

#define IQ_SKILL_SLOTS 24
#define IQ_SKILLS_PER_PAGE 8

// Lists the skills that this IQ has unlocked, with those that switch each other off together.
// Every page starts at a multiple of IQ_SKILLS_PER_PAGE, and a page that is not full ends in zeros.
// Returns the number of slots up to the last skill.
int32_t ListGroupedIQSkills(uint8_t *skills, int32_t iq);

// Makes room for the dividers of a page in the menu that lists it, and returns the page's skill count.
int32_t SpaceOutIQPage(MenuInput *menu, const uint8_t *pageSkills);
// Has to be called before the menu is used for something else.
void StopSpacingOutIQPage(void);
// The height of the page that was spaced out last, in tiles and without the window's header.
int32_t GetIQPageHeight(int32_t skillCount);
// Draws the divider above a skill, if it has one, and returns where the skill goes.
int32_t DrawIQDivider(MenuInput *menu, int32_t entry, int32_t width);

const char *GetIQSkillName(int32_t skill);
bool IsIQSkillSet(const uint8_t *skillFlags, uint32_t skillMask);
void ToggleIQSkill(uint8_t *skillFlags, int32_t skill);

#endif // IQ_SKILLS_H
