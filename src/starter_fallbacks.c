// The hero and the partner can be any species, and the original game has some things only for those it offers.
// The others get the closest they have.

#include "starter_fallbacks.h"

#define TEAM_PLACE_COUNT 3
#define STORY_POSE_STEPS_MAX 12

#define TILE_SIZE 8
#define WIDEST_ROW 4 // In tiles
#define BENT_PARTS_MAX 32
#define BEND_MAX 8 // In pixels, so the tallest Pokémon keep their shape

// Animations that every species has
enum
{
    STANDING = 0,
    SLEEPING = 5,
    HURT = 6,
    IDLE = 7,
    HOPPING = 10,
    CHARGING = 11,
};

// Animations for the scenes of the story, which only the original starters have. Some other species have
// animations of their own under the same numbers.
enum
{
    FIRST_STORY_POSE = 13,
    ASLEEP = FIRST_STORY_POSE,
    WAKING_UP,
    ARMS_OUT,
    TREMBLING,
    CHEERING,
    STRAINING,
    KNOCKED_BACK,
    SLUMPING,
    BREATHING_HARD,
    NODDING,
    CROUCHING,
    BOUNCING,
    FLINCHING,
    DRAGGED,
    UNCONSCIOUS,
    STORY_POSES_END,
};

// How far a Pokémon bends down over its feet, in pixels for each row of tiles above the ground
typedef struct Bend
{
    int8_t down;
    int8_t forward; // To the right, once the direction is known
} Bend;

// The first frame of an animation, shown for a time and moved by some pixels. A step with no duration ends the list.
typedef struct PoseStep
{
    uint8_t animation;
    uint8_t duration;
    int8_t x;
    int8_t y;
    Bend bend;
} PoseStep;

#define WHOLE(name) {{.animation = name}}

// Each pose takes as long as the original starters' own, so the scenes keep their timing.
static const PoseStep sStoryPoses[STORY_POSES_END - FIRST_STORY_POSE][STORY_POSE_STEPS_MAX + 1] = {
    [ASLEEP - FIRST_STORY_POSE] = WHOLE(SLEEPING),
    [WAKING_UP - FIRST_STORY_POSE] = {
        {SLEEPING, 28, 0, 0}, {IDLE, 5, 0, 0, {3, 0}}, {IDLE, 3, 0, 0, {2, 0}}, {IDLE, 2, 0, 0, {1, 0}},
        {IDLE, 4, 0, 0},
    },
    [ARMS_OUT - FIRST_STORY_POSE] = {{IDLE, 8, 0, 0}, {CHARGING, 11, 0, 0}},
    [TREMBLING - FIRST_STORY_POSE] = {
        {HURT, 14, 0, 0}, {HURT, 2, -1, 0}, {HURT, 2, 0, 0}, {HURT, 2, -1, 0},
        {HURT, 2, 0, 0}, {HURT, 2, -1, 0}, {HURT, 2, 0, 0}, {HURT, 2, -1, 0},
    },
    [CHEERING - FIRST_STORY_POSE] = WHOLE(HOPPING),
    [STRAINING - FIRST_STORY_POSE] = WHOLE(CHARGING),
    [KNOCKED_BACK - FIRST_STORY_POSE] = {
        {HURT, 5, 0, 0}, {HURT, 1, 0, -2}, {HURT, 3, 0, -4}, {HURT, 1, 0, -2}, {HURT, 4, 0, 1},
        {HURT, 2, 1, 1}, {HURT, 2, 0, 1}, {HURT, 2, 1, 1}, {HURT, 2, 0, 1}, {HURT, 2, 1, 1},
    },
    [SLUMPING - FIRST_STORY_POSE] = {
        {IDLE, 6, 0, 0}, {IDLE, 3, 0, 0, {1, 0}}, {IDLE, 3, 0, 0, {2, 0}}, {IDLE, 4, 0, 0, {3, 0}},
        {SLEEPING, 8, 0, 0},
    },
    [BREATHING_HARD - FIRST_STORY_POSE] = {
        {IDLE, 24, 0, 0}, {IDLE, 6, 0, 0, {1, 0}}, {IDLE, 28, 0, 0, {2, 0}}, {IDLE, 6, 0, 0, {1, 0}},
        {IDLE, 24, 0, 0}, {IDLE, 6, 0, 0, {1, 0}}, {IDLE, 28, 0, 0, {2, 0}}, {IDLE, 6, 0, 0, {1, 0}},
        {IDLE, 4, 0, 0},
    },
    [NODDING - FIRST_STORY_POSE] = {
        {IDLE, 10, 0, 0}, {IDLE, 2, 0, 0, {1, 0}}, {IDLE, 5, 0, 0, {2, 1}}, {IDLE, 2, 0, 0, {1, 0}},
        {IDLE, 10, 0, 0}, {IDLE, 2, 0, 0, {1, 0}}, {IDLE, 5, 0, 0, {2, 1}}, {IDLE, 2, 0, 0, {1, 0}},
        {IDLE, 4, 0, 0},
    },
    [CROUCHING - FIRST_STORY_POSE] = {{IDLE, 4, 0, 0, {3, 0}}},
    [BOUNCING - FIRST_STORY_POSE] = {
        {IDLE, 3, 0, 0, {1, 0}}, {IDLE, 5, 0, 0, {2, 0}}, {IDLE, 2, 0, 0}, {IDLE, 8, 0, -3}, {IDLE, 12, 0, -5},
        {IDLE, 3, 0, 0, {1, 0}}, {IDLE, 5, 0, 0, {2, 0}}, {IDLE, 2, 0, 0}, {IDLE, 8, 0, -3}, {IDLE, 12, 0, -5},
    },
    [FLINCHING - FIRST_STORY_POSE] = {{HURT, 2, 0, 0}, {HURT, 2, 1, 1}},
    [DRAGGED - FIRST_STORY_POSE] = {
        {SLEEPING, 24, 0, 0}, {SLEEPING, 16, -1, 0}, {SLEEPING, 12, 0, 0}, {SLEEPING, 12, 1, 0}, {SLEEPING, 16, 2, 0},
    },
    [UNCONSCIOUS - FIRST_STORY_POSE] = {{SLEEPING, 12, 0, 0}},
};

