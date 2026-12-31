"""Blue-specific helpers on top of the emulator session.

The emulator keeps one cartridge save per ROM file name, which two runs of the same ROM would
share. tools/run_checks.py runs suites side by side, each on its own copy of the build, named
by the environment variables below.
"""

import fcntl
import functools
import hashlib
import inspect
import json
import os
import struct
import subprocess
from collections import deque
from collections.abc import Callable
from pathlib import Path

from session import SAVE_SIZE, Session

PROJECT = Path(__file__).resolve().parent.parent
BASE_ROM = Path(os.environ.get("BLUE_CHECK_BASE_ROM", PROJECT / "roms" / "baserom.nds"))
PATCHED_ROM = Path(os.environ.get("BLUE_CHECK_PATCHED_ROM", PROJECT / "build" / "blue_shiny.nds"))
PATCH_ELF = Path(os.environ.get("BLUE_CHECK_PATCH_ELF", PROJECT / "build" / "patch.elf"))
# Openings that start_first_dungeon keeps, named for the ROM and the code that plays them.
OPENINGS = PROJECT / "build" / "openings"
OPENINGS_KEPT = 8
OPENING_CODE = (Path(__file__), Path(__file__).with_name("session.py"))
# Matches Settings in include/settings.h.
SETTINGS_FORMAT = "<8B3H"
DEFAULT_SETTINGS = (0, 1, 1, 1, 0, 1, 0, 1, 1024, 128, 32)
MANUAL_CONTROL_OFFSET = 4
TEXT_SPEED_OFFSET = 7
# Steps of the new game setup, in src/new_game_setup.c
SETUP_AWAITING_STARTER_ANSWER = 3
SETUP_CHOOSING_HERO = 4
# Steps after the quiz's result, in src/starter_choice.c
QUIZ_HERO_ASKED, QUIZ_HERO_LISTED = 1, 2
WRITE_SAVE_CODE = 0x020190D8
RESTORE_PATCH_DATA_CALL = 0x02018F4C
WINDOW_COLOR = (32, 72, 104)
# The story's chapter and the scene within it, a script variable of two bytes.
SCENARIO_MAIN = 0x0210FB34
# The scene in which the player first walks freely at the team base, after the first dungeon.
FIRST_FREE_SCENE = (3, 2)
# Presses that finish the dialogue that opens that scene, with a wide margin. About ten are needed.
FIRST_FREE_SCENE_PRESSES = 60

# The game takes this much memory after the patch's at startup, and leaves the rest alone.
GAME_STARTUP_ALLOCATIONS = 0x1DE100
FREE_MEMORY_END = 0x023E0000

DUNGEON_POINTER = 0x020EB994
LEADER_TURN_CODE = 0x02149F14
LEADER_TURN_WORD = 0xE92D4030
FREE_INPUT_CODE = 0x0216F7F8
# In a dungeon Pokémon's info
HP_OFFSET, MAX_HP_OFFSET = 0xE, 0x10
# More than the wild Pokémon of an early dungeon can take in one turn
SAFE_HP = 500

ROSTER_POINTER = 0x020EAF94
ROSTER_SIZE = 414
POKEMON_SIZE = 64
SPECIES_OFFSET = 6
FLAG_EXISTS, FLAG_SHINY = 1, 4

TILES_OFFSET = 0x34B8
TILE_SIZE = 0x14
MAP_WIDTH = 56
MAP_HEIGHT = 32
TERRAIN_FLOOR = 1
TERRAIN_STAIRS = 0x200
DIRECTIONS = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}


@functools.cache
def patch_symbols() -> dict[str, int]:
    output = subprocess.run(["arm-none-eabi-nm", str(PATCH_ELF)], capture_output=True, text=True, check=True).stdout
    return {line.split()[2]: int(line.split()[0], 16) for line in output.splitlines()}


def free_memory() -> tuple[int, int]:
    """The start and end of the memory that neither the patch nor the game uses. Checks put code there."""
    return patch_symbols()["patch_reserve_end"] + GAME_STARTUP_ALLOCATIONS, FREE_MEMORY_END


def opening_name(rom_path: Path, variant: str, code: tuple[Path, ...]) -> str:
    """Names an opening for the ROM's contents and the code that plays it, so a change to either plays it again."""
    digest = hashlib.sha1(variant.encode())
    for path in (rom_path, *OPENING_CODE, *code):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


