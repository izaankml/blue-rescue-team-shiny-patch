"""Checks the story with a hero and a partner that the original game does not offer, in the scenes that have poses for
the original starters only."""

from collections.abc import Iterator
from contextlib import contextmanager

from PIL import Image

from check_any_starter import (
    BENT_POSES,
    CHARIZARD,
    CHARMANDER,
    CHOSEN_HERO,
    CHOSEN_PARTNER,
    CREATE_HERO_CALL,
    DOWN,
    DRAW_PART,
    DRAWN_OFFSET,
    FIRST_STORY_POSE,
    HERO_PLACE,
    IDLE,
    LATIOS,
    LEFT,
    MADE_UP_POSES,
    NODDING,
    PARTNER_PLACE,
    PIDGEOTTO,
    RAYQUAZA,
    RIGHT,
    SHOTS,
    SLEEPING,
    TEAM_PLACE_OFFSET,
    TREMBLING,
    TeamSprite,
    change_species,
    check_first_night,
    check_waking_up,
    is_bent,
    part_tiles,
    read_frames,
)
from check_town_menus import TEAM_BASE_MAP
from checks import check, finish
from game import PATCHED_ROM, PROJECT, Game, patch_symbols
from town import TOWN_LOOP_FUNCTION, start_scene

STATE = PROJECT / "build" / "check_any_partner.dst"
BASE_STATE = PROJECT / "build" / "check_any_partner_base.dst"

RATTATA = 19
# One of them small, one with animations of its own under the same numbers, and two drawn in several parts
PARTNERS = ((RATTATA, False), (CHARIZARD, True), (LATIOS, False), (RAYQUAZA, True))

# The map and the number of a scene, and the poses that the partner takes in it
SCENES = (
    (TEAM_BASE_MAP, 68, (20,)),
    (TEAM_BASE_MAP, 75, (TREMBLING,)),  # A reward at the team base
    (171, 5, (27,)),  # After the star
    (180, 1, (NODDING,)),  # Before Thunderwave Cave
    (183, 1, (15,)),  # The rescue on Mt. Steel
    (203, 3, (21,)),  # In Magma Cavern
    (207, 1, (23, 19, 24)),  # The first time at Sky Tower
    (207, 3, (23,)),  # Back at Sky Tower
)
# The poses of the game's script for waking up, which no scene asks for by itself
ASLEEP, WAKING_UP = 13, 14
WAKING_UP_LENGTH = 42  # In frames, as the original starters' own
WAKING_POSES = [(ASLEEP, RIGHT), (ASLEEP, DOWN), (WAKING_UP, DOWN)]
LONGEST_SCENE = 6000  # In frames
PRESS_EVERY = 16
PICTURE_AFTER = 12
SCREEN = (0, 192, 256, 384)


def choose_rattata(game: Game) -> dict:
    def choose(_address: int, _size: int) -> None:
        game.write_u16(CHOSEN_HERO, PIDGEOTTO)
        game.write_u16(CHOSEN_PARTNER, RATTATA)

    game.emulator.memory.register_exec(CREATE_HERO_CALL, choose)
    return {}


