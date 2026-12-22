"""Checks Pokémon drawn from spare sprite memory: they look the same as in the game's own sprite slots,
in every frame, and a team of any body size leaves all the wild slots free, also in a boss room."""

import zlib
from collections.abc import Callable

from PIL import Image, ImageChops

import check_shinies
from check_shinies import (
    CAN_CHANGE_LEADER_OFFSET,
    DIRECTION_OFFSET,
    FLOOR_OFFSET,
    HP_OFFSET,
    PURIST,
    info_of,
    quicksave,
    reach_next_floor,
    set_dungeon,
    set_shiny,
    set_species,
    set_story_bosses_beaten,
    start,
    with_settings,
)
from checks import check, finish
from dungeon import call_in_dungeon, remove_enemies, wild_pokemon
from game import DUNGEON_POINTER, PATCHED_ROM, PROJECT, ROSTER_POINTER, Game, patch_symbols

STATE = PROJECT / "build" / "check_spare_sprites.dst"
SHOTS = PROJECT / "build" / "shots"

CHARMANDER, ALAKAZAM, GYARADOS, LAPRAS, GROUDON = 4, 65, 130, 131, 411
LARGE = 4  # Their body size, apart from Charmander and Alakazam
MAGMA_CAVERN_PIT = 16
GROUDON_FLOOR = 3

TEAM_SLOTS = 0x021C2950
TEAM_SLOT_COUNT = 6
FIRST_WILD_TILE = 0xA0
FIRST_SPARE_TILE = 0x400
FIRST_SPARE_SLOT = 32
SPRITE_TILE_OFFSET = 0x68
PALETTE_OFFSET = 0x4E
DUNGEON_TEAM_OFFSET = 0x6780
DUNGEON_MON_SIZE = 84
DUNGEON_MON_SPECIES_OFFSET = 12

SPRITE_PALETTES = 0x05000200
PALETTE_COLORS = 16
SPARE_SPRITE_SIZE = 0x428
SPARE_COLORS_OFFSET = 0x400

MOVES_OFFSET = 0xF4
MOVE_SIZE = 6
MOVE_ID_OFFSET = 2
MOVE_PP_OFFSET = 4
POISON_OFFSET = 0x9B
STATUS_POISONED = 2
INVISIBLE_STATUS_OFFSET = 0xC7
INVISIBLE = 1
WEATHER_MOVES = {"A": 0xC, "B": 0x8D, "X": 0xDF, "Y": 0xE}  # Rain Dance, Sandstorm, Sunny Day, Hail

DUNGEON_SCREEN = (0, 192, 256, 384)
# Animations can be out of step in these, so only the colors of their conversions are compared.
SCENES_OUT_OF_STEP = ("floor change", "weather")
# The random numbers for what is only seen, such as where an animation starts. Dungeons have their own for play.
RANDOM_STATE = 0x020E9FC0
RANDOM_SEED = 1


def set_team_species(game: Game, species: tuple[int, ...]) -> None:
    team = game.read_u32(ROSTER_POINTER) + DUNGEON_TEAM_OFFSET
    for slot, (member, each) in enumerate(zip(game.team(), species)):
        game.write_u16(member["info"] + 2, each)
        game.write_u16(member["info"] + 4, each)
        game.write_u16(team + slot * DUNGEON_MON_SIZE + DUNGEON_MON_SPECIES_OFFSET, each)


def set_team_of_four(game: Game) -> None:
    """Gives the team two more members, and every member 4 stars, from the next floor on."""
    team = game.read_u32(ROSTER_POINTER) + DUNGEON_TEAM_OFFSET
    for slot in (2, 3):
        for byte in range(DUNGEON_MON_SIZE):
            game.write_u8(team + slot * DUNGEON_MON_SIZE + byte, game.read_u8(team + DUNGEON_MON_SIZE + byte))
        game.write_u16(team + slot * DUNGEON_MON_SIZE + DUNGEON_MON_SPECIES_OFFSET, GYARADOS)
    set_team_species(game, (GYARADOS, LAPRAS))


def sprite_tile(game: Game, entity: int) -> int:
    return game.read_u16(entity + SPRITE_TILE_OFFSET)


