"""Checks the item colors: the item table, the rainbow palette, the black icons, items on the floor, and TM glyphs."""

import re
import struct

import ndspy.rom
from PIL import Image

import check_shinies
from check_shinies import quicksave, reach_next_floor
from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, remove_enemies, tile_address
from game import BASE_ROM, DUNGEON_POINTER, PATCHED_ROM, PROJECT, TERRAIN_FLOOR, Game

STATE = PROJECT / "build" / "check_item_colors.dst"
SHOTS = PROJECT / "build" / "shots"
COLORS_SOURCE = PROJECT / "src" / "data" / "item_colors.h"
GLYPHS_SOURCE = PROJECT / "src" / "data" / "tm_glyphs.h"

GET_GLYPH = 0x01FF8E40
FONT_IN_VIDEO_MEMORY = range(0x06013000, 0x0601D000)
GLYPH_PREFIX, TM_GLYPH = 0x87, 0x4E
TM_GLYPH_FIRST_CODE = 0x8755
GLYPH_BYTES = 72
USED_TM = 124
FONT_PALETTE = 0x02104EF4
WINDOW_STYLES = 7
FONT_PURPLE = 11
VIOLET = (0x4F, 0x27, 0xFF)
WINDOW_PALETTES = {"main": 0x05000000 + 15 * 32, "sub": 0x05000400 + 15 * 32}
INVENTORY_POINTER = 0x020EAF98
HAS_BAG_OFFSET = 0x64C
# Focus Punch, Dragon Claw, Taunt, Calm Mind, Skill Swap, Toxic, Cut, and the Used TM
BAG_ITEMS = (125, 126, 136, 128, 172, 133, 224, USED_TM)

ITEM_TABLE_POINTER = 0x0213BEF0
ITEM_COUNT = 240
ITEM_ENTRY_SIZE = 32
ICON_OFFSET = 0xD
PALETTE_OFFSET = 0x1D
# Where the game's table pointer points inside the item parameter file
ITEM_TABLE_FILE_OFFSET = 0x71A0

SPAWN_ITEM = 0x0214CF20
ITEM_FLAG_EXISTS = 1
TILE_MONSTER_OFFSET = 0xC
TILE_OBJECT_OFFSET = 0x10
DIET_RIBBON, GRIMY_FOOD, DRAGON_CLAW, TAUNT = 27, 84, 126, 136

SPRITE_TILES = 0x06400000
TILE_BYTES = 32
ITEM_ICON_FIRST_TILE = 0x1A0
ICON_TILES = 4
ICON_HELD_ITEM, ICON_TM, ICON_BLACK_TM, ICON_BLACK_HELD_ITEM = 4, 8, 37, 38
BLACK_PALETTE = 5
SPRITE_PALETTES = {"main": 0x05000200, "sub": 0x05000600}
SPRITE_ATTRIBUTES = {"main": 0x07000000, "sub": 0x07000400}
ITEM_PALETTE_SLOT = 13
RAINBOW = (
    (0, 127, 151), (0, 0, 0), (191, 119, 39), (223, 175, 103),
    (255, 151, 39), (159, 0, 0), (215, 63, 0), (223, 47, 47),
    (79, 71, 207), (55, 191, 95), (255, 231, 63), (71, 103, 111),
    (191, 87, 207), (175, 183, 191), (255, 167, 223), (255, 255, 255),
)


def expected_colors() -> dict[int, tuple[int, int | None]]:
    """Each changed item's palette and icon, from the table the patch is built with."""
    pattern = re.compile(r"\{(\d+), (\d+), (\d+|KEEP_ICON)\}")
    return {
        int(item): (int(palette), None if icon == "KEEP_ICON" else int(icon))
        for item, palette, icon in pattern.findall(COLORS_SOURCE.read_text())
    }


