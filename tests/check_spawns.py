"""Checks the Pokémon Blue gains: Red's exclusives and Munchlax."""

import check_shinies
from check_shinies import MAX_HP_OFFSET, PURIST, info_of, reach_next_floor, start, with_settings
from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, wild_pokemon
from game import PATCHED_ROM, PROJECT, Game, patch_symbols

STATE = PROJECT / "build" / "check_spawns.dst"
SHOTS = PROJECT / "build" / "shots"

RED_EXCLUSIVES = {"Porygon": 137, "Feebas": 374, "Milotic": 375, "Plusle": 336, "Mantine": 251, "Roselia": 340}
SNORLAX, WAILMER, MUNCHLAX = 143, 345, 420
# HP, Attack, Sp. Atk., Defense, and Sp. Def. in the original game
WAILMER_STATS = (40, 10, 10, 10, 10)
SNORLAX_STATS = (33, 7, 8, 8, 7)
SNORLAX_LAST_LEVEL_EXP = 2330310
GET_BASE_HP = 0x0205AEE0
GET_BASE_OFFENSIVE_STAT = 0x0205AE6C
GET_BASE_DEFENSIVE_STAT = 0x0205AE4C
GET_LEVEL_UP_ENTRY = 0x0205A8B0
LEVEL_UP_ENTRY_SIZE = 12
IS_EXCLUSIVE_UNLOCKED = 0x02069BD0
PICK_FLOOR_MONSTER = 0x021419D4
LOAD_POKEMON_SPRITE = 0x021804BC
GET_SPRITE_DATA = 0x02180598
LEVEL_OFFSET = 9
QUIET = with_settings(PURIST, recruit_non_shiny=0)


def check_exclusives(game: Game) -> None:
    start(game, QUIET)
    for name, species in RED_EXCLUSIVES.items():
        unlocked = call_in_dungeon(game, IS_EXCLUSIVE_UNLOCKED, species) & 0xFF
        call_in_dungeon(game, LOAD_POKEMON_SPRITE, species, 0)
        sprite = call_in_dungeon(game, GET_SPRITE_DATA, species)
        check(f"{name} may appear and has a sprite", unlocked == 1 and sprite != 0)


def check_munchlax(game: Game) -> None:
    odds = patch_symbols()["gMunchlaxSpawnOdds"]
    start(game, QUIET)
    game.write_u16(odds, 1)
    picked = call_in_dungeon(game, PICK_FLOOR_MONSTER, 0) & 0xFFFF
    check(f"Munchlax can be picked for a floor ({picked})", picked == MUNCHLAX)
    picked = call_in_dungeon(game, PICK_FLOOR_MONSTER, 1) & 0xFFFF
    check(f"but not for a Monster House ({picked})", picked != MUNCHLAX)

    reach_next_floor(game)
    game.run(60)
    wild = wild_pokemon(game)
    species = [game.read_u16(info_of(game, entity) + 2) for entity in wild]
    levels = [game.read_u8(info_of(game, entity) + LEVEL_OFFSET) for entity in wild]
    check(f"Munchlax spawns on a floor ({species})", len(wild) > 0 and all(each == MUNCHLAX for each in species))
    check(f"at level 1 ({levels})", all(level == 1 for level in levels))
    game.screenshot(SHOTS / "check_spawns_munchlax.png")
    max_hp = {game.read_u16(info_of(game, entity) + MAX_HP_OFFSET) for entity in wild}
    check(f"with Wailmer's HP ({max_hp})", max_hp == {WAILMER_STATS[0]})


def base_stats(game: Game, species: int) -> tuple[int, ...]:
    """HP, Attack, Sp. Atk., Defense, and Sp. Def., as the game's own functions give them."""
    return (
        call_in_dungeon(game, GET_BASE_HP, species),
        *(call_in_dungeon(game, GET_BASE_OFFENSIVE_STAT, species, stat) for stat in (0, 1)),
        *(call_in_dungeon(game, GET_BASE_DEFENSIVE_STAT, species, stat) for stat in (0, 1)),
    )


def growth(game: Game, species: int) -> list[bytes]:
    """The exp needed for some levels, and the stats gained at them."""
    entries = []
    for level in (2, 10, 50, 100):
        call_in_dungeon(game, GET_LEVEL_UP_ENTRY, STUB_DATA, species, level)
        entries.append(bytes(game.read_u8(STUB_DATA + offset) for offset in range(LEVEL_UP_ENTRY_SIZE)))
    return entries


def check_munchlax_growth(game: Game) -> None:
    start(game, QUIET)
    munchlax, wailmer, snorlax = (base_stats(game, species) for species in (MUNCHLAX, WAILMER, SNORLAX))
    check(f"Munchlax has Wailmer's base stats ({munchlax})", munchlax == wailmer == WAILMER_STATS)
    check(f"Snorlax keeps its own ({snorlax})", snorlax == SNORLAX_STATS)
    # Snorlax comes between the two, so that the game does not answer from the data it loaded last.
    munchlax, snorlax, wailmer = (growth(game, species) for species in (MUNCHLAX, SNORLAX, WAILMER))
    check("Munchlax grows like Wailmer", munchlax == wailmer)
    last_level_exp = int.from_bytes(snorlax[-1][:4], "little")
    check(f"Snorlax grows as before ({last_level_exp} exp at level 100)", last_level_exp == SNORLAX_LAST_LEVEL_EXP)


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))

    check_exclusives(game)
    check_munchlax(game)
    check_munchlax_growth(game)
    finish()


if __name__ == "__main__":
    main()