def team_tiles(game: Game) -> list[int]:
    return [sprite_tile(game, member["entity"]) for member in game.team()]


class Recording:
    """Every frame of the dungeon's screen while it is on, with the name of the scene it belongs to."""

    def __init__(self, game: Game) -> None:
        self.game = game
        self.frames: list[tuple[str, bytes]] = []
        self.scene = ""
        self.run = game.run
        self.spare_sprites = patch_symbols()["sSpareSprites"]
        self.last_converted: dict[int, list[int]] = {}
        self.color_checks = 0
        self.wrong_colors: list[tuple[str, int]] = []
        game.run = self.record

    def record(self, frames: int) -> None:
        for _ in range(frames):
            self.run(1)
            screen = self.game.emulator.screenshot().crop(DUNGEON_SCREEN).convert("RGB")
            self.frames.append((self.scene, zlib.compress(screen.tobytes(), 1)))
            self.compare_colors()

    def read_colors(self, address: int) -> list[int]:
        return [self.game.read_u16(address + color * 2) for color in range(1, PALETTE_COLORS)]

    def compare_colors(self) -> None:
        """A spare sprite may be converted one frame before the palette of that frame is on the screen."""
        for member in self.game.team():
            spare = sprite_tile(self.game, member["entity"]) - FIRST_SPARE_TILE
            if spare < 0:
                continue
            palette = self.game.read_u8(member["entity"] + PALETTE_OFFSET)
            shown = self.read_colors(SPRITE_PALETTES + palette * PALETTE_COLORS * 2)
            converted = self.read_colors(self.spare_sprites + spare * SPARE_SPRITE_SIZE + SPARE_COLORS_OFFSET)
            if spare in self.last_converted:
                self.color_checks += 1
                if shown not in (converted, self.last_converted[spare]):
                    self.wrong_colors.append((self.scene, len(self.frames)))
            self.last_converted[spare] = converted

    def stop(self) -> None:
        self.game.run = self.run


def walk(game: Game) -> None:
    for key in ("DOWN", "LEFT", "UP", "RIGHT") * 2:
        game.press(key, hold=12, settle=12)


def restart_team_animations(game: Game) -> None:
    """Starts the team's animations at the same random place in every recording."""
    symbols = patch_symbols()
    for member in game.team():
        animation = call_in_dungeon(game, symbols["ChooseMonsterAnimation"], member["entity"])
        game.write_u32(RANDOM_STATE, RANDOM_SEED)
        call_in_dungeon(game, symbols["StartMonsterAnimation"], member["entity"], animation)


def play_scenes(game: Game, recording: Recording) -> None:
    """The same buttons every time, so two recordings differ only in how the team is drawn."""

    def scene(name: str, play: Callable[[], None]) -> None:
        recording.scene = name
        play()
        game.wait_for_move()

    def attack() -> None:
        for _ in range(3):
            game.press("A", hold=4, settle=90)

    def turn_shiny() -> None:
        for member in game.team():
            set_shiny(game, member["entity"], True)
        walk(game)

    def set_invisible(status: int) -> None:
        for member in game.team():
            game.write_u8(member["info"] + INVISIBLE_STATUS_OFFSET, status)
        walk(game)

    def use_weather_moves() -> None:
        leader = next(member for member in game.team() if member["leads"])
        flags = game.read_u8(leader["info"] + MOVES_OFFSET)
        for slot, (key, move) in enumerate(WEATHER_MOVES.items()):
            address = leader["info"] + MOVES_OFFSET + slot * MOVE_SIZE
            game.write_u8(address, flags)
            game.write_u16(address + MOVE_ID_OFFSET, move)
            game.write_u8(address + MOVE_PP_OFFSET, 9)
        for key in WEATHER_MOVES:
            game.press("L", key, hold=6, settle=240)
            game.wait_for_move()
            game.screenshot(SHOTS / f"check_spare_sprites_weather_{key}.png")

    scene("floor change", lambda: reach_next_floor(game))
    remove_enemies(game)
    restart_team_animations(game)
    scene("standing", lambda: game.run(180))
    scene("walking", lambda: walk(game))
    scene("attacking", attack)
    scene("shiny", turn_shiny)
    scene("invisible", lambda: set_invisible(INVISIBLE))
    scene("visible again", lambda: set_invisible(0))
    # Last, because a frame dropped here moves the particles and the text out of step.
    scene("weather", use_weather_moves)


