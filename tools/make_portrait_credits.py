"""Lists the artists of the added portraits, from a SpriteCollab checkout and a Shiny Patch+ checkout for Red."""

import re
import sys
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
CREDITS = PROJECT / "assets" / "PORTRAIT_CREDITS.md"

EXPRESSION = "Normal"  # The only one the patch uses
FIRST_FORM, SHINY = "0000", "0001"
OFFICIAL = "CHUNSOFT"
# SpriteCollab numbers the forms of a species. Those not listed are the first form.
UNOWN_FORMS = {f"unown_{letter}": index for index, letter in enumerate("abcdefghijklmnopqrstuvwxyz")}
FORMS = {
    **UNOWN_FORMS,
    "unown_emark": 26,
    "unown_qmark": 27,
    "deoxys_normal": 0,
    "deoxys_attack": 1,
    "deoxys_defense": 2,
    "deoxys_speed": 3,
}
INTRODUCTION = """# Portrait artists

The shiny portraits, and the portraits of the Pokémon that have none in the original game, come from
[PMD SpriteCollab](https://sprites.pmdcollab.org/), where artists share portraits in the style of the Pokémon
Mystery Dungeon games. Shiny Patch+ uses the neutral face of each Pokémon, reduced to 15 colors and converted to
the game's format.

The artists' work is licensed under
[Creative Commons Attribution-NonCommercial 4.0 International](https://creativecommons.org/licenses/by-nc/4.0/).
Anyone who shares it, or this patch, has to credit the artists and cannot make money from it. The license does not
cover the portraits that come from the official games, which are listed under Spike Chunsoft.

A portrait is listed under everyone who worked on it, including on earlier versions.

| Artist | Portraits |
|---|---|
"""


def read_names(collection: Path) -> dict[str, str]:
    names = {}
    for line in (collection / "credit_names.txt").read_text().splitlines()[1:]:
        name, account, *_ = line.split("\t")
        names[account] = name
    return {**names, OFFICIAL: "Spike Chunsoft (official art)"}


def plain(text: str) -> str:
    """A name as it can stand in a table, without characters that mean something in Markdown."""
    return re.sub(r"[^\w .,'()&+-]", "", text).strip()


def read_artists(folder: Path) -> set[str]:
    """The accounts behind the expression's current and earlier versions."""
    records = (line.split("\t") for line in (folder / "credits.txt").read_text().splitlines())
    return {account for _, account, _, _, expressions in records if EXPRESSION in expressions.split(",")}


def title(portrait: str) -> str:
    return portrait.replace("_", " ").title().replace("Emark", "!").replace("Qmark", "?")


def main() -> None:
    collection, red = Path(sys.argv[1]), Path(sys.argv[2])
    names = read_names(collection)
    portraits = defaultdict(list)
    missing = []
    for tiles in sorted((red / "data" / "kao_generated_runtime").glob("*/*.at4px")):
        number, _, shiny = tiles.parent.name.partition("_")
        form = f"{FORMS.get(tiles.stem, 0):04}"
        folder = collection / "portrait" / number
        if shiny:
            folder = folder / form / SHINY
        elif form != FIRST_FORM:
            folder = folder / form
        artists = read_artists(folder) if (folder / "credits.txt").exists() else set()
        if not artists:
            missing.append(f"{tiles.parent.name}/{tiles.stem}")
        for account in artists:
            label = f"{title(tiles.stem)} (shiny)" if shiny else title(tiles.stem)
            portraits[plain(names.get(account) or "") or f"Discord user {plain(account)}"].append(label)

    rows = [
        f"| {artist} | {', '.join(made)} |"
        for artist, made in sorted(portraits.items(), key=lambda item: (-len(item[1]), item[0].lower()))
    ]
    CREDITS.write_text(INTRODUCTION + "\n".join(rows) + "\n")
    print(f"{CREDITS.name}: {len(portraits)} artists, {len(missing)} portraits without a record")
    for portrait in missing:
        print(f"    {portrait}")


if __name__ == "__main__":
    main()
