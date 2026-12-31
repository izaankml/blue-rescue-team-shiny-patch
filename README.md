# Pokémon Mystery Dungeon: Blue Rescue Team - Shiny Patch+

A patch for the Nintendo DS game that adds shiny Pokémon, control of the whole team, and quality of life options. It brings the features of Shiny Patch+ for Red Rescue Team to Blue Rescue Team, with its second screen, music, and touch controls. Shiny Patch+ builds on the [Shiny Patch](https://github.com/jtjanecek/rogue-rescue-team/releases/tag/shiny-patch-v1.0.0) by jtjanecek and the Rogue Rescue Team developers.

## How to install

You need your own copy of the USA/Australia version of Blue Rescue Team (game code APHE). The patch file does not contain the game.

1. Check your ROM: its CRC32 is `B6C4143E`, and its SHA-1 is `503edef4fe6088bca00616efcac3b13da90cd105`.
2. Apply the `.bps` file with a patcher that reads the BPS format, such as [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/), which runs in a browser, or Floating IPS. The patcher refuses a ROM that does not match.
3. Open the patched ROM in your emulator.

The patch is made for emulators, with Delta on iPhone as the main target. **It has not been tested on a real Nintendo DS.** If you try it on one, please report how it went.

Saves from the original game load with the default settings. Keep a backup of your save before you use it with the patch.

## Features

**Shinies**
- Every Pokémon can be shiny, in dungeons, on both screens, in town, and in Friend Areas.
- Choose how rare they are: Purist (1 in 2048), Balanced, Parent, or your own rates from 1 in 1 to 1 in 8192, with separate rates for legendary Pokémon and for Celebi and Jirachi.
- A notice appears when a shiny is on the floor. Every shiny you beat offers to join, and it opens its own Friend Area.
- The summary shows whether a Pokémon is shiny.
- Shiny Pokémon speak with shiny portraits, in town and in the scenes of a dungeon.
- One shiny of every Pokémon fits on the team's roster at the same time.

**Team control**
- In Manual, you choose every action for every team member. Press START in a dungeon to switch between Auto and Manual.
- Hold L to see a member's moves, and press A, B, X, or Y to use one at once. The list also shows the set item that L+R throws.
- In Auto, an ally can have the tactic Fight beside me: it stays near the leader, attacks foes within 3 tiles of the leader, and leaves sleeping foes alone.
- Eat and Ingest ask which team member takes the item, and allies keep what they hold.
- Place puts down the item that a member holds, on the floor where it stands.
- Up and Down in the summary go to the next Pokémon, in dungeons and in town, and a window shows its name.
- IQ skills are listed in groups. Skills between the same two lines switch each other off. Left and Right turn the page.

**Recruiting**
- Every Pokémon can be recruited, including those that were only in Red Rescue Team, and Munchlax.
- Teams have no body size limit.
- Permanent recruits: a Pokémon that joins stays with you, even if it faints or the run fails.
- Exp All: friends who stay home earn all or half of what the leader earns.
- Skarmory, Team Meanies, and Latios can be fought again after the story.

**Everything else**
- Pick any Pokémon as your hero and partner, or take the personality quiz. If you do not like the quiz's result, turn it down and pick another. Pokémon without a portrait in the original game have one.
- TMs and held items have colors on the floor and in the bag.
- Jirachi can turn your hero and partner shiny.
- Rename any friend from the friend list, as often as you like.
- Change Base: once your team base is finished, its mailbox lets you pick any of the 16 base designs.
- Persistent party: your whole team stays with you from day to day.
- No wind wait: waiting with A+B stops once something is stirring, so the wind does not blow you out of the dungeon.
- When you choose a dungeon from the list, the game asks before you set off.
- The stairs ask before you leave a floor with an unfinished mission. The offer to leave after a finished mission tells how many more are ahead.
- Delete a job from the mailbox without accepting it first.
- Feed a Gummi to anyone on the team from the item list in town.
- Kangaskhan has Store All, which puts the whole bag in storage except for money, used TMs, and what is over the storage limit. You can take out several of any item at once, up to the free slots in your bag.
- Kecleon buys several items at once: mark them with L or R in the list and sell them for one price.
- The shops, the storage, and the bank gray out choices that cannot work, such as Store with an empty bag.
- One press of B skips the whole intro, logos included.
- Text speed: messages appear at the original speed, twice as fast, or a page at once. Scenes that run by themselves keep their speed.
- Holding B no longer skips messages about new levels, and a message about a new tactic waits until you press a button.
- Dungeon speed and text speed are Fast by default on a new game.

The settings are in the Shiny Patch+ menu. It opens at the start of a new game, from Others in town and in dungeons, and at Wigglytuff's shop.

## New buttons

| Buttons | What they do |
|---|---|
| START, or L+START with GBA controls | Switch team control between Auto and Manual, in a dungeon |
| L+A, L+B, L+X, L+Y | Use a move, in a dungeon |
| B+Y | Show the message log. The original game uses L+B |
| B, during the intro | Go straight to the main menu |
| A+B+START+SELECT | Restart the game without saving |

## Good to know

- Nobody joins and nothing is shiny during the fugitive chapters, when the original game closes recruiting. Only the hero and the partner flee, so your other allies go home.
- When someone joins a team of four, you choose who goes home: the newcomer or an ally. Both stay recruited, and an ally's held item goes into the Toolbox, or on the floor if the Toolbox is full. The leader stays, and so does the partner during the story.
- With Permanent recruits off, a Pokémon that joined and went home on a failed run is lost, like the rest of that run's recruits.
- Most story bosses are never shiny in their first fight. Mewtwo can be, and can join the first time you beat it.
- A normal Pokémon joins only if you have its Friend Area with a free place. A shiny that joins a full Friend Area lets you choose who leaves.
- A save made with an earlier version of this patch keeps the original text speed until you change it.
- At the two faster text speeds, holding B leaves each page up for half a second, and messages that used to turn their own pages wait for a button.
- An ally can use Fight beside me from level 1. New recruits start with the game's normal tactic.
- In the summary's list of status problems, Up and Down first go through the list, and to the next Pokémon at its ends.
- In Manual, allies set off hidden traps, as the leader does.
- Added portraits have one expression. The original game's normal portraits keep all of theirs.
- A hero or partner that the original game does not offer acts out the story's scenes with frames made for other moves, so its face does not always match the scene.

## Build it yourself

You need Python 3.11 or later and the Arm GNU Toolchain (`arm-none-eabi-gcc`).

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp "your copy of the game.nds" roms/baserom.nds
.venv/bin/python tools/build.py        # build/blue_shiny.nds
.venv/bin/python tools/run_checks.py   # plays the build in the DeSmuME emulator and checks it
.venv/bin/python tools/make_patch.py   # build/release/*.bps, and a .zip with the credits to publish
```

The new code is in `src`. The files in `symbols` hold the addresses of the game's functions and the list of changed instructions.

## Credits

- jtjanecek and the Rogue Rescue Team developers: the Shiny Patch for Red Rescue Team, its shiny colors, and many of its features.
- Cipnit: Complete Team Control for Explorers of Sky and Red Rescue Team, which team control follows.
- Frostbyte: Move Shortcuts for Explorers of Sky, which the move buttons follow.
- [PMD SpriteCollab](https://sprites.pmdcollab.org/): the added portraits. [PORTRAIT_CREDITS.md](assets/PORTRAIT_CREDITS.md) names everyone who worked on each one, and has to stay with the patch wherever it is shared. The artists' work is under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), so this patch may not be sold. Portraits listed there under Spike Chunsoft come from the official games.
- The pret project's `pmd-red` decompilation: names and addresses for much of the game's code.
- [kollinmurphy's `pmd-red` fork](https://github.com/kollinmurphy/pmd-red): the ideas for Fight beside me, text speed, Store All, and many other conveniences.
- The authors of `ndspy` and `py-desmume`, which the build and the checks use.

Pokémon Mystery Dungeon belongs to Nintendo, Creatures, GAME FREAK, The Pokémon Company, and Spike Chunsoft. This is an unofficial fan project and is not connected to them.