def record_team(game: Game, species: tuple[int, ...], in_spare_memory: bool) -> tuple[Recording, list[int]]:
    """Plays the scenes with the team in the game's slots, or with those slots taken."""
    start(game, with_settings(PURIST))
    set_team_species(game, species)

    def take_team_slots(_address: int, _size: int) -> None:
        for slot in range(TEAM_SLOT_COUNT):
            game.write_u8(TEAM_SLOTS + slot, 1)

    search = patch_symbols()["FindTeamSpriteSlots"]
    if in_spare_memory:
        game.emulator.memory.register_exec(search, take_team_slots)
    recording = Recording(game)
    try:
        play_scenes(game, recording)
    finally:
        recording.stop()
        game.emulator.memory.register_exec(search, None)
    return recording, team_tiles(game)


def to_image(frame: bytes) -> Image.Image:
    return Image.frombytes("RGB", (256, 192), zlib.decompress(frame))


def save_difference(name: str, expected: bytes, actual: bytes) -> None:
    sheet = Image.new("RGB", (768, 192))
    first, second = to_image(expected), to_image(actual)
    for column, image in enumerate((first, second, ImageChops.difference(first, second))):
        sheet.paste(image, (column * 256, 0))
    sheet.save(SHOTS / f"check_spare_sprites_{name.replace(' ', '_')}.png")