def remove_old_openings() -> None:
    kept = sorted(OPENINGS.glob("*.json"), key=lambda path: path.stat().st_mtime, reverse=True)
    for info in kept[OPENINGS_KEPT:]:
        for suffix in (".json", ".dst", ".sav", ".lock"):
            info.with_suffix(suffix).unlink(missing_ok=True)


def in_main_memory(address: int) -> bool:
    return 0x02000000 <= address < 0x02400000


class Game(Session):
    def __init__(self, rom_path: Path) -> None:
        super().__init__(rom_path)
        self.free_input_frames = 0
        self.emulator.memory.register_exec(FREE_INPUT_CODE, self._on_free_input)
        self.setup_step = patch_symbols()["sStep"] if rom_path == PATCHED_ROM else None
        self.quiz_hero_step = patch_symbols()["sQuizHeroStep"] if rom_path == PATCHED_ROM else None
        # Suites that test the starter choice turn this off and answer the question themselves.
        self.takes_quiz = True

    def _on_free_input(self, _address: int, _size: int) -> None:
        self.free_input_frames += 1

    def awaiting_move(self) -> bool:
        """Whether the game is waiting for a dungeon move, with no menu or message open."""
        seen_before = self.free_input_frames
        self.run(4)
        return self.free_input_frames > seen_before

    def wait_for_move(self, limit: int = 120) -> None:
        """Advances messages until the game waits for a dungeon move."""
        for _ in range(limit):
            if self.awaiting_move():
                return
            self.press("B", hold=4, settle=16)
        raise RuntimeError("the game never asked for a move")

    def team(self) -> list[dict]:
        """Valid team members in party order, or an empty list outside a dungeon."""
        if self.read_u32(LEADER_TURN_CODE) != LEADER_TURN_WORD:
            return []
        dungeon = self.read_u32(DUNGEON_POINTER)
        if not in_main_memory(dungeon):
            return []
        members = []
        for slot in range(4):
            entity = self.read_u32(dungeon + 0x11314 + slot * 4)
            if not in_main_memory(entity) or self.read_u32(entity) != 1:
                continue
            info = self.read_u32(entity + 0x70)
            members.append({
                "entity": entity,
                "info": info,
                "species": self.read_u16(info + 2),
                "position": (self.read_u16(entity + 4), self.read_u16(entity + 6)),
                "leads": bool(self.read_u8(info + 7)),
            })
        return members

    def roster(self) -> dict[int, bool]:
        """Every recruited species and whether it is shiny."""
        start = self.read_u32(ROSTER_POINTER)
        members = {}
        for slot in range(ROSTER_SIZE):
            flags = self.read_u16(start + slot * POKEMON_SIZE)
            if flags & FLAG_EXISTS:
                members[self.read_u16(start + slot * POKEMON_SIZE + SPECIES_OFFSET)] = bool(flags & FLAG_SHINY)
        return members

    def advance_story(self, step: int) -> None:
        """One button press through dialogue, finishing any name entry along the way."""
        if self.setup_step is not None and self.takes_quiz:
            setup_step = self.read_u8(self.setup_step)
            if setup_step == SETUP_AWAITING_STARTER_ANSWER:
                # Takes the quiz, so the hero is the same in every run. B shows the answers without choosing one.
                self.press("B", hold=4, settle=70)
                self.press("DOWN", hold=4, settle=12)
                self.press("A", hold=4, settle=12)
                return
            if setup_step == SETUP_CHOOSING_HERO:
                # The list opened because the answers were not on the screen yet. B goes back to the question.
                self.press("B", hold=4, settle=40)
                return
            quiz_step = self.read_u8(self.quiz_hero_step)
            if quiz_step == QUIZ_HERO_ASKED:
                # Keeps the hero that the quiz chose, which is the first answer.
                self.press("B", hold=4, settle=70)
                self.press("A", hold=4, settle=40)
                return
            if quiz_step == QUIZ_HERO_LISTED:
                self.press("B", hold=4, settle=40)
                return
        if step % 9 == 8:
            # Jump to END, confirm, then choose Yes.
            self.press("START", hold=4, settle=12)
            self.press("A", hold=4, settle=40)
            self.press("UP", hold=4, settle=12)
        self.press("A", hold=4, settle=12)

    def settings(self) -> tuple[int, ...]:
        """The patch's settings, in the order of the Settings structure."""
        address = patch_symbols()["gSettings"]
        data = bytes(self.read_u8(address + offset) for offset in range(struct.calcsize(SETTINGS_FORMAT)))
        return struct.unpack(SETTINGS_FORMAT, data)

    def write_settings(self, values: tuple[int, ...]) -> None:
        address = patch_symbols()["gSettings"]
        for offset, value in enumerate(struct.pack(SETTINGS_FORMAT, *values)):
            self.write_u8(address + offset, value)

    def save_at_bed(self) -> bool:
        """Saves by sleeping at the team base. Returns whether the game wrote a save."""
        writes: list[int] = []
        self.emulator.memory.register_exec(WRITE_SAVE_CODE, lambda _address, _size: writes.append(self.frame))
        self.press("DOWN", hold=30, settle=40)
        self.press("UP", hold=4, settle=12)
        for _ in range(40):
            self.press("A", hold=4, settle=20)
            if writes:
                break
        self.run(400)
        return bool(writes)

    def load_save(self) -> bool:
        """Continues the saved game from the title screen. Returns whether the game read it."""
        restores: list[int] = []
        self.emulator.memory.register_exec(
            RESTORE_PATCH_DATA_CALL, lambda _address, _size: restores.append(self.frame),
        )
        for step in range(200):
            self.run(20)
            if restores:
                break
            if step > 60 and step % 5 == 0:
                self.press("A", hold=4, settle=12)
        self.run(60)
        return bool(restores)

    def in_main_menu(self) -> bool:
        """Whether the title screen's menu is open, with no window over its picture."""
        bottom_screen = self.emulator.screenshot().convert("RGB").crop((0, 192, 256, 384))
        return bottom_screen.getpixel((60, 97)) == WINDOW_COLOR and bottom_screen.getpixel((160, 97)) != WINDOW_COLOR

    def resume_quicksave(self) -> bool:
        """Continues from a quicksave. Returns whether that led back to the dungeon."""
        for _ in range(60):
            if self.in_main_menu():
                break
            self.press("A", hold=4, settle=60)
        # The question whether to resume starts on No.
        for key in ("A", "UP", "A"):
            self.press(key, hold=4, settle=60)
        for _ in range(120):
            if self.team() and self.awaiting_move():
                return True
            self.press("B", hold=4, settle=16)
        return False

    def play_to_first_dungeon(self) -> None:
        """New game with the first quiz answers, up to free movement in Tiny Woods."""
        self.run(2400)
        self.play_story_to_first_dungeon()

    def start_first_dungeon(self, variant: str = "", prepare: Callable[["Game"], dict] | None = None) -> dict:
        """Erases the save and plays to free movement in Tiny Woods, as play_to_first_dungeon does.
        The first suite to do so on a ROM keeps the result, and later suites load it in place of playing.

        A variant names an opening that prepare changes before it plays, for example with hooks.
        prepare gives a dict for its hooks to fill; it is kept with the opening and returned."""
        OPENINGS.mkdir(parents=True, exist_ok=True)
        code = (Path(inspect.getfile(prepare)),) if prepare else ()
        name = opening_name(self.rom_path, variant, code)
        state, save, info = (OPENINGS / f"{name}{suffix}" for suffix in (".dst", ".sav", ".json"))
        # Suites running side by side wait for the first one to finish the opening.
        with open(OPENINGS / f"{name}.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not info.exists():
                self.erase_save()
                observed = prepare(self) if prepare else {}
                self.play_to_first_dungeon()
                self.emulator.savestate.save_file(str(state))
                if not self.emulator.backup.export_file(str(save)):
                    raise RuntimeError("the emulator did not export the save")
                kept = {"frame": self.frame, "free_input_frames": self.free_input_frames, "observed": observed}
                # Written last, so an opening cut short is played again.
                info.write_text(json.dumps(kept))
                remove_old_openings()
                return observed
        kept = json.loads(info.read_text())
        info.touch()  # Keeps openings in use from being removed as old
        if not self.emulator.backup.import_file(str(save), SAVE_SIZE):
            raise RuntimeError("the emulator did not accept the opening's save")
        self.emulator.reset()
        self.emulator.savestate.load_file(str(state))
        self.frame = kept["frame"]
        self.free_input_frames = kept["free_input_frames"]
        return kept["observed"]

    def walk_to_team_base(self) -> None:
        """Presses through the story after the first dungeon, up to free movement at the team base."""
        for step in range(900):
            self.advance_story(step)
            if (self.read_u8(SCENARIO_MAIN), self.read_u8(SCENARIO_MAIN + 1)) == FIRST_FREE_SCENE:
                break
        else:
            raise RuntimeError("the story never reached the team base")
        for later_step in range(step + 1, step + 1 + FIRST_FREE_SCENE_PRESSES):
            self.advance_story(later_step)

    def play_story_to_first_dungeon(self) -> None:
        for step in range(2600):
            self.advance_story(step)
            if self.team():
                break
            if step % 90 == 89:
                # Moves from DEL to a character on a name keyboard that opened under START, with no name to confirm.
                self.press("RIGHT", hold=4, settle=12)
        else:
            raise RuntimeError("never reached the first dungeon")
        self.wait_for_move()

    def tile_terrain(self, x: int, y: int) -> int:
        return self.read_u16(self.read_u32(DUNGEON_POINTER) + TILES_OFFSET + (y * MAP_WIDTH + x) * TILE_SIZE)

    def tile_monster(self, x: int, y: int) -> int:
        return self.read_u32(self.read_u32(DUNGEON_POINTER) + TILES_OFFSET + (y * MAP_WIDTH + x) * TILE_SIZE + 0xC)

    def step_toward_stairs(self) -> str | None:
        """The d-pad direction of the shortest walk to the stairs, or None if there is no route."""
        terrain = {(x, y): self.tile_terrain(x, y) for y in range(MAP_HEIGHT) for x in range(MAP_WIDTH)}
        start = next(member["position"] for member in self.team() if member["leads"])
        first_step: dict[tuple[int, int], str | None] = {start: None}
        queue = deque([start])
        while queue:
            x, y = queue.popleft()
            if terrain[x, y] & TERRAIN_STAIRS and (x, y) != start:
                return first_step[x, y]
            for key, (delta_x, delta_y) in DIRECTIONS.items():
                neighbor = (x + delta_x, y + delta_y)
                if neighbor in terrain and neighbor not in first_step and terrain[neighbor] & 3 == TERRAIN_FLOOR:
                    first_step[neighbor] = first_step[x, y] or key
                    queue.append(neighbor)
        return None

    def leader_is_on_stairs(self) -> bool:
        """Whether the leader stands on the stairs. The game can also place the team there on a new floor."""
        position = next(member["position"] for member in self.team() if member["leads"])
        return bool(self.tile_terrain(*position) & TERRAIN_STAIRS)

    def take_stairs_from_menu(self) -> None:
        """Uses the stairs under the leader with Ground in the menu, which works for any member that leads."""
        for key in ("X", "UP", "A", "A"):
            self.press(key, hold=4, settle=40)

    def clear_dungeon(self, move_limit: int = 1500) -> None:
        """Walks to the stairs on every floor, attacking whatever blocks the way, until the dungeon ends.
        The team gets more HP than one turn can take before each step, so luck in a fight does not end the run."""
        for _ in range(move_limit):
            # A floor change also unloads the team for a moment, so only a long absence ends the dungeon.
            frames_without_team = 0
            while not self.awaiting_move() and frames_without_team < 900:
                frames_without_team = 0 if self.team() else frames_without_team + 24
                self.press("A", hold=4, settle=16)
            if not self.team():
                return
            for member in self.team():
                # The game lowers HP to its maximum on every turn.
                self.write_u16(member["info"] + MAX_HP_OFFSET, SAFE_HP)
                self.write_u16(member["info"] + HP_OFFSET, SAFE_HP)
            if self.leader_is_on_stairs():
                # Only the first member is asked about the stairs.
                self.take_stairs_from_menu()
                continue
            key = self.step_toward_stairs()
            if key is None:
                raise RuntimeError("no route to the stairs")
            team = {member["entity"] for member in self.team()}
            x, y = next(member["position"] for member in self.team() if member["leads"])
            delta_x, delta_y = DIRECTIONS[key]
            blocker = self.tile_monster(x + delta_x, y + delta_y)
            self.press(key, hold=4, settle=12)
            if blocker and blocker not in team:
                self.press("A", hold=4, settle=30)
        raise RuntimeError("the dungeon was not cleared")
