// Shows on the top screen's team panels whose turn it is in Manual.

#include "settings.h"
#include "team_control.h"
#include "top_screen_team.h"

#define FULL_BRIGHTNESS 31

#define SCREEN_COLUMNS 32
#define PANEL_ROWS 6

#define MAP_COLUMNS 64
#define WINDOW_BACKGROUND_LAYER 1
#define WINDOW_PALETTE (15 << 12)
#define FLIP_X (1 << 10)
#define FLIP_Y (1 << 11)

// The last tiles before the tilemaps, which the game leaves empty.
#define FRAME_TILE_ID 764
#define FRAME_TILE_WORDS (FRAME_TILE_COUNT * 8)
#define FRAME_TILES ((volatile uint32_t *)(0x06200000 + FRAME_TILE_ID * 32))
#define FRAME_ENTRY(tile, flips) (WINDOW_PALETTE | (flips) | (FRAME_TILE_ID + (tile)))

enum FrameTile
{
    FRAME_CORNER,
    FRAME_HORIZONTAL,
    FRAME_VERTICAL,
    FRAME_TILE_COUNT,
};

extern int32_t gDungeonBrightness;
extern int32_t gDrawnTeamCount;
extern uint16_t gTopWindowTilemaps[][PANEL_ROWS * MAX_TEAM_MEMBERS + 8][MAP_COLUMNS];
extern bool gTopTilemapsChanged;

void WriteTacticName(char *dest, int32_t tactic);
void SetBackgroundChanged(int32_t layer);

// Each digit is a pixel: 6 is yellow and 0 is transparent.
static const uint32_t sFrameTiles[FRAME_TILE_WORDS] = {
    0x66666666, 0x66666666, 0x66, 0x66, 0x66, 0x66, 0x66, 0x66,
    0x66666666, 0x66666666, 0, 0, 0, 0, 0, 0,
    0x66, 0x66, 0x66, 0x66, 0x66, 0x66, 0x66, 0x66,
};

void InvalidateTopScreenTeam(void)
{
    gDrawnTeamCount = -1;
}

static void WriteText(char *dest, const char *text)
{
    while ((*dest++ = *text++) != '\0') {
    }
}

void WriteLeaderLabel(char *dest, const char *text, const EntityInfo *info)
{
    if (gSettings.teamControlManual) {
        WriteText(dest, HasPlayerTurn(info) ? "#C6Your turn#R" : "Waiting");
    }
    else {
        WriteText(dest, text);
    }
}

void WriteTacticLabel(char *dest, int32_t tactic, const EntityInfo *info)
{
    if (gSettings.teamControlManual) {
        WriteLeaderLabel(dest, NULL, info);
    }
    else {
        WriteTacticName(dest, tactic);
    }
}

static void SetFrameEntry(int32_t panel, int32_t row, int32_t column, uint16_t entry)
{
    gTopWindowTilemaps[WINDOW_BACKGROUND_LAYER][panel * PANEL_ROWS + row][column] = entry;
}

static void DrawFrame(int32_t panel)
{
    int32_t lastRow = PANEL_ROWS - 1;
    int32_t lastColumn = SCREEN_COLUMNS - 1;

    for (int32_t word = 0; word < FRAME_TILE_WORDS; word++) {
        FRAME_TILES[word] = sFrameTiles[word];
    }
    for (int32_t column = 1; column < lastColumn; column++) {
        SetFrameEntry(panel, 0, column, FRAME_ENTRY(FRAME_HORIZONTAL, 0));
        SetFrameEntry(panel, lastRow, column, FRAME_ENTRY(FRAME_HORIZONTAL, FLIP_Y));
    }
    for (int32_t row = 1; row < lastRow; row++) {
        SetFrameEntry(panel, row, 0, FRAME_ENTRY(FRAME_VERTICAL, 0));
        SetFrameEntry(panel, row, lastColumn, FRAME_ENTRY(FRAME_VERTICAL, FLIP_X));
    }
    SetFrameEntry(panel, 0, 0, FRAME_ENTRY(FRAME_CORNER, 0));
    SetFrameEntry(panel, 0, lastColumn, FRAME_ENTRY(FRAME_CORNER, FLIP_X));
    SetFrameEntry(panel, lastRow, 0, FRAME_ENTRY(FRAME_CORNER, FLIP_Y));
    SetFrameEntry(panel, lastRow, lastColumn, FRAME_ENTRY(FRAME_CORNER, FLIP_X | FLIP_Y));
    gTopTilemapsChanged = true;
}

// Runs after the panels are drawn, which clears the previous frame.
void FinishTeamPanels(int32_t layer)
{
    int32_t panel = 0;

    SetBackgroundChanged(layer);
    // The game leaves the text out until the screen has faded in.
    if (!gSettings.teamControlManual || gDungeonBrightness != FULL_BRIGHTNESS) {
        return;
    }
    for (int32_t slot = 0; slot < MAX_TEAM_MEMBERS; slot++) {
        Entity *member = gDungeon->teamPokemon[slot];

        if (!EntityIsValid(member)) {
            continue;
        }
        if (HasPlayerTurn(member->info)) {
            DrawFrame(panel);
        }
        panel++;
    }
}