// An entry in the list of the characters on the town's map
typedef struct TownCharacter
{
    int16_t unk0;
    int16_t character; // Who it is, or -1 for an empty entry
    uint8_t unk4[0x1EC];
} TownCharacter;

_Static_assert(sizeof(TownCharacter) == 0x1F0, "TownCharacter");

extern const TownCharacter *gTownCharacters;

// A sprite reads its frames from here for as long as it holds the pose.
static SpriteFrame sPoseFrames[TEAM_PLACE_COUNT][STORY_POSE_STEPS_MAX + 1];
static Bend sPoseBends[TEAM_PLACE_COUNT][STORY_POSE_STEPS_MAX + 1];

// The picture of a bent Pokémon, made again each time one is drawn
static SpritePart sBentParts[BENT_PARTS_MAX + 1];
static const SpritePart *const sBentPose = sBentParts;

// Directions go around from down to down and left.
enum
{
    FACING_RIGHT = 2,
    FACING_LEFT = 6,
};

static const int8_t sRightward[8] = {0, 1, 1, 1, 0, -1, -1, -1};

void AxResInit(void *sprite, const SpriteAnimations *species, uint32_t animation, uint32_t direction, uint32_t tile,
               uint32_t wait, bool repeats);
void LoadTalkText(char *text, int32_t species, int32_t mood, bool isPartner);
bool IsOriginalStarterInTown(int32_t characterIndex);

uint8_t GetTeamPlace(int32_t character)
{
    switch (character) {
        case 1: case 6: case 33:
            return 1; // The hero
        case 2: case 7: case 34:
            return 2; // The partner
        case 3: case 8: case 35:
            return 3; // Another leader
        default:
            return 0;
    }
}

static void PlayStoryPose(TownSprite *sprite, const SpriteAnimations *species, const PoseStep *step, uint32_t direction)
{
    SpriteFrame *firstFrame = sPoseFrames[sprite->teamPlace - 1];
    SpriteFrame *frame = firstFrame;
    Bend *bend = sPoseBends[sprite->teamPlace - 1];

    for (; step->duration != 0; step++, frame++, bend++) {
        bend->down = step->bend.down;
        bend->forward = step->bend.forward * sRightward[direction];
        *frame = species->animations[step->animation][direction][0];
        frame->duration = step->duration;
        frame->x += step->x;
        frame->y += step->y;
        frame->shadowX += step->x;
    }
    frame->duration = 0;
    sprite->firstFrame = firstFrame;
    sprite->nextFrame = firstFrame;
}

void StartTownAnimation(TownSprite *sprite, const SpriteAnimations *species, uint32_t animation, uint32_t direction,
                        uint32_t tile, uint32_t wait, bool repeats)
{
    const PoseStep *steps = NULL;

    if (sprite->teamPlace != 0 && species->animationCount < STORY_POSES_END
        && animation >= FIRST_STORY_POSE && animation < STORY_POSES_END) {
        // The original starters turn to the side to nod, to the left unless they face right.
        if (animation == NODDING && direction != FACING_RIGHT) {
            direction = FACING_LEFT;
        }
        steps = sStoryPoses[animation - FIRST_STORY_POSE];
        animation = steps->animation;
    }
    else if (animation >= species->animationCount) {
        animation = STANDING;
    }
    AxResInit(sprite, species, animation, direction, tile, wait, repeats);
    if (steps != NULL && steps->duration != 0) {
        PlayStoryPose(sprite, species, steps, direction);
    }
}