def check_same_picture(game: Game) -> None:
    species = (LAPRAS, CHARMANDER)
    own, own_tiles = record_team(game, species, in_spare_memory=False)
    spare, spare_tiles = record_team(game, species, in_spare_memory=True)
    check(f"the team is in the game's own slots first ({own_tiles})", all(tile < FIRST_SPARE_TILE for tile in own_tiles))
    check(f"and then in spare memory ({spare_tiles})", all(tile >= FIRST_SPARE_TILE for tile in spare_tiles))

    for scene in dict.fromkeys(name for name, _ in own.frames):
        if scene in SCENES_OUT_OF_STEP:
            continue
        expected = [frame for name, frame in own.frames if name == scene]
        actual = [frame for name, frame in spare.frames if name == scene]
        different = [index for index, (a, b) in enumerate(zip(expected, actual)) if a != b]
        check(
            f"{scene}: the same picture in {len(expected)} frames ({len(different)} differ)",
            len(expected) == len(actual) and not different,
        )
        if different:
            middle = different[len(different) // 2]
            save_difference(scene, expected[middle], actual[middle])
    in_weather = sum(name == "weather" for name, _ in spare.frames)
    check(
        f"every conversion has the colors on the screen ({spare.color_checks} compared, {in_weather} frames of weather,"
        f" {len(spare.wrong_colors)} wrong: {spare.wrong_colors[:5]})",
        spare.color_checks > in_weather > 0 and not spare.wrong_colors,
    )


def check_wild_slots(game: Game) -> None:
    """Four Pokémon of 4 stars take none of the sixteen wild slots, also after a quicksave."""
    start(game, with_settings(PURIST))
    set_team_of_four(game)
    reach_next_floor(game)

    def check_team(when: str) -> None:
        tiles = sorted(team_tiles(game))
        wild = [sprite_tile(game, entity) for entity in wild_pokemon(game)]
        check(f"{when}, all four are on the floor, three in spare memory ({tiles})", tiles == [0x40, 0x400, 0x401, 0x402])
        check(f"{when}, the wild Pokémon have the first wild slots ({wild})", min(wild, default=0) == FIRST_WILD_TILE)

    check_team("with four large Pokémon")
    game.screenshot(SHOTS / "check_spare_sprites_four.png")
    quicksave(game)
    game.emulator.reset()
    game.run(30)
    if not game.resume_quicksave():
        raise RuntimeError("the quicksave did not lead back to the dungeon")
    check_team("after a quicksave")
    game.screenshot(SHOTS / "check_spare_sprites_four_quicksave.png")


def check_boss_room(game: Game) -> None:
    """The bosses are placed before the team, and Groudon and Alakazam need five wild slots."""
    start(game, with_settings(PURIST))
    set_dungeon(game, MAGMA_CAVERN_PIT)
    set_story_bosses_beaten(game, True)
    game.write_u8(game.read_u32(DUNGEON_POINTER) + CAN_CHANGE_LEADER_OFFSET, 1)
    game.write_u8(game.read_u32(DUNGEON_POINTER) + FLOOR_OFFSET, GROUDON_FLOOR - 1)
    set_team_of_four(game)
    # Alakazam leaves before the first turn, so the room is read while the team is placed.
    bosses: set[int] = set()

    def read_room(_address: int, _size: int) -> None:
        bosses.update(game.read_u16(info_of(game, entity) + 2) for entity in wild_pokemon(game))

    search = patch_symbols()["FindTeamSpriteSlots"]
    game.emulator.memory.register_exec(search, read_room)
    reach_next_floor(game)
    game.emulator.memory.register_exec(search, None)
    tiles = sorted(team_tiles(game))
    check(f"Groudon and Alakazam are placed before the team ({sorted(bosses)})", {ALAKAZAM, GROUDON} <= bosses)
    check(f"all four large team members are too ({tiles})", tiles == [0x40, 0x400, 0x401, 0x402])
    game.screenshot(SHOTS / "check_spare_sprites_groudon.png")


def defeat_and_recruit(game: Game, wild: int) -> None:
    leader = next(member for member in game.team() if member["leads"])
    facing = game.read_u8(leader["info"] + DIRECTION_OFFSET)
    for _ in range(12):
        game.write_u16(info_of(game, wild) + HP_OFFSET, 1)
        game.write_u16(leader["info"] + HP_OFFSET, 30)
        game.write_u8(leader["info"] + DIRECTION_OFFSET, facing)
        game.press("A", hold=4, settle=110)
        if game.read_u16(info_of(game, wild) + HP_OFFSET) == 0 or not game.awaiting_move():
            break
    for step in range(60):
        if len(game.team()) == 3 and game.awaiting_move():
            return
        game.advance_story(step)
    raise RuntimeError("the Pokémon never joined")


def check_join_and_faint(game: Game) -> None:
    """A large newcomer is drawn from spare memory, and gives its place up when it faints."""
    wild = start(game)
    # The floor has loaded the sprites of only the Pokémon that live on it.
    for species in (GYARADOS, LAPRAS):
        call_in_dungeon(game, patch_symbols()["LoadPokemonSprite"], species, 0)
    set_team_species(game, (GYARADOS, LAPRAS))
    set_species(game, wild, GYARADOS)
    set_shiny(game, wild, True)
    defeat_and_recruit(game, wild)
    tiles = team_tiles(game)
    check(f"a large Pokémon joins two others ({tiles})", tiles == [0x40, 0x400, 0x401])
    game.run(60)
    game.screenshot(SHOTS / "check_spare_sprites_joined.png")

    find_slots = patch_symbols()["FindTeamSpriteSlots"]
    check("another would get the third spare sprite", call_in_dungeon(game, find_slots, LARGE) == FIRST_SPARE_SLOT + 2)
    newcomer = game.team()[2]
    game.write_u16(newcomer["info"] + HP_OFFSET, 1)
    for offset, value in enumerate((STATUS_POISONED, 99, 1, 1)):
        game.write_u8(newcomer["info"] + POISON_OFFSET + offset, value)
    for _ in range(4):
        if len(game.team()) == 2:
            break
        remove_enemies(game)
        game.press("A", "B", hold=2, settle=40)
        game.wait_for_move()
    tiles = team_tiles(game)
    check(f"the newcomer faints, and the others keep their places ({tiles})", tiles == [0x40, 0x400])
    check("its spare sprite is free again", call_in_dungeon(game, find_slots, LARGE) == FIRST_SPARE_SLOT + 1)


def main() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    check_shinies.STATE = STATE
    game = Game(PATCHED_ROM)
    game.start_first_dungeon()
    game.emulator.savestate.save_file(str(STATE))

    check_wild_slots(game)
    check_boss_room(game)
    check_join_and_faint(game)
    check_same_picture(game)
    finish()


if __name__ == "__main__":
    main()