def archive_file(archive: bytes, name: str) -> bytes:
    """A named file in one of the game's archives, which open with 16-byte entries."""
    for position in range(0, len(archive), 16):
        entry_name, offset, size = struct.unpack_from("<8sII", archive, position)
        if entry_name.rstrip(b"\0") == name.encode():
            return archive[offset:offset + size]
        if not entry_name.strip(b"\0"):
            break
    raise KeyError(name)


def pointer_offsets(file: bytes) -> list[int]:
    """The offsets of the pointers in a SIR0 file, which the game turns into addresses on loading."""
    position = struct.unpack_from("<I", file, 8)[0]
    offsets, offset, delta = [], 0, 0
    while file[position]:
        byte = file[position]
        delta = (delta << 7) | (byte & 0x7F)
        if not byte & 0x80:
            offset += delta
            offsets.append(offset)
            delta = 0
        position += 1
    return offsets


def original_table(loaded_at: int) -> bytes:
    """The item table as the original game holds it, for a file loaded at the given address."""
    rom = ndspy.rom.NintendoDSRom.fromFile(str(BASE_ROM))
    file = bytearray(archive_file(rom.getFileByName("system.sbin"), "itempara"))
    for offset in pointer_offsets(file):
        struct.pack_into("<I", file, offset, struct.unpack_from("<I", file, offset)[0] + loaded_at)
    return bytes(file[ITEM_TABLE_FILE_OFFSET:ITEM_TABLE_FILE_OFFSET + ITEM_COUNT * ITEM_ENTRY_SIZE])


def read_bytes(game: Game, address: int, size: int) -> bytes:
    return b"".join(game.read_u32(address + offset).to_bytes(4, "little") for offset in range(0, size, 4))


def icon_tiles(game: Game, icon: int) -> bytes:
    return read_bytes(game, SPRITE_TILES + (ITEM_ICON_FIRST_TILE + icon * ICON_TILES) * TILE_BYTES, ICON_TILES * TILE_BYTES)


def in_black(tiles: bytes) -> bytes:
    """The patch's recoloring: the icon's body colors 8, 9, and 10 become 12, 11, and 1."""
    remap = {8: 12, 9: 11, 10: 1}
    result = bytearray()
    for pair in tiles:
        low, high = pair & 0xF, pair >> 4
        result.append(remap.get(low, low) | (remap.get(high, high) << 4))
    return bytes(result)


def near(color: int, rgb: tuple[int, int, int]) -> bool:
    """The game rounds each part of a color on its own, so allow one step."""
    parts = (color & 0x1F, (color >> 5) & 0x1F, (color >> 10) & 0x1F)
    return all(abs(part - (value >> 3)) <= 1 for part, value in zip(parts, rgb))


def rainbow_in_place(game: Game, screen: str) -> bool:
    base = SPRITE_PALETTES[screen] + ITEM_PALETTE_SLOT * 32
    return all(near(game.read_u16(base + index * 2), rgb) for index, rgb in enumerate(RAINBOW))


def black_icons_in_place(game: Game) -> bool:
    return (
        icon_tiles(game, ICON_BLACK_TM) == in_black(icon_tiles(game, ICON_TM))
        and icon_tiles(game, ICON_BLACK_HELD_ITEM) == in_black(icon_tiles(game, ICON_HELD_ITEM))
    )


def check_table(game: Game) -> None:
    table = game.read_u32(ITEM_TABLE_POINTER)
    current = read_bytes(game, table, ITEM_COUNT * ITEM_ENTRY_SIZE)
    original = original_table(table - ITEM_TABLE_FILE_OFFSET)
    colors = expected_colors()
    check(f"the patch recolors {len(colors)} items", len(colors) == 80)
    wrong = []
    for item in range(ITEM_COUNT):
        entry = slice(item * ITEM_ENTRY_SIZE, (item + 1) * ITEM_ENTRY_SIZE)
        expected = bytearray(original[entry])
        if item in colors:
            palette, icon = colors[item]
            expected[PALETTE_OFFSET] = palette
            if icon is not None:
                expected[ICON_OFFSET] = icon
        if current[entry] != bytes(expected):
            wrong.append(item)
    check(f"each item has its new colors and is otherwise unchanged (wrong: {wrong[:8]})", not wrong)


