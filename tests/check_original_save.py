"""Makes a save with the original game, then loads it in the patched one."""

from checks import check, finish
from game import BASE_ROM, DEFAULT_SETTINGS, FLAG_EXISTS, PATCHED_ROM, POKEMON_SIZE, PROJECT, ROSTER_POINTER, Game
from session import SAVE_SIZE

BACKUP = PROJECT / "build" / "original_game.sav"
EXTRA_ROSTER_INDEX = 413


def main() -> None:
    game = Game(BASE_ROM)
    game.start_first_dungeon()
    game.clear_dungeon()
    game.walk_to_team_base()
    check("the original game saves at the bed", game.save_at_bed())
    check("the original game's save can be copied", game.emulator.backup.export_file(str(BACKUP)))

    game.emulator.open(str(PATCHED_ROM))
    game.emulator.backup.import_file(str(BACKUP), SAVE_SIZE)
    game.emulator.reset()
    check("the patched game loads the original game's save", game.load_save())
    check("the loaded save has the default settings", game.settings() == DEFAULT_SETTINGS)
    recruits = game.roster()
    check(f"none of the {len(recruits)} Pokémon in the loaded save are shiny", len(recruits) >= 2 and not any(recruits.values()))
    extra_spot = game.read_u32(ROSTER_POINTER) + EXTRA_ROSTER_INDEX * POKEMON_SIZE
    check("the extra roster spot is empty", game.read_u16(extra_spot) & FLAG_EXISTS == 0)
    game.run(600)
    game.screenshot(PROJECT / "build" / "shots" / "check_original_save.png")
    finish()


if __name__ == "__main__":
    main()
