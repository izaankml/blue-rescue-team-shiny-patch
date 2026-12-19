"""Checks the story with a hero that the original game does not offer: scenes, and what partners say in a dungeon."""

from pathlib import Path

from PIL import Image

from check_town_menus import TEAM_BASE_MAP, finish_base
from checks import check, finish
from dungeon import STUB_DATA, call_in_dungeon, remove_enemies
from game import (
    FLAG_EXISTS,
    FLAG_SHINY,
    LEADER_TURN_CODE,
    LEADER_TURN_WORD,
    PATCHED_ROM,
    POKEMON_SIZE,
    PROJECT,
    ROSTER_POINTER,
    ROSTER_SIZE,
    SCENARIO_MAIN,
    SPECIES_OFFSET,
    Game,
    patch_symbols,
)
from town import continue_on_map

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

# A character's sprite in town
DRAWN_X_OFFSET, DRAWN_Y_OFFSET, DRAWN_POSE_OFFSET = 0xC, 0xE, 0x20
FIRST_FRAME_OFFSET, SPECIES_SPRITES_OFFSET, TEAM_PLACE_OFFSET = 0x28, 0x4C, 0x71
FRAME_SIZE = 12
HERO_PLACE, PARTNER_PLACE, NO_PLACE = 1, 2, 0

# Draws one part of a picture, from the part and the sprite's block at this offset
DRAW_PART = 0x020021C4
DRAWN_OFFSET = 8
PART_SIZE, LAST_PART = 10, (0xFFFF, 0xFFFF)
PART_MIRRORED = 0x1000
# Width and height in tiles, by shape and size
PART_SIZES = (
    ((1, 1), (2, 2), (4, 4), (8, 8)),
    ((2, 1), (4, 1), (4, 2), (8, 4)),
    ((1, 2), (1, 4), (2, 4), (4, 8)),
)

STANDING, SLEEPING, HURT, IDLE, HOPPING, CHARGING = 0, 5, 6, 7, 10, 11
TREMBLING, CHEERING, NODDING = 16, 17, 22
FIRST_STORY_POSE = 13
# The poses that the hero and the partner take in the story: the animations each is made of, and how many frames
# the original starters' own lasts. Cheering is a whole animation.
MADE_UP_POSES = {
    15: ((IDLE, CHARGING), 19),
    TREMBLING: ((HURT,), 28),
    19: ((HURT,), 24),
    20: ((IDLE, SLEEPING), 24),
    21: ((IDLE,), 132),
    NODDING: ((IDLE,), 42),
    23: ((IDLE,), 4),
    24: ((IDLE,), 60),
    25: ((HURT,), 4),
    26: ((SLEEPING,), 80),
    27: ((SLEEPING,), 12),
}
# The poses that bend the body over the feet, and the most that a row of tiles moves
BENT_POSES = (20, 21, NODDING, 23, 24)
LEAST_BEND, MOST_BEND = 2, 8
DOWN, RIGHT, UP, LEFT = 0, 2, 4, 6
# The keys that face the hero each way, and the side it turns to for a nod
NOD_SIDES = {DOWN: (("LEFT", "DOWN"), LEFT), RIGHT: (("LEFT", "RIGHT"), RIGHT), UP: (("LEFT", "UP"), LEFT)}
# One of them small, one with animations of its own under the same numbers, and two drawn in several parts
CHARIZARD, LATIOS, RAYQUAZA = 6, 409, 412
POSING_HEROES = ((PIDGEOTTO, False), (CHARIZARD, True), (LATIOS, False), (RAYQUAZA, True))
PICTURE_SIZE = 96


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