def free_spots(game: Game) -> list[tuple[int, int]]:
    leader = next(member for member in game.team() if member["leads"])
    leader_x, leader_y = leader["position"]
    spots = []
    for y in range(leader_y - 2, leader_y + 3):
        for x in range(leader_x - 2, leader_x + 3):
            address = tile_address(game, (x, y))
            if (x, y) == (leader_x, leader_y) or not game.read_u16(address) & TERRAIN_FLOOR:
                continue
            if game.read_u32(address + TILE_MONSTER_OFFSET) or game.read_u32(address + TILE_OBJECT_OFFSET):
                continue
            spots.append((x, y))
    return spots


def place_item(game: Game, position: tuple[int, int], item: int) -> bool:
    game.write_u16(STUB_DATA, position[0])
    game.write_u16(STUB_DATA + 2, position[1])
    for offset, value in enumerate((ITEM_FLAG_EXISTS, 1, item)):
        game.write_u8(STUB_DATA + 4 + offset, value)
    return bool(call_in_dungeon(game, SPAWN_ITEM, STUB_DATA, STUB_DATA + 4, 0) & 0xFF)


def shown_sprites(game: Game) -> set[tuple[int, int]]:
    """The tile and palette of each sprite on either screen."""
    sprites = set()
    for base in SPRITE_ATTRIBUTES.values():
        for entry in range(128):
            attribute0 = game.read_u16(base + entry * 8)
            if attribute0 & 0x300 == 0x200:
                continue
            attribute2 = game.read_u16(base + entry * 8 + 4)
            sprites.add((attribute2 & 0x3FF, attribute2 >> 12))
    return sprites


def check_floor(game: Game) -> None:
    for screen in SPRITE_PALETTES:
        check(f"the rainbow palette is in sprite palette 13 ({screen} engine)", rainbow_in_place(game, screen))
    check("the black TM and held item icons are in the spare sprite tiles", black_icons_in_place(game))

    remove_enemies(game)
    items = (TAUNT, DIET_RIBBON, DRAGON_CLAW, GRIMY_FOOD)
    placed = [place_item(game, spot, item) for spot, item in zip(free_spots(game), items)]
    check(f"four items lie around the leader ({placed})", placed == [True] * 4)
    game.run(30)
    sprites = shown_sprites(game)
    black_tm = ((ITEM_ICON_FIRST_TILE + ICON_BLACK_TM * ICON_TILES) & 0x3FF, BLACK_PALETTE)
    black_held_item = ((ITEM_ICON_FIRST_TILE + ICON_BLACK_HELD_ITEM * ICON_TILES) & 0x3FF, BLACK_PALETTE)
    check("Taunt shows the black TM icon", black_tm in sprites)
    check("Diet Ribbon shows the black held item icon", black_held_item in sprites)
    check("Dragon Claw shows in the rainbow palette", any(palette == ITEM_PALETTE_SLOT for _, palette in sprites))
    game.screenshot(SHOTS / "check_item_colors.png")


def expected_glyphs() -> tuple[list[bytes], dict[int, int]]:
    """The glyph bitmaps, and each TM and HM with the low byte of its glyph code, from the patch's data."""
    bitmaps_text, names_text = GLYPHS_SOURCE.read_text().split("sTmGlyphBitmaps", 1)[1].split("sTmNames", 1)
    values = [int(value, 16) for value in re.findall(r"0x([0-9A-F]{2}),", bitmaps_text)]
    bitmaps = [bytes(values[start:start + GLYPH_BYTES]) for start in range(0, len(values), GLYPH_BYTES)]
    names = {int(item): int(glyph, 16) for item, glyph in re.findall(r"\{(\d+), 0x([0-9A-F]{2})\}", names_text)}
    return bitmaps, names


