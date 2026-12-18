"""Checks one shiny from joining to a save that is loaded again, next to a partner with normal colors.

Shares its opening, with every Pokémon shiny, with check_shinies.py and check_shiny_bosses.py, so the
three can run side by side.
"""

import check_shinies
from check_shinies import (
    FRIEND_AREAS_POINTER,
    PURIST,
    SHOTS,
    TOWN_SPRITE_READY,
    quicksave,
    reach_next_floor,
    recruit,
    set_shiny,
    start_always_shiny,
    team_colors,
    with_settings,
)
from checks import check, finish
from dungeon import remove_enemies
from game import LEADER_TURN_CODE, LEADER_TURN_WORD, PATCHED_ROM, PROJECT, Game

STATE = PROJECT / "build" / "check_shiny_journey.dst"


def check_journey(game: Game, hero: int, partner: int) -> None:
    recruited, friend_area = recruit(game)
    expected = {hero: True, partner: True, recruited: True}
    check("a shiny joins after a fight", team_colors(game) == expected)
    game.screenshot(SHOTS / "check_shinies_joined.png")

    set_shiny(game, next(member["entity"] for member in game.team() if member["species"] == partner), False)
    expected[partner] = False
    reach_next_floor(game)
    check("colors stay the same on the next floor", team_colors(game) == expected)

    quicksave(game)
    game.emulator.reset()
    game.run(30)
    if not game.resume_quicksave():
        raise RuntimeError("the quicksave did not lead back to the dungeon")
    check("colors stay the same after a quicksave", team_colors(game) == expected)
    game.screenshot(SHOTS / "check_shinies_quicksave.png")

    sprites: dict[int, int] = {}
    registers = game.emulator.memory.register_arm9

    def on_town_sprite(_address: int, _size: int) -> None:
        # The dungeon's code uses the same addresses.
        if game.read_u32(LEADER_TURN_CODE) != LEADER_TURN_WORD:
            sprites[registers.r7 & 0xFFFF] = game.read_u16(registers.r4 + 0x72)

    game.emulator.memory.register_exec(TOWN_SPRITE_READY, on_town_sprite)
    remove_enemies(game)
    game.write_settings(with_settings(PURIST))
    game.clear_dungeon()
    check("the roster has the same colors after the dungeon", game.roster() == expected)
    check("the shiny opened its Friend Area", bool(game.read_u8(game.read_u32(FRIEND_AREAS_POINTER) + friend_area)))
    game.walk_to_team_base()
    check("the hero is drawn shiny in town", sprites.get(hero) == hero)
    check("the partner is drawn with normal colors in town", sprites.get(partner) == 0)
    others = {species: mark for species, mark in sprites.items() if species not in expected}
    check(f"the {len(others)} other characters in town have normal colors", len(others) > 0 and not any(others.values()))

    check("the game saves at the bed", game.save_at_bed())
    game.emulator.reset()
    game.run(30)
    check("the save loads", game.load_save())
    check("the roster has the same colors after loading", game.roster() == expected)
    game.run(600)
    game.screenshot(SHOTS / "check_shinies_loaded.png")


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    hero, partner, _ = start_always_shiny(game)
    check_journey(game, hero, partner)
    finish()


if __name__ == "__main__":
    main()