def check_first_night(game: Game, state: Path, picture: str) -> None:
    """The team celebrates at its new base with poses that only the original starters have."""
    game.emulator.savestate.load_file(str(state))
    game.run(2)
    remove_enemies(game)
    game.clear_dungeon()
    poses = set()
    start_animation = patch_symbols()["StartTownAnimation"]
    registers = game.emulator.memory.register_arm9

    def on_animation(_address: int, _size: int) -> None:
        if registers.r2 >= FIRST_STORY_POSE:
            poses.add((game.read_u8(registers.r0 + TEAM_PLACE_OFFSET), registers.r2))

    game.emulator.memory.register_exec(start_animation, on_animation)
    try:
        game.walk_to_team_base()
        reached = True
    except RuntimeError:
        reached = False
    game.emulator.memory.register_exec(start_animation, None)
    game.screenshot(SHOTS / picture)
    check("the story goes on to the team base", reached)
    check(
        f"the hero and the partner cheer on the way ({sorted(poses)})",
        {(HERO_PLACE, CHEERING), (PARTNER_PLACE, CHEERING)} <= poses,
    )


def read_s16(game: Game, address: int) -> int:
    value = game.read_u16(address)
    return value - 0x10000 if value & 0x8000 else value


def read_frames(game: Game, address: int) -> list[tuple[int, int, int, int]]:
    """The duration, picture, and movement of each frame in an animation."""
    frames = []
    while duration := game.read_u8(address):
        frames.append((duration, *(read_s16(game, address + offset) for offset in (2, 4, 6))))
        address += FRAME_SIZE
    return frames


def part_tiles(game: Game, part: int) -> list[tuple[int, int, int]]:
    """The number and the place of each tile in a part of a picture."""
    shape_and_y, size_and_x, tile_and_palette = (game.read_u16(part + offset) for offset in (4, 6, 8))
    width, height = PART_SIZES[shape_and_y >> 14][size_and_x >> 14]
    left, top = (size_and_x & 0x1FF) - 0x100, (shape_and_y & 0x3FF) - 0x200
    tiles = []
    for tile in range(width * height):
        row, column = divmod(tile, width)
        if size_and_x & PART_MIRRORED:
            column = width - 1 - column
        tiles.append(((tile_and_palette & 0x3FF) + tile, left + column * 8, top + row * 8))
    return tiles


def is_bent(own: list[tuple[int, int, int]], drawn: list[tuple[int, int, int]], forward: int) -> bool:
    """Whether the same tiles are drawn with the feet in place and the others lowered, the upper ones the furthest."""
    if [tile for tile, _, _ in own] != [tile for tile, _, _ in drawn]:
        return False
    moves = sorted((y, drawn_y - y, drawn_x - x) for (_, x, y), (_, drawn_x, drawn_y) in zip(own, drawn))
    feet = [(down, aside) for y, down, aside in moves if y + 8 >= 0]
    body = [(down, aside) for y, down, aside in moves if y + 8 < 0]
    return (
        all(move == (0, 0) for move in feet)
        and all(LEAST_BEND <= down <= MOST_BEND for down, _ in body)
        and all(0 < aside * forward <= MOST_BEND if forward else aside == 0 for _, aside in body)
        and [down for down, _ in body] == sorted((down for down, _ in body), reverse=True)
    )


class TeamSprite:
    """The hero or the partner in town, as the game draws it."""

    def __init__(self, game: Game) -> None:
        self.game = game
        self.sprite = 0
        self.direction = 0
        self.drawn_tiles: list[tuple[int, int, int]] = []

    def frames_address(self) -> int:
        return self.game.read_u32(self.sprite + FIRST_FRAME_OFFSET)

    def animation_address(self, animation: int, direction: int | None = None) -> int:
        """Where the species' own animation lies, for a direction or the way the Pokémon faces."""
        species = self.game.read_u32(self.sprite + SPECIES_SPRITES_OFFSET)
        directions = self.game.read_u32(self.game.read_u32(species + 4) + animation * 4)
        return self.game.read_u32(directions + (self.direction if direction is None else direction) * 4)

    def own_tiles(self, animation: int, direction: int) -> list[tuple[int, int, int]]:
        """The tiles in the first picture of the species' own animation."""
        picture = read_frames(self.game, self.animation_address(animation, direction))[0][1]
        species = self.game.read_u32(self.sprite + SPECIES_SPRITES_OFFSET)
        part = self.game.read_u32(self.game.read_u32(species) + picture * 4)
        tiles = []
        while (self.game.read_u16(part), self.game.read_u16(part + 2)) != LAST_PART:
            tiles += part_tiles(self.game, part)
            part += PART_SIZE
        return tiles

    def is_made_up(self, pose: int, direction: int) -> bool:
        """Whether the sprite holds a pose made of the species' other animations, as long as the original one."""
        animations, length = MADE_UP_POSES[pose]
        frames = read_frames(self.game, self.frames_address())
        borrowed = {
            read_frames(self.game, self.animation_address(animation, direction))[0][1] for animation in animations
        }
        return {picture for _, picture, _, _ in frames} == borrowed and sum(frame[0] for frame in frames) == length