def check_glyphs(game: Game) -> None:
    bitmaps, names = expected_glyphs()
    check(f"the patch has {len(bitmaps)} glyphs for {len(names)} TMs and HMs", len(bitmaps) == 10 and len(names) == 55)
    table = game.read_u32(ITEM_TABLE_POINTER)
    wrong = []
    for item in (USED_TM, *names):
        name = game.read_u32(table + item * ITEM_ENTRY_SIZE)
        if (game.read_u8(name), game.read_u8(name + 1)) != (GLYPH_PREFIX, names.get(item, TM_GLYPH)):
            wrong.append(item)
    check(f"each TM and HM name starts with its group's glyph, the Used TM with the plain one (wrong: {wrong[:8]})", not wrong)

    found = 0
    for index, bitmap in enumerate(bitmaps):
        code = TM_GLYPH_FIRST_CODE + index
        entry = call_in_dungeon(game, GET_GLYPH, code)
        bitmap_address = game.read_u32(entry)
        drawn = bytes(game.read_u8(bitmap_address + offset) for offset in range(GLYPH_BYTES))
        found += game.read_u16(entry + 4) == code and drawn == bitmap
    check(f"the font gives each colored glyph ({found} of {len(bitmaps)})", found == len(bitmaps))
    entry = call_in_dungeon(game, GET_GLYPH, GLYPH_PREFIX << 8 | TM_GLYPH)
    check("the plain TM glyph is still the game's own", entry in FONT_IN_VIDEO_MEMORY)

    rows = [
        tuple(game.read_u8(FONT_PALETTE + (row * 16 + FONT_PURPLE) * 4 + part) for part in range(3))
        for row in range(WINDOW_STYLES)
    ]
    check(f"font color 11 is violet in every window style ({rows.count(VIOLET)} of {WINDOW_STYLES})", rows.count(VIOLET) == WINDOW_STYLES)
    for screen, base in WINDOW_PALETTES.items():
        check(f"windows on the {screen} engine have the violet", near(game.read_u16(base + FONT_PURPLE * 2), VIOLET))


def check_bag(game: Game) -> None:
    game.write_u8(game.read_u32(DUNGEON_POINTER) + HAS_BAG_OFFSET, 1)
    bag = game.read_u32(INVENTORY_POINTER)
    for slot, item in enumerate(BAG_ITEMS):
        for offset, value in enumerate((ITEM_FLAG_EXISTS, 0, item)):
            game.write_u8(bag + slot * 3 + offset, value)
    for key in ("X", "DOWN", "A"):
        game.press(key, hold=4, settle=40)
    game.run(30)
    path = SHOTS / "check_item_colors_bag.png"
    game.screenshot(path)
    violet = sum(
        1 for pixel in Image.open(path).convert("RGB").getdata()
        if all(abs(part - value) <= 12 for part, value in zip(pixel, VIOLET))
    )
    check(f"the bag draws the violet of the Psychic and Poison TM glyphs ({violet} pixels)", violet > 0)


def check_after_floor_and_quicksave(game: Game) -> None:
    reach_next_floor(game)
    game.run(60)
    check("the rainbow palette stays on the next floor", rainbow_in_place(game, "main"))
    check("the black icons stay on the next floor", black_icons_in_place(game))
    quicksave(game)
    game.emulator.reset()
    game.run(30)
    if not game.resume_quicksave():
        raise RuntimeError("the quicksave did not lead back to the dungeon")
    game.run(60)
    check_table(game)
    check("the rainbow palette is back after a quicksave", rainbow_in_place(game, "main"))
    check("the black icons are back after a quicksave", black_icons_in_place(game))
    check_glyphs(game)


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))

    check_table(game)
    check_glyphs(game)
    check_floor(game)
    for stage in (check_bag, check_after_floor_and_quicksave):
        game.emulator.savestate.load_file(str(STATE))
        game.run(2)
        stage(game)
    finish()


if __name__ == "__main__":
    main()
