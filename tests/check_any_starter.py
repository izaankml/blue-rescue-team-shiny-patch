"""Checks the story with a hero that the original game does not offer: scenes, and what partners say in a dungeon."""

from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, remove_enemies
from game import (
    LEADER_TURN_CODE,
    LEADER_TURN_WORD,
    PATCHED_ROM,
    PROJECT,
    SCENARIO_MAIN,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_any_starter.dst"
SHOTS = PROJECT / "build" / "shots"

# The hero lacks the poses of the original starters and the partner has them, so they need different times to move.
PIDGEOTTO, CHARMANDER = 17, 4
LAST_POKEMON = 420
MOODS = 4

CREATE_HERO_CALL = 0x0200CE48
CHOSEN_HERO, CHOSEN_PARTNER = 0x020EA190, 0x020EA192
LOAD_TALK_TEXT = 0x0217DF50
TOWN_PORTRAIT_LOADED = 0x021459C0
SPEAKER_PARTNER = 34

HP_OFFSET, BELLY_OFFSET = 0xE, 0x10C
DUNGEON_SELECT, DUNGEON_ENTER, GROUND_MAP = 0x0210FAF8, 0x0210FAFA, 0x0210FAF4
LAPIS_CAVE, LAPIS_CAVE_ENTRY = 10, 193
FUGITIVES_IN_LAPIS_CAVE = (11, 4)


def choose_pidgeotto(game: Game) -> dict:
    def choose(_address: int, _size: int) -> None:
        game.write_u16(CHOSEN_HERO, PIDGEOTTO)
        game.write_u16(CHOSEN_PARTNER, CHARMANDER)

    game.emulator.memory.register_exec(CREATE_HERO_CALL, choose)
    return {}


def read_text(game: Game, address: int) -> str:
    characters = bytearray()
    while len(characters) < 300 and (byte := game.read_u8(address + len(characters))):
        characters.append(byte)
    return characters.decode("latin-1")


def check_talk(game: Game) -> None:
    load_talk = patch_symbols()["LoadDungeonTalk"]
    texts = {}
    for species in range(1, LAST_POKEMON + 1):
        call_in_dungeon(game, load_talk, STUB_DATA, species, species % MOODS, True)
        texts[species] = read_text(game, STUB_DATA)
    bad = [species for species, text in texts.items() if not text.startswith("$m0") or "__" in text]
    check(f"every Pokémon has something to say as the partner ({bad[:10]})", not bad)
    call_in_dungeon(game, LOAD_TALK_TEXT, STUB_DATA, CHARMANDER, CHARMANDER % MOODS, True)
    check("an original partner keeps its own lines", texts[CHARMANDER] == read_text(game, STUB_DATA))


def check_first_night(game: Game) -> None:
    """The team celebrates at its new base with poses that only the original starters have."""
    game.emulator.savestate.load_file(str(STATE))
    game.run(2)
    remove_enemies(game)
    game.clear_dungeon()
    try:
        game.walk_to_team_base()
        reached = True
    except RuntimeError:
        reached = False
    game.screenshot(SHOTS / "check_any_starter_base.png")
    check("the story goes on to the team base", reached)


def check_waking_up(game: Game) -> None:
    """After a loss in Lapis Cave, the hero and the partner wake up and wait for each other's cues."""
    game.emulator.savestate.load_file(str(STATE))
    game.run(2)
    for variable in (DUNGEON_SELECT, DUNGEON_ENTER):
        game.write_u16(variable, LAPIS_CAVE)
    for index, value in enumerate(FUGITIVES_IN_LAPIS_CAVE):
        game.write_u8(SCENARIO_MAIN + index, value)
    speakers = []

    def on_loaded(_address: int, _size: int) -> None:
        if game.read_u32(LEADER_TURN_CODE) != LEADER_TURN_WORD:
            speakers.append(game.read_u16(game.emulator.memory.register_arm9.r4))

    game.emulator.memory.register_exec(TOWN_PORTRAIT_LOADED, on_loaded)
    for _ in range(60):
        team = game.team()
        if not team:
            break
        for member in team:
            game.write_u16(member["info"] + HP_OFFSET, 1)
            game.write_u32(member["info"] + BELLY_OFFSET, 0)
        game.press("A", "B", hold=4, settle=12)
        game.press("A", hold=4, settle=12)
    for _ in range(60):
        game.press("A", hold=4, settle=12)
    game.emulator.memory.register_exec(TOWN_PORTRAIT_LOADED, None)
    game.screenshot(SHOTS / "check_any_starter_lapis_cave.png")
    check(f"a loss leads back to the entrance ({game.read_u16(GROUND_MAP)})", game.read_u16(GROUND_MAP) == LAPIS_CAVE_ENTRY)
    check(f"the partner wakes up and speaks ({speakers})", speakers == [SPEAKER_PARTNER] * 2)


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon("any starter", choose_pidgeotto)
    game.emulator.memory.register_exec(CREATE_HERO_CALL, None)
    species = [member["species"] for member in game.team()]
    check(f"Pidgeotto leads Charmander ({species})", species == [PIDGEOTTO, CHARMANDER])
    game.emulator.savestate.save_file(str(STATE))
    check_talk(game)
    check_first_night(game)
    check_waking_up(game)
    finish()


if __name__ == "__main__":
    main()