class Actor(TeamSprite):
    """The hero or the partner in a scene, with the story poses that the scene gives it."""

    def __init__(self, game: Game, is_original: bool) -> None:
        super().__init__(game)
        self.is_original = is_original
        self.pose: int | None = None
        self.frames_since_pose = 0
        self.taken: list[tuple[int, int]] = []
        self.held: dict[int, int] = {}  # How many frames each pose was on the screen
        self.wrong: set[int] = set()
        self.bent: set[int] = set()

    def start(self, sprite: int, animation: int, direction: int) -> None:
        if self.pose is not None:
            self.held[self.pose] = self.frames_since_pose
        self.sprite, self.direction = sprite, direction
        self.pose = animation if animation >= FIRST_STORY_POSE else None
        if self.pose is None:
            return
        self.frames_since_pose = 0
        # Some scenes ask for the same pose again on every frame.
        if self.taken[-1:] != [(self.pose, direction)]:
            self.taken.append((self.pose, direction))

    def look(self) -> None:
        """Compares the sprite with the pose it should hold, once per frame."""
        self.frames_since_pose += 1
        if self.pose is None:
            return
        if self.is_original:
            if self.frames_address() != self.animation_address(self.pose):
                self.wrong.add(self.pose)
            return
        # A nod leans to the side that the Pokémon turns to.
        is_nod = self.pose == NODDING
        direction = LEFT if is_nod and self.direction != RIGHT else self.direction
        forward = 0 if not is_nod else 1 if direction == RIGHT else -1
        if not self.holds(self.pose, direction):
            self.wrong.add(self.pose)
        if self.pose in (*BENT_POSES, WAKING_UP) and is_bent(self.own_tiles(IDLE, direction), self.drawn_tiles, forward):
            self.bent.add(self.pose)

    def holds(self, pose: int, direction: int) -> bool:
        """Whether the sprite shows a pose the way its species should."""
        if pose == ASLEEP:
            return self.frames_address() == self.animation_address(SLEEPING, direction)
        if pose != WAKING_UP:
            return self.is_made_up(pose, direction)
        frames = read_frames(self.game, self.frames_address())
        borrowed = [read_frames(self.game, self.animation_address(part, direction))[0][1] for part in (SLEEPING, IDLE)]
        return (
            frames[0][1] == borrowed[0]
            and {picture for _, picture, _, _ in frames[1:]} == {borrowed[1]}
            and sum(frame[0] for frame in frames) == WAKING_UP_LENGTH
        )

    def has_taken(self, poses: tuple[int, ...]) -> bool:
        """Whether it took these poses and held the last for as long as it lasts, or went on to something else."""
        if not set(poses) <= {pose for pose, _ in self.taken}:
            return False
        return self.pose is None or self.frames_since_pose > max(MADE_UP_POSES[self.pose][1], PICTURE_AFTER)


class WatchedTeam:
    """The hero and the partner in town, followed from one animation to the next."""

    def __init__(self, game: Game, partner: int) -> None:
        self.game = game
        self.actors = {HERO_PLACE: Actor(game, False), PARTNER_PLACE: Actor(game, partner == CHARMANDER)}

    @contextmanager
    def watched(self) -> Iterator[None]:
        hooks = {patch_symbols()["StartTownAnimation"]: self._on_animation, DRAW_PART: self._on_part}
        for address, function in hooks.items():
            self.game.emulator.memory.register_exec(address, function)
        yield
        for address in hooks:
            self.game.emulator.memory.register_exec(address, None)

    def look(self) -> None:
        """Compares both with their poses, and gets ready for the next frame."""
        for actor in self.actors.values():
            actor.look()
            actor.drawn_tiles = []

    def _on_animation(self, _address: int, _size: int) -> None:
        registers = self.game.emulator.memory.register_arm9
        if actor := self.actors.get(self.game.read_u8(registers.r0 + TEAM_PLACE_OFFSET)):
            actor.start(registers.r0, registers.r2, registers.r3)

    def _on_part(self, _address: int, _size: int) -> None:
        registers = self.game.emulator.memory.register_arm9
        for actor in self.actors.values():
            if actor.sprite and registers.r1 == actor.sprite + DRAWN_OFFSET:
                actor.drawn_tiles += part_tiles(self.game, registers.r0)


class Scene(WatchedTeam):
    """Plays a scene with Pidgeotto and a partner, and watches both."""

    def __init__(self, game: Game, partner: int, is_shiny: bool) -> None:
        super().__init__(game, partner)
        self.pictures: dict[int, Image.Image] = {}
        game.emulator.savestate.load_file(str(BASE_STATE))
        game.run(2)
        if partner != RATTATA:
            change_species(game, RATTATA, partner, is_shiny)

    def play(self, map_id: int, number: int, poses: tuple[int, ...]) -> bool:
        """Presses through the scene until the partner has taken the poses. Returns whether it did."""
        partner = self.actors[PARTNER_PLACE]
        with self.watched():
            start_scene(self.game, map_id, number)
            for frame in range(LONGEST_SCENE):
                if frame % PRESS_EVERY == 0:
                    self.game.press("A", hold=1, settle=0)
                else:
                    self.game.run(1)
                self.look()
                if partner.pose is not None and partner.frames_since_pose == PICTURE_AFTER:
                    self.pictures[partner.pose] = self.game.emulator.screenshot().convert("RGB").crop(SCREEN)
                if partner.has_taken(poses):
                    break
        return partner.has_taken(poses)


