"""Checks the portraits beside a dialogue: that each species has one, and that speakers have their own colors.

Shares its opening, with every Pokémon shiny, with the suites on shinies.
"""

import struct

import check_shinies
from check_shinies import (
    ALWAYS_SHINY,
    CAN_CHANGE_LEADER_OFFSET,
    FLOOR_OFFSET,
    MEWTWO,
    MT_STEEL,
    PIDGEY,
    PURIST,
    SHOTS,
    SKARMORY,
    WESTERN_CAVE,
    reach_next_floor,
    set_dungeon,
    set_shiny,
    set_species,
    set_story_bosses_beaten,
    start,
    start_always_shiny,
    with_settings,
)
from checks import check, finish
from dungeon import call_in_dungeon, remove_enemies
from game import (
    DUNGEON_POINTER,
    FLAG_EXISTS,
    FLAG_SHINY,
    LEADER_TURN_CODE,
    LEADER_TURN_WORD,
    PATCHED_ROM,
    POKEMON_SIZE,
    PROJECT,
    ROSTER_POINTER,
    ROSTER_SIZE,
    SPECIES_OFFSET,
    Game,
    patch_symbols,
)

STATE = PROJECT / "build" / "check_portraits.dst"
PACKED = PROJECT / "assets" / "portraits.bin"

MONSTER_MAX = 424
EXPRESSION_COUNT = 13
PALETTE_SIZE = 64
ADDED_PORTRAITS_OFFSET = 0x10C5870
FILE_SLOTS = 0x020F85E8
FILE_SLOT_COUNT = 64
FILE_SLOT_SIZE = 16

# Species whose portraits the Red patch does not have: Castform's forms, Decoy, the statue, and others
WITHOUT_SHINY = (377, 378, 379, 420, 421, 422, 423)
BULBASAUR, PIDGEOTTO, PIKACHU, CASTFORM_SNOWY, MUNCHLAX = 1, 17, 25, 377, 420

# Where the game has just opened and loaded a portrait, in town and in a dungeon scene
TOWN_PORTRAIT_LOADED = 0x021459C0
SCENE_PORTRAIT_LOADED = 0x0215CBC4
# The numbers that stand for the hero and for the partner in town
SPEAKERS_HERO, SPEAKERS_PARTNER = (1, 6, 33), (2, 7, 34)
SCENE_HERO, SCENE_PARTNER = 425, 426

NORMAL, SHINY, ORIGINAL = "normal", "shiny", "original"


class Portraits:
    """Where the added portraits lie, as the patch's own table has it."""

    def __init__(self, game: Game) -> None:
        table = patch_symbols()["gAddedPortraits"]
        self.game = game
        self.packed = PACKED.read_bytes()
        self.locations = {}
        for species in range(MONSTER_MAX):
            for index, kind in enumerate((NORMAL, SHINY)):
                address = table + (species * 2 + index) * 4
                start_unit, size = game.read_u16(address), game.read_u16(address + 2)
                if size:
                    self.locations[species, kind] = (start_unit * 16, size * 16)

    def kind(self, file: int, species: int) -> str:
        """Which portrait of a species an open file holds."""
        entry = self.game.read_u32(file + 8)
        offset = self.game.read_u32(entry + 8)
        if offset < ADDED_PORTRAITS_OFFSET:
            return ORIGINAL
        for kind in (NORMAL, SHINY):
            if self.locations.get((species, kind), (None,))[0] == offset - ADDED_PORTRAITS_OFFSET:
                return kind
        return "of another species"


def unpack(packed: bytes) -> tuple[bytes, bytes, list[tuple[int, int]]]:
    """The palette, the start of the tiles, and the image list of a packed portrait, with its pointers followed
    in the way that the game does."""
    magic, images_offset, pointers_offset, _ = struct.unpack_from("<4sIII", packed)
    assert magic == b"SIR0"
    fixed, position, value, cursor = [], 0, 0, pointers_offset
    while True:
        byte = packed[cursor]
        cursor += 1
        value = value << 7 | byte & 0x7F
        if byte & 0x80:
            continue
        if value == 0:
            break
        position += value
        fixed.append(position)
        value = 0
    assert fixed == [4, 8, *range(images_offset, images_offset + EXPRESSION_COUNT * 8, 4)]
    images = [struct.unpack_from("<II", packed, images_offset + index * 8) for index in range(EXPRESSION_COUNT)]
    palette, tiles = images[0]
    return packed[palette:palette + PALETTE_SIZE], packed[tiles:tiles + 5], images


