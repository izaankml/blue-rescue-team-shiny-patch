"""Checks the soft reset in a dungeon and while the game is saving. Run check_settings_town.py first, for its savestate."""

from checks import check, finish
from game import PATCHED_ROM, PROJECT, WRITE_SAVE_CODE, Game, patch_symbols

CHANGED = (3, 2, 0, 0, 1, 0, 1, 2, 100, 8192, 1)
FIRST_CUSTOM_RATE = 8
RESET_KEYS = ("A", "B", "START", "SELECT")
# Writing both copies of the save takes about 290 frames.
SAVE_FRAMES = 290


class ResetChecks:
    def __init__(self) -> None:
        self.game = Game(PATCHED_ROM)
        self.restart_frames: list[int] = []
        self.save_frames: list[int] = []
        memory = self.game.emulator.memory
        memory.register_exec(
            patch_symbols()["RestartGame"], lambda _address, _size: self.restart_frames.append(self.game.frame),
        )
        memory.register_exec(WRITE_SAVE_CODE, lambda _address, _size: self.save_frames.append(self.game.frame))

    def start_saving(self, values: tuple[int, ...]) -> None:
        """Chooses to sleep at the team base, up to the moment the game starts to save."""
        game = self.game
        game.emulator.savestate.load_file(str(PROJECT / "build" / "check_settings_town.dst"))
        game.run(10)
        game.write_settings(values)
        self.save_frames.clear()
        self.restart_frames.clear()
        game.press("DOWN", hold=30, settle=40)
        game.press("UP", hold=4, settle=12)
        for _ in range(2000):
            if self.save_frames:
                return
            game.press("A", hold=2, settle=4)
        raise RuntimeError("the game did not save")

    def check_dungeon(self) -> None:
        self.game.start_first_dungeon()
        self.restart_frames.clear()
        self.game.press(*RESET_KEYS, hold=120, settle=600)
        print(f"      restarts: {len(self.restart_frames)}")
        check("holding the buttons for two seconds in a dungeon restarts once", len(self.restart_frames) == 1)

    def check_released_while_saving(self) -> None:
        values = (*CHANGED[:FIRST_CUSTOM_RATE], 201, *CHANGED[FIRST_CUSTOM_RATE + 1:])
        self.start_saving(values)
        self.game.run(10)
        self.game.press(*RESET_KEYS, hold=60, settle=SAVE_FRAMES)
        check("buttons released before the save ends do not restart the game", not self.restart_frames)
        self.game.emulator.reset()
        self.game.run(30)
        check("that save is intact", self.game.load_save() and self.game.settings() == values)

    def check_held_through_save(self) -> None:
        values = (*CHANGED[:FIRST_CUSTOM_RATE], 202, *CHANGED[FIRST_CUSTOM_RATE + 1:])
        self.start_saving(values)
        save_start = self.save_frames[0]
        self.game.run(10)
        self.game.press(*RESET_KEYS, hold=SAVE_FRAMES + 60, settle=30)
        restarts = [frame - save_start for frame in self.restart_frames]
        print(f"      restarts, in frames after the save started: {restarts}")
        check("buttons held past the end of the save restart the game once", len(restarts) == 1)
        check("that restart comes after both copies are written", bool(restarts) and restarts[0] >= SAVE_FRAMES - 10)
        check("that save is intact as well", self.game.load_save() and self.game.settings() == values)


def main() -> None:
    checks = ResetChecks()
    checks.check_dungeon()
    checks.check_released_while_saving()
    checks.check_held_through_save()
    finish()


if __name__ == "__main__":
    main()