def check_waking_poses(game: Game) -> None:
    """After a loss in Lapis Cave, the hero and the partner sleep and wake up in the poses of the original starters."""
    team = WatchedTeam(game, RATTATA)
    with team.watched():
        game.emulator.memory.register_exec(TOWN_LOOP_FUNCTION, lambda _address, _size: team.look())
        check_waking_up(game, STATE, "check_any_partner_lapis_cave.png")
        game.emulator.memory.register_exec(TOWN_LOOP_FUNCTION, None)
    for name, actor in (("hero", team.actors[HERO_PLACE]), ("partner", team.actors[PARTNER_PLACE])):
        check(f"the {name} sleeps and then wakes up ({actor.taken})", actor.taken == WAKING_POSES)
        check(f"the {name} has the poses for it ({sorted(actor.wrong)})", bool(actor.taken) and not actor.wrong)
        check(f"the {name} gets up from the ground", WAKING_UP in actor.bent)
        check(
            f"the scene waits until the {name} is awake ({actor.held})",
            actor.held.get(WAKING_UP, 0) >= WAKING_UP_LENGTH,
        )


def play_scenes(game: Game, partner: int, is_shiny: bool) -> list[Scene]:
    scenes = []
    for map_id, number, poses in SCENES:
        scene = Scene(game, partner, is_shiny)
        if not scene.play(map_id, number, poses):
            print(f"Pokémon {partner} did not take the poses {poses} in scene {number} of map {map_id}")
        scenes.append(scene)
    return scenes


def poses_taken(scene: Scene) -> dict[int, list[tuple[int, int]]]:
    return {place: actor.taken for place, actor in scene.actors.items()}


def check_scenes(game: Game) -> None:
    original = play_scenes(game, CHARMANDER, False)
    missing = [
        (map_id, number)
        for (map_id, number, poses), scene in zip(SCENES, original)
        if not set(poses) <= {pose for pose, _ in scene.actors[PARTNER_PLACE].taken}
    ]
    check(f"the scenes have the poses for an original partner ({missing})", not missing)
    changed = {pose for scene in original for pose in scene.actors[PARTNER_PLACE].wrong}
    check(f"an original partner takes its own poses in them ({sorted(changed)})", not changed)

    pictures = [scene.pictures for scene in original]
    rows = [pictures]
    for species, is_shiny in PARTNERS:
        scenes = play_scenes(game, species, is_shiny)
        rows.append([scene.pictures for scene in scenes])
        different = [
            (map_id, number)
            for (map_id, number, _), scene, original_scene in zip(SCENES, scenes, original)
            if poses_taken(scene) != poses_taken(original_scene)
        ]
        check(f"the scenes go the same way with Pokémon {species} as the partner ({different})", not different)
        wrong = {(place, pose) for scene in scenes for place, actor in scene.actors.items() for pose in actor.wrong}
        check(f"Pokémon {species} and the hero take the poses they lack ({sorted(wrong)})", not wrong)
        bent = {pose for scene in scenes for pose in scene.actors[PARTNER_PLACE].bent}
        check(f"Pokémon {species} bends over its feet as the partner ({sorted(bent)})", bent == set(BENT_POSES))
    save_pictures(rows)


def save_pictures(rows: list[list[dict[int, Image.Image]]]) -> None:
    """One row for each partner, with every pose of every scene in turn."""
    columns = [(scene, pose) for scene, (_, _, poses) in enumerate(SCENES) for pose in poses]
    width, height = SCREEN[2] - SCREEN[0], SCREEN[3] - SCREEN[1]
    sheet = Image.new("RGB", (width * len(columns), height * len(rows)))
    for row, scenes in enumerate(rows):
        for column, (scene, pose) in enumerate(columns):
            if pose in scenes[scene]:
                sheet.paste(scenes[scene][pose], (column * width, row * height))
    sheet.save(SHOTS / "check_any_partner_scenes.png")


def main() -> None:
    game = Game(PATCHED_ROM)
    game.start_first_dungeon("any partner", choose_rattata)
    game.emulator.memory.register_exec(CREATE_HERO_CALL, None)
    species = [member["species"] for member in game.team()]
    check(f"Pidgeotto leads Rattata ({species})", species == [PIDGEOTTO, RATTATA])
    game.emulator.savestate.save_file(str(STATE))
    check_first_night(game, STATE, "check_any_partner_base.png")
    game.emulator.savestate.save_file(str(BASE_STATE))
    check_scenes(game)
    check_waking_poses(game)
    finish()


if __name__ == "__main__":
    main()