def check_files(portraits: Portraits) -> None:
    broken = []
    for (species, kind), (start_byte, size) in portraits.locations.items():
        palette, tiles, images = unpack(portraits.packed[start_byte:start_byte + size])
        if len(palette) != PALETTE_SIZE or tiles != b"AT4PX" or len(set(images)) != 1:
            broken.append((species, kind))
    check(f"all {len(portraits.locations)} added portraits are complete ({len(broken)} broken)", not broken)
    without_shiny = tuple(species for species in range(1, MONSTER_MAX) if (species, SHINY) not in portraits.locations)
    check(f"every Pokémon except {without_shiny} has a shiny portrait", without_shiny == WITHOUT_SHINY)


def open_slots(game: Game) -> int:
    return sum(game.read_u32(FILE_SLOTS + slot * FILE_SLOT_SIZE + 8) != 0 for slot in range(FILE_SLOT_COUNT))


def check_opening(game: Game, portraits: Portraits) -> None:
    start(game)
    symbols = patch_symbols()
    slots_before = open_slots(game)
    expected = {
        BULBASAUR: ORIGINAL,
        PIKACHU: ORIGINAL,
        PIDGEY: NORMAL,
        MUNCHLAX: ORIGINAL,
        MEWTWO: ORIGINAL,
        CASTFORM_SNOWY: None,
    }
    kinds, incomplete = {}, []
    for species in expected:
        file = call_in_dungeon(game, symbols["OpenPortrait"], species)
        kinds[species] = portraits.kind(file, species) if file else None
        if file:
            images = game.read_u32(file + 12)
            pointers = [game.read_u32(images + index * 4) for index in range(EXPRESSION_COUNT * 2)]
            # AT4PX, the mark of the compressed tiles
            if not all(pointers) or any(game.read_u32(tiles) != 0x50345441 for tiles in pointers[1::2]):
                incomplete.append(species)
            call_in_dungeon(game, symbols["CloseFile"], file)
    check(f"species open the original's portrait, or an added one where it has none ({kinds})", kinds == expected)
    check(f"an open portrait has a picture for every expression ({incomplete})", not incomplete)

    for _ in range(FILE_SLOT_COUNT + 6):
        file = call_in_dungeon(game, symbols["OpenPortrait"], PIDGEY)
        if not file:
            break
        call_in_dungeon(game, symbols["CloseFile"], file)
    check("opening and closing portraits uses up no files", file != 0 and open_slots(game) == slots_before)
    available = {
        species: call_in_dungeon(game, symbols["HasPortrait"], species, 0) & 0xFF
        for species in (BULBASAUR, PIDGEY, MUNCHLAX, CASTFORM_SNOWY)
    }
    check("the game is told which species have a portrait", list(available.values()) == [1, 1, 1, 0])


def climb_to_scene(game: Game, dungeon_id: int, last_floor: int, prepare=None) -> None:
    """Reaches a boss floor for the first time, and stops as its opening scene starts."""
    start(game, with_settings(PURIST))
    dungeon = game.read_u32(DUNGEON_POINTER)
    for floor in (1, last_floor - 1):
        set_dungeon(game, dungeon_id)
        game.write_u8(dungeon + FLOOR_OFFSET, floor)
        if floor > 1:
            set_story_bosses_beaten(game, False)
            if prepare is not None:
                prepare(dungeon)
        reach_next_floor(game)


def watch_scene(game: Game, portraits: Portraits) -> dict[tuple[int, int], set[str]]:
    """Presses through a scene. Gives the kinds of portraits of each speaker, with the species shown."""
    memory = game.emulator.memory
    registers = memory.register_arm9
    seen: dict[tuple[int, int], set[str]] = {}

    def on_loaded(_address: int, _size: int) -> None:
        if game.read_u32(LEADER_TURN_CODE) == LEADER_TURN_WORD and registers.r0:
            speaker = game.read_u16(registers.r8 + 4)
            seen.setdefault((speaker, registers.r6), set()).add(portraits.kind(registers.r0, registers.r6))

    memory.register_exec(SCENE_PORTRAIT_LOADED, on_loaded)
    for press in range(300):
        if game.team() and game.awaiting_move():
            break
        game.press("A", hold=4, settle=16)
        if press % 4 == 0 and seen:
            game.screenshot(SHOTS / f"check_portraits_scene_{len(seen)}.png")
    memory.register_exec(SCENE_PORTRAIT_LOADED, None)
    return seen


