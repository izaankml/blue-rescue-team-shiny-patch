"""Checks that one press of B at startup skips the logos, the opening, and the title screen."""

from checks import check, finish
from game import PATCHED_ROM, SCENARIO_MAIN, Game, patch_symbols

DEMO_START = 0x0206C368  # The number of the demo is in r0 here.
MAIN_MENU_START = 0x0204F93C
LOGOS, OPENING, LATER_DEMO = 15, 16, 17
DEMO_NAMES = {LOGOS: "the logos", OPENING: "the opening", LATER_DEMO: "the demo after it"}

# Frames after the start: before the first logo, on each of the four logos, between two of them, and as the last one ends
LOGO_MOMENTS = (30, 58, 100, 170, 240, 360, 500, 590)
# As the opening fades in, during it, in the flash before the title, and on the title screen
OPENING_MOMENTS = (600, 700, 1500, 1750, 3600)
# The logos and the opening take about 3700 frames.
WHOLE_INTRO_FRAMES = 4200
# From the press to the main menu. The first logo appears about 70 frames after the start.
SKIP_FRAMES = 130
FIRST_CHAPTERS_OVER = 3


class IntroChecks:
    def __init__(self) -> None:
        self.game = Game(PATCHED_ROM)
        self.demos: list[int] = []
        self.menu_frame: int | None = None
        self.chapter: int | None = None
        memory = self.game.emulator.memory
        memory.register_exec(DEMO_START, self.on_demo)
        memory.register_exec(MAIN_MENU_START, self.on_main_menu)

    def on_demo(self, _address: int, _size: int) -> None:
        self.demos.append(self.game.emulator.memory.register_arm9.r0)
        if self.chapter is not None:
            self.game.write_u8(SCENARIO_MAIN, self.chapter)

    def on_main_menu(self, _address: int, _size: int) -> None:
        if self.menu_frame is None:
            self.menu_frame = self.game.frame

    def restart(self, chapter: int | None = None) -> None:
        self.chapter = chapter
        self.forget()
        self.game.emulator.reset()

    def forget(self) -> None:
        self.demos.clear()
        self.menu_frame = None

    def wait_for_menu(self, limit: int = WHOLE_INTRO_FRAMES) -> bool:
        for _ in range(limit // 10):
            if self.menu_frame is not None:
                return True
            self.game.run(10)
        return False

    def check_whole_intro(self) -> None:
        self.restart()
        reached = self.wait_for_menu()
        check("without a press, the logos and the opening play up to the main menu", reached and self.demos == [LOGOS, OPENING])

    def check_skip(self, moments: tuple[int, ...], expected: list[int]) -> None:
        slowest = 0
        for moment in moments:
            self.restart()
            self.game.run(moment)
            pressed = self.game.frame
            self.game.press("B", hold=4, settle=0)
            if not self.wait_for_menu() or self.demos != expected:
                print(f"      a press after {moment} frames played {self.demos}")
                slowest = WHOLE_INTRO_FRAMES
                break
            slowest = max(slowest, self.menu_frame - pressed)
        print(f"      slowest skip: {slowest} frames")
        check(f"B during {DEMO_NAMES[expected[-1]]} goes straight to the main menu", slowest <= SKIP_FRAMES)

    def check_other_buttons(self) -> None:
        self.restart()
        self.game.run(100)
        self.game.press("A", hold=4, settle=300)
        check("A does not skip the logos, as in the original game", self.menu_frame is None and self.demos == [LOGOS])

        self.restart(FIRST_CHAPTERS_OVER)
        self.game.run(900)
        self.game.press("A", hold=4, settle=200)
        check("later in the story, A skips only the demo that plays", self.demos == [LOGOS, OPENING, LATER_DEMO])
        self.game.press("B", hold=4, settle=0)
        check("B then skips the last one", self.wait_for_menu(SKIP_FRAMES + 10))

        self.restart(FIRST_CHAPTERS_OVER)
        self.game.run(900)
        self.game.press("B", hold=4, settle=0)
        check("B skips both", self.wait_for_menu(SKIP_FRAMES + 10) and self.demos == [LOGOS, OPENING])

    def check_soft_reset(self) -> None:
        """Restarts from the main menu that the last check left open."""
        restarts: list[int] = []
        self.game.emulator.memory.register_exec(
            patch_symbols()["RestartGame"], lambda _address, _size: restarts.append(self.game.frame),
        )
        self.game.run(60)
        self.forget()
        self.game.press("A", "B", "START", "SELECT", hold=8, settle=0)
        reached = self.wait_for_menu()
        check("the intro plays again after a soft reset", len(restarts) == 1 and reached and self.demos[:2] == [LOGOS, OPENING])


def main() -> None:
    checks = IntroChecks()
    checks.game.erase_save()
    checks.check_whole_intro()
    checks.check_skip(LOGO_MOMENTS, [LOGOS])
    checks.check_skip(OPENING_MOMENTS, [LOGOS, OPENING])
    checks.check_other_buttons()
    checks.check_soft_reset()
    finish()


if __name__ == "__main__":
    main()