class PosingHero(TeamSprite):
    """The hero at the team base, who takes a pose in place of every animation the game starts."""

    def __init__(self, game: Game) -> None:
        super().__init__(game)
        self.pose: int | None = None
        game.emulator.memory.register_exec(patch_symbols()["StartTownAnimation"], self._on_animation)
        game.emulator.memory.register_exec(DRAW_PART, self._on_part)

    def _on_part(self, _address: int, _size: int) -> None:
        registers = self.game.emulator.memory.register_arm9
        if self.sprite and registers.r1 == self.sprite + DRAWN_OFFSET:
            self.drawn_tiles += part_tiles(self.game, registers.r0)

    def _on_animation(self, _address: int, _size: int) -> None:
        registers = self.game.emulator.memory.register_arm9
        if not self.sprite and self.game.read_u8(registers.r0 + TEAM_PLACE_OFFSET) == HERO_PLACE:
            self.sprite = registers.r0
        if registers.r0 == self.sprite:
            self.direction = registers.r3
            if self.pose is not None:
                registers.r2 = self.pose

    def stop_watching(self) -> None:
        self.game.emulator.memory.register_exec(patch_symbols()["StartTownAnimation"], None)
        self.game.emulator.memory.register_exec(DRAW_PART, None)

    def take(self, pose: int | None, keys: tuple[str, str] = ("LEFT", "DOWN")) -> None:
        """Turns to a side and back, which starts an animation."""
        self.pose = pose
        for key in keys:
            self.game.press(key, hold=4, settle=8)

    def drawn(self, frame_count: int) -> set[tuple[int, int, int]]:
        """Every picture and movement shown over some frames."""
        shown = set()
        for _ in range(frame_count):
            self.game.run(1)
            offsets = (DRAWN_POSE_OFFSET, DRAWN_X_OFFSET, DRAWN_Y_OFFSET)
            shown.add(tuple(read_s16(self.game, self.sprite + offset) for offset in offsets))
        return shown

    def bends(self, frame_count: int, direction: int, forward: int) -> Image.Image | None:
        """The picture of the hero bent over the feet in a direction, if it is shown within some frames."""
        own = self.own_tiles(IDLE, direction)
        for _ in range(frame_count):
            self.drawn_tiles = []
            self.game.run(1)
            if is_bent(own, self.drawn_tiles, forward):
                return self.picture()
        return None

    def picture(self) -> Image.Image:
        middle_x, middle_y, half = 128, 192 + 96, PICTURE_SIZE // 2
        box = (middle_x - half, middle_y - half, middle_x + half, middle_y + half)
        return self.game.emulator.screenshot().convert("RGB").crop(box)


def change_species(game: Game, current: int, species: int, is_shiny: bool) -> None:
    """Makes another species of a team member, whose species is found once in the roster."""
    start = game.read_u32(ROSTER_POINTER)
    for pokemon in range(start, start + ROSTER_SIZE * POKEMON_SIZE, POKEMON_SIZE):
        if game.read_u16(pokemon) & FLAG_EXISTS and game.read_u16(pokemon + SPECIES_OFFSET) == current:
            game.write_u16(pokemon, FLAG_EXISTS | 2 | (FLAG_SHINY if is_shiny else 0))
            game.write_u16(pokemon + SPECIES_OFFSET, species)
            return
    raise RuntimeError(f"Pokémon {current} is not in the roster")


def enter_base_as(game: Game, species: int, is_shiny: bool) -> PosingHero:
    def prepare() -> None:
        finish_base(game)
        change_species(game, PIDGEOTTO, species, is_shiny)

    continue_on_map(game, TEAM_BASE_MAP, prepare)
    hero = PosingHero(game)
    hero.take(None)
    if not hero.sprite:
        raise RuntimeError("the hero is not at the team base")
    return hero