bool HasWakingPoses(int32_t characterIndex)
{
    return GetTeamPlace(gTownCharacters[characterIndex].character) != 0 || IsOriginalStarterInTown(characterIndex);
}

static bool IsLastPart(const SpritePart *part)
{
    return part->tiles == -1 && part->priority == 0xFFFF;
}

static int32_t LimitBend(int32_t pixels)
{
    return pixels > BEND_MAX ? BEND_MAX : pixels < -BEND_MAX ? -BEND_MAX : pixels;
}

// Cuts each part into rows of tiles and moves the rows by their height, so the feet stay in place. Upper rows come
// first and cover the lower ones. Returns false if the picture has too many parts.
static bool BendParts(const SpritePart *part, Bend bend)
{
    static const uint8_t widths[3][4] = {{1, 2, 4, 8}, {2, 4, 4, 8}, {1, 1, 2, 4}};
    static const uint8_t heights[3][4] = {{1, 2, 4, 8}, {1, 1, 2, 4}, {2, 4, 4, 8}};
    SpritePart *bent = sBentParts;

    for (; !IsLastPart(part); part++) {
        uint32_t shape = part->shapeAndY >> 14;
        uint32_t size = part->sizeAndX >> 14;
        int32_t width = widths[shape][size];
        int32_t height = heights[shape][size];
        int32_t pieceWidth = width > WIDEST_ROW ? WIDEST_ROW : width;
        int32_t top = (part->shapeAndY & 0x3FF) - 0x200;
        bool isMirrored = (part->sizeAndX & 0x1000) != 0;
        int16_t tiles = part->tiles;

        for (int32_t tile = 0; tile < width * height; tile += pieceWidth) {
            int32_t row = tile / width;
            int32_t column = tile % width;
            int32_t bottom = top + (row + 1) * TILE_SIZE;
            int32_t rowsAboveGround = bottom < 0 ? (TILE_SIZE - 1 - bottom) / TILE_SIZE : 0;
            int32_t x = (isMirrored ? width - pieceWidth - column : column) * TILE_SIZE;
            int32_t y = row * TILE_SIZE;

            if (bent == &sBentParts[BENT_PARTS_MAX]) {
                return false;
            }
            x += LimitBend(rowsAboveGround * bend.forward);
            y += LimitBend(rowsAboveGround * bend.down);
            *bent = *part;
            bent->tiles = tiles;
            // One tile is a square of the smallest size, and the others are wide shapes.
            bent->shapeAndY = (part->shapeAndY & 0x3FFF) + y + (pieceWidth == 1 ? 0 : 0x4000);
            bent->sizeAndX = (part->sizeAndX & 0x3FFF) + x + (pieceWidth == WIDEST_ROW ? 0x4000 : 0);
            bent->tileAndPalette += tile;
            bent++;
            tiles = -1;
        }
    }
    *bent = *part;
    return true;
}

const SpritePart *const *GetTownPoses(const TownSprite *sprite)
{
    const SpriteFrame *frames;
    uint32_t frameIndex;
    Bend bend;

    if (sprite->teamPlace == 0) {
        return sprite->poses;
    }
    frames = sPoseFrames[sprite->teamPlace - 1];
    if (sprite->nextFrame < frames || sprite->nextFrame > &frames[STORY_POSE_STEPS_MAX]) {
        return sprite->poses;
    }
    // The frame on the screen is the one before the next, except before the first is drawn.
    frameIndex = sprite->nextFrame - frames;
    if (frameIndex > 0) {
        frameIndex--;
    }
    bend = sPoseBends[sprite->teamPlace - 1][frameIndex];
    if ((bend.down == 0 && bend.forward == 0) || !BendParts(sprite->poses[frames[frameIndex].pose], bend)) {
        return sprite->poses;
    }
    // The game looks the picture up by the number of the pose.
    return (const SpritePart *const *)((uintptr_t)&sBentPose - frames[frameIndex].pose * sizeof(sBentPose));
}

// A species without lines of its own as the partner has a label in their place.
static bool IsLabel(const char *text)
{
    for (; *text != '\0'; text++) {
        if (text[0] == '_' && text[1] == '_') {
            return true;
        }
    }
    return false;
}

void LoadDungeonTalk(char *text, int32_t species, int32_t mood, bool isPartner)
{
    LoadTalkText(text, species, mood, isPartner);
    if (isPartner && IsLabel(text)) {
        LoadTalkText(text, species, mood, false);
    }
}