def check_scenes(game: Game, portraits: Portraits, hero: int, partner: int) -> None:
    for partner_shiny in (True, False):
        def color_team(_dungeon: int) -> None:
            for member in game.team():
                set_shiny(game, member["entity"], (member["species"] == partner) == partner_shiny)

        climb_to_scene(game, MT_STEEL, 9, color_team)
        seen = watch_scene(game, portraits)
        shiny_speaker, normal_speaker = (SCENE_PARTNER, SCENE_HERO) if partner_shiny else (SCENE_HERO, SCENE_PARTNER)
        kinds = {speaker: found for (speaker, _), found in seen.items()}
        check(f"Skarmory has normal colors in its scene ({seen})", kinds.get(SKARMORY) in ({ORIGINAL}, {NORMAL}))
        if shiny_speaker in kinds:
            check("the shiny team member speaks with a shiny portrait", kinds[shiny_speaker] == {SHINY})
        if normal_speaker in kinds:
            check("the other one speaks with a normal portrait", kinds[normal_speaker] == {ORIGINAL})
        check("someone in the team speaks", bool({SCENE_HERO, SCENE_PARTNER} & set(kinds)))

    def meet_shiny_mewtwo(dungeon: int) -> None:
        game.write_u8(dungeon + CAN_CHANGE_LEADER_OFFSET, 1)
        game.write_settings(ALWAYS_SHINY)

    climb_to_scene(game, WESTERN_CAVE, 99, meet_shiny_mewtwo)
    seen = watch_scene(game, portraits)
    check(f"a shiny Mewtwo speaks with a shiny portrait ({seen})", seen.get((MEWTWO, MEWTWO)) == {SHINY})


def change_in_roster(game: Game, species: int, new_species: int, shiny: bool) -> None:
    start_address = game.read_u32(ROSTER_POINTER)
    for slot in range(ROSTER_SIZE):
        pokemon = start_address + slot * POKEMON_SIZE
        flags = game.read_u16(pokemon)
        if flags & FLAG_EXISTS and game.read_u16(pokemon + SPECIES_OFFSET) == species:
            game.write_u16(pokemon, flags | FLAG_SHINY if shiny else flags & ~FLAG_SHINY)
            game.write_u16(pokemon + SPECIES_OFFSET, new_species)
            return
    raise RuntimeError("no such recruit")


def watch_town(game: Game, portraits: Portraits) -> dict[tuple[int, int], set[str]]:
    """Plays the story up to the team base. Gives the kinds of portraits of each speaker, with its species."""
    memory = game.emulator.memory
    registers = memory.register_arm9
    seen: dict[tuple[int, int], set[str]] = {}

    def on_loaded(_address: int, _size: int) -> None:
        if game.read_u32(LEADER_TURN_CODE) != LEADER_TURN_WORD:
            box = registers.r4
            speaker, species = game.read_u16(box), game.read_u16(box + 2)
            seen.setdefault((speaker, species), set()).add(portraits.kind(game.read_u32(box + 0x20), species))

    memory.register_exec(TOWN_PORTRAIT_LOADED, on_loaded)
    game.walk_to_team_base()
    memory.register_exec(TOWN_PORTRAIT_LOADED, None)
    return seen


def check_town(game: Game, portraits: Portraits, hero: int, partner: int) -> None:
    start(game, with_settings(PURIST))
    remove_enemies(game)
    game.clear_dungeon()
    game.emulator.savestate.save_file(str(STATE))
    for new_hero, hero_shiny, new_partner, partner_shiny, hero_kind, partner_kind in (
        (hero, False, partner, True, ORIGINAL, SHINY),
        (PIDGEOTTO, True, PIDGEY, False, SHINY, NORMAL),
    ):
        game.emulator.savestate.load_file(str(STATE))
        game.run(2)
        change_in_roster(game, hero, new_hero, hero_shiny)
        change_in_roster(game, partner, new_partner, partner_shiny)
        seen = watch_town(game, portraits)
        for name, speakers, species, expected in (
            ("hero", SPEAKERS_HERO, new_hero, hero_kind),
            ("partner", SPEAKERS_PARTNER, new_partner, partner_kind),
        ):
            kinds = {kind for (speaker, shown), found in seen.items() if speaker in speakers and shown == species for kind in found}
            check(f"a {name} of species {species} speaks in town with its {expected} portrait ({kinds})", kinds == {expected})
        team = SPEAKERS_HERO + SPEAKERS_PARTNER
        others = {kind for (speaker, _), found in seen.items() if speaker not in team for kind in found}
        check(f"the other characters in town keep their normal portraits ({others})", others <= {ORIGINAL, NORMAL})


def main() -> None:
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    hero, partner, _ = start_always_shiny(game)
    portraits = Portraits(game)
    check_files(portraits)
    check_opening(game, portraits)
    check_scenes(game, portraits, hero, partner)
    check_town(game, portraits, hero, partner)
    finish()


if __name__ == "__main__":
    main()