def check_made_up_poses(game: Game) -> None:
    sheet = Image.new("RGB", (PICTURE_SIZE * (len(MADE_UP_POSES) + 1), PICTURE_SIZE * len(POSING_HEROES)))
    for row, (species, is_shiny) in enumerate(POSING_HEROES):
        hero = enter_base_as(game, species, is_shiny)
        wrong, stiff = [], []
        for column, (pose, (_, length)) in enumerate(MADE_UP_POSES.items()):
            direction = LEFT if pose == NODDING else DOWN
            hero.take(pose)
            is_made_up = hero.is_made_up(pose, direction)
            last_frame = read_frames(game, hero.frames_address())[-1]
            sheet.paste(hero.picture(), (column * PICTURE_SIZE, row * PICTURE_SIZE))
            hero.take(pose)
            if not is_made_up or last_frame[1:] not in hero.drawn(length):
                wrong.append(pose)
            if pose in BENT_POSES:
                # A nod leans to the side that the hero turns to.
                hero.take(pose)
                bent = hero.bends(length, direction, forward=-1 if pose == NODDING else 0)
                if bent is None:
                    stiff.append(pose)
                else:
                    sheet.paste(bent, (column * PICTURE_SIZE, row * PICTURE_SIZE))
        check(f"Pokémon {species} takes the poses it lacks, as long as the original ones ({wrong})", not wrong)
        check(f"Pokémon {species} bends over its feet ({stiff})", not stiff)

        not_sideways = []
        for facing, (keys, side) in NOD_SIDES.items():
            hero.take(NODDING, keys)
            bent = hero.bends(MADE_UP_POSES[NODDING][1], side, forward=1 if side == RIGHT else -1)
            if hero.direction != facing or bent is None:
                not_sideways.append(facing)
        check(f"Pokémon {species} turns to the side to nod ({not_sideways})", not not_sideways)

        hero.take(CHEERING)
        sheet.paste(hero.picture(), (len(MADE_UP_POSES) * PICTURE_SIZE, row * PICTURE_SIZE))
        check(f"Pokémon {species} hops to cheer", hero.frames_address() == hero.animation_address(HOPPING))

        game.write_u8(hero.sprite + TEAM_PLACE_OFFSET, NO_PLACE)
        hero.take(TREMBLING)
        own = TREMBLING if species in (CHARIZARD, LATIOS) else STANDING
        check(
            f"Pokémon {species} keeps its own animations as a character of the story",
            hero.frames_address() == hero.animation_address(own),
        )
        hero.take(None)
        hero.stop_watching()
    sheet.save(SHOTS / "check_any_starter_poses.png")


def check_original_poses(game: Game) -> None:
    hero = enter_base_as(game, CHARMANDER, False)
    changed = []
    for pose in (*MADE_UP_POSES, CHEERING):
        hero.take(pose)
        if hero.frames_address() != hero.animation_address(pose):
            changed.append(pose)
    nods = {
        direction: [picture for _, picture, *_ in read_frames(game, hero.animation_address(NODDING, direction))]
        for direction in (DOWN, RIGHT, UP, LEFT)
    }
    hero.stop_watching()
    check(f"an original starter keeps its own poses ({changed})", not changed)
    check(
        f"an original starter nods to the left unless it faces right ({nods})",
        nods[DOWN] == nods[UP] == nods[LEFT] != nods[RIGHT],
    )


def check_waking_up(game: Game, state: Path, picture: str) -> None:
    """After a loss in Lapis Cave, the hero and the partner wake up and wait for each other's cues."""
    game.emulator.savestate.load_file(str(state))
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
    game.screenshot(SHOTS / picture)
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
    check_first_night(game, STATE, "check_any_starter_base.png")
    check("the game saves at the bed", game.save_at_bed())
    check_made_up_poses(game)
    check_original_poses(game)
    check_waking_up(game, STATE, "check_any_starter_lapis_cave.png")
    finish()


if __name__ == "__main__":
    main()
