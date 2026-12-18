"""Plays the patched ROM from a new game to the first save and checks each part of the feasibility test."""

from PIL import Image

from checks import check, finish
from game import (
    DIRECTIONS,
    DUNGEON_POINTER,
    MANUAL_CONTROL_OFFSET,
    PATCHED_ROM,
    PROJECT,
    TERRAIN_FLOOR,
    Game,
    in_main_memory,
    patch_symbols,
)

SHOTS = PROJECT / "build" / "shots"
GAME_OPTIONS_POINTER = 0x020EAFA4
# Left over after the game's two startup allocations, so the patch can grow into it.
UNUSED_MEMORY = (0x023B1100, 0x023E0000)
VISUAL_FLAG_SHINY = 0x8000

def leader_species(game: Game) -> int:
    return next(member["species"] for member in game.team() if member["leads"])


def position_of(game: Game, species: int) -> tuple[int, int]:
    return next(member["position"] for member in game.team() if member["species"] == species)


def open_step(game: Game, species: int) -> str:
    """A direction with a free floor tile beside a team member."""
    x, y = position_of(game, species)
    return next(
        key
        for key, (delta_x, delta_y) in DIRECTIONS.items()
        if game.tile_terrain(x + delta_x, y + delta_y) & 3 == TERRAIN_FLOOR and not game.tile_monster(x + delta_x, y + delta_y)
    )


def unused_memory_is_clear(game: Game) -> bool:
    return all(game.read_u32(address) == 0 for address in range(*UNUSED_MEMORY, 4))


def check_toggle(game: Game, manual: int) -> None:
    options = game.read_u32(GAME_OPTIONS_POINTER)
    original_controls = game.read_u8(options + 6)

    game.emulator.memory.write_byte(options + 6, 1)
    game.press("START", settle=30)
    check("DS controls: START turns Manual on", game.read_u8(manual) == 1)
    game.press("START", settle=30)
    check("DS controls: START turns Manual off", game.read_u8(manual) == 0)

    game.emulator.memory.write_byte(options + 6, 0)
    game.press("START", settle=30)
    check("GBA controls: START alone leaves the mode unchanged", game.read_u8(manual) == 0)
    game.press("L", "START", settle=30)
    check("GBA controls: L+START turns Manual on", game.read_u8(manual) == 1)
    game.press("L", "START", settle=30)
    check("GBA controls: L+START turns Manual off", game.read_u8(manual) == 0)

    game.emulator.memory.write_byte(options + 6, original_controls)
    game.wait_for_move()


def check_ally_turn(game: Game, manual: int) -> None:
    first_species = leader_species(game)
    ally_species = next(member["species"] for member in game.team() if not member["leads"])
    game.emulator.memory.write_byte(manual, 1)

    game.press(open_step(game, first_species), settle=40)
    game.wait_for_move()
    check("control passes to the ally after the first member's step", leader_species(game) == ally_species)

    before = position_of(game, ally_species)
    game.press(open_step(game, ally_species), settle=40)
    game.wait_for_move()
    check("the ally moves on the player's input", position_of(game, ally_species) != before)
    check("control returns to the first member", leader_species(game) == first_species)
    game.emulator.memory.write_byte(manual, 0)


def check_shiny_colors(game: Game) -> None:
    """Marks every Pokémon but the ally, so the picture shows shiny and normal colors side by side."""
    original_flags: dict[int, int] = {}
    game.screenshot(SHOTS / "check_normal.png")
    dungeon = game.read_u32(DUNGEON_POINTER)
    ally = next(member["entity"] for member in game.team() if not member["leads"])
    for slot in range(20):
        entity = game.read_u32(dungeon + 0x11314 + slot * 4)
        if in_main_memory(entity) and game.read_u32(entity) == 1 and entity != ally:
            flags = game.read_u32(entity + 0x70) + 0x120
            original_flags[flags] = game.read_u16(flags)
            game.emulator.memory.write_short(flags, original_flags[flags] | VISUAL_FLAG_SHINY)
    game.run(120)
    game.screenshot(SHOTS / "check_shiny.png")
    # A shiny that is beaten on the way to the stairs would join the team.
    for flags, value in original_flags.items():
        game.emulator.memory.write_short(flags, value)


def check_save(game: Game, manual: int) -> None:
    """Saves at the bed with each value of the setting, then restarts and loads."""
    state = str(PROJECT / "build" / "check_base.dst")
    game.emulator.savestate.save_file(state)

    for value in (1, 0):
        game.emulator.savestate.load_file(state)
        game.run(10)
        game.emulator.memory.write_byte(manual, value)
        saved = game.save_at_bed()
        game.emulator.reset()
        game.run(30)
        cleared = game.read_u8(manual) == 0
        loaded = game.load_save()
        survived = saved and cleared and loaded and game.read_u8(manual) == value
        check(f"a setting of {value} survives save and restart", survived)


def main() -> None:
    manual = patch_symbols()["gSettings"] + MANUAL_CONTROL_OFFSET
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    check("the patched game starts and reaches the first dungeon", len(game.team()) == 2)

    check_toggle(game, manual)
    check_ally_turn(game, manual)
    check_shiny_colors(game)

    game.clear_dungeon()
    check("memory set aside for later features is unused after the dungeon", unused_memory_is_clear(game))
    game.walk_to_team_base()
    game.screenshot(SHOTS / "check_base.png")
    check("memory set aside for later features is unused at the team base", unused_memory_is_clear(game))
    check_save(game, manual)

    pictures = [Image.open(SHOTS / f"check_{name}.png").convert("RGB") for name in ("normal", "shiny", "base")]
    sheet = Image.new("RGB", (sum(picture.width for picture in pictures), pictures[0].height))
    for index, picture in enumerate(pictures):
        sheet.paste(picture, (index * picture.width, 0))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.Resampling.NEAREST).save(SHOTS / "check_sheet.png")
    finish()


if __name__ == "__main__":
    main()
