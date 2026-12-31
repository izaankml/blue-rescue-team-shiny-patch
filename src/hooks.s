    .syntax unified
    .arm
    .text

@ Replaces "ldr r0, =gGameOptionsRef" in the input loop, so every other register must survive.
    .global TeamControlToggleHook
    .type TeamControlToggleHook, %function
TeamControlToggleHook:
    push    {r1-r3, r12, lr}
    bl      UpdateTeamControlToggle
    ldr     r0, =gGameOptionsRef
    pop     {r1-r3, r12, pc}
    .pool

@ Replaces "strhne r1, [r0, #80]" at the end of a turn. The branch that follows uses the same condition.
    .global SpeedBoostHook
    .type SpeedBoostHook, %function
SpeedBoostHook:
    bxeq    lr
    push    {r3, lr}
    bl      RestartRoundsAfterSpeedBoost
    movs    r0, #1
    pop     {r3, pc}

@ The waiting code keeps the idle Pokémon in r7.
    .global KeepsFacingHook
    .type KeepsFacingHook, %function
KeepsFacingHook:
    mov     r0, r7
    b       KeepsFacing

@ The code for a step onto a trap keeps the trap in r8 and the Pokémon in r9.
    .global TrapHook
    .type TrapHook, %function
TrapHook:
    mov     r0, r8
    mov     r1, r9
    b       IsTrapActiveFor

@ Giving and swapping an item keep the acting Pokémon in r8 and the other one in r7.
    .global GiveItemHook
    .type GiveItemHook, %function
GiveItemHook:
    mov     r0, r8
    mov     r1, r7
    b       KeepsNextTurn

@ Taking an item keeps them in r7 and r6.
    .global TakeItemHook
    .type TakeItemHook, %function
TakeItemHook:
    mov     r0, r7
    mov     r1, r6
    b       KeepsNextTurn

@ The orb code keeps the Pokémon that uses the orb in r6.
    .global OrbDirectionHook
    .type OrbDirectionHook, %function
OrbDirectionHook:
    mov     r0, r6
    b       ChoosesOwnDirection

@ The team panel code keeps the member's info in r5.
    .global LeaderLabelHook
    .type LeaderLabelHook, %function
LeaderLabelHook:
    mov     r2, r5
    b       WriteLeaderLabel

    .global TacticLabelHook
    .type TacticLabelHook, %function
TacticLabelHook:
    mov     r2, r5
    b       WriteTacticLabel

@ Replaces "ldr r0, =gRealInputs" in the input loop, which keeps the leader in r8.
    .global MoveShortcutsHook
    .type MoveShortcutsHook, %function
MoveShortcutsHook:
    push    {r4, lr}
    mov     r0, r8
    bl      UpdateMoveShortcuts
    pop     {r4, lr}
    cmp     r0, #1
    ldreq   pc, =InputLoopNextFrame
    ldrhi   pc, =InputLoopEnd
    ldr     r0, =gRealInputs
    bx      lr
    .pool

@ Replaces "mov r0, r5" at the end of spawning a wild Pokémon, which keeps it in r5 and what it was spawned from in r7.
    .global WildSpawnHook
    .type WildSpawnHook, %function
WildSpawnHook:
    mov     r0, r5
    mov     r1, r7
    b       RollWildShiny

@ Replaces "strh r3, [sp]", the flags of a new hero or partner, whose species is in r0.
    .global NewStarterHook
    .type NewStarterHook, %function
NewStarterHook:
    push    {r0, r1, r3, lr}
    mov     r1, r3
    bl      RollNewPokemonFlags
    mov     r12, r0
    pop     {r0, r1, r3, lr}
    strh    r12, [sp]
    bx      lr

@ Replaces "strh r4, [r9]", the flags of any other new Pokémon, whose species is in r8.
    .global NewPokemonHook
    .type NewPokemonHook, %function
NewPokemonHook:
    push    {r2, r3, r4, lr}
    mov     r0, r8
    mov     r1, r4
    bl      RollNewPokemonFlags
    strh    r0, [r9]
    pop     {r2, r3, r4, pc}

@ Replaces "strh r0, [r6]", the flags of a Pokémon that joins through the story. What it is made from is in r1.
    .global NewStoryPokemonHook
    .type NewStoryPokemonHook, %function
NewStoryPokemonHook:
    push    {r1, lr}
    mov     r2, r0
    ldrsh   r0, [r1, #4]
    mov     r1, r2
    bl      RollNewPokemonFlags
    strh    r0, [r6]
    pop     {r1, pc}

@ The check for joining keeps the info of the Pokémon that may join in r4.
    .global IsJoiningAllowedHook
    .type IsJoiningAllowedHook, %function
IsJoiningAllowedHook:
    mov     r1, r4
    b       IsJoiningAllowed

    .global RefusesToJoinHook
    .type RefusesToJoinHook, %function
RefusesToJoinHook:
    mov     r0, r4
    b       RefusesToJoin

    .global CanJoinHook
    .type CanJoinHook, %function
CanJoinHook:
    mov     r1, r4
    b       CanJoin

    .global GetJoinRateHook
    .type GetJoinRateHook, %function
GetJoinRateHook:
    mov     r1, r4
    b       GetJoinRate

@ The flags of a Pokémon that has joined: it exists, it is on the team, and it may be shiny.
@ Joining after a battle replaces "mov r1, #3" and keeps the RecruitInfo in r9.
    .global JoinedFlagsHook
    .type JoinedFlagsHook, %function
JoinedFlagsHook:
    ldrb    r1, [r9, #14]
    cmp     r1, #0
    moveq   r1, #3
    movne   r1, #7
    bx      lr

@ Joining without a battle replaces "mov r2, #3" and keeps the RecruitInfo on the stack.
    .global JoinedInPeaceFlagsHook
    .type JoinedInPeaceFlagsHook, %function
JoinedInPeaceFlagsHook:
    ldrb    r2, [sp, #16 + 14]
    cmp     r2, #0
    moveq   r2, #3
    movne   r2, #7
    bx      lr

@ Joining after a battle: replaces "mov r0, r6" after the check for a free place in the
@ team. The recruiter is in sl and the RecruitInfo in r9.
    .global BattleJoinRoomHook
    .type BattleJoinRoomHook, %function
BattleJoinRoomHook:
    mov     r0, sl
    ldrsh   r1, [r9]
    ldrb    r2, [r9, #14]
    bl      HasRoomToJoin
    cmp     r0, #0
    beq     BattleJoinRefused
    mov     r0, r6
    b       BattleJoinAfterRoomCheck

@ Joining a full team after a battle: replaces the refusal. The recruiter is in sl and the
@ RecruitInfo in r9. The game keeps the newcomer's place in the team in r4.
    .global BattleJoinFullTeamHook
    .type BattleJoinFullTeamHook, %function
BattleJoinFullTeamHook:
    mov     r0, sl
    mov     r1, r9
    bl      MakeRoomOnTeam
    cmp     r0, #0
    blt     BattleJoinRefused
    mov     r4, r0
    mov     r0, r6
    b       BattleJoinAfterRoomCheck

@ Replaces "add r0, r3, r0", which adds the dungeon team's offset in r0 to the roster in r3.
@ The newcomer's flags are in r1 and the offset of its entry in the team in r2.
    .global NewMemberEntryHook
    .type NewMemberEntryHook, %function
NewMemberEntryHook:
    push    {r0, r1, r2, lr}
    add     r1, r0, r2
    mov     r0, r3
    bl      GetNewMemberBase
    mov     r3, r0
    pop     {r0, r1, r2, lr}
    add     r0, r3, r0
    bx      lr

@ Replaces the call that counts a new member, with the member's entry in r7. Letting the
@ newcomer go takes the path of a member that could not be placed on the floor. One that goes
@ home is not placed on the floor either.
    .global BattleJoinCommitHook
    .type BattleJoinCommitHook, %function
BattleJoinCommitHook:
    mov     r0, r7
    bl      CommitRecruit
    cmp     r0, #0
    beq     BattleJoinCouldNotSpawn
    bl      IncrementAdventureNumJoined
    bl      IsNewcomerGoingHome
    cmp     r0, #0
    bne     BattleJoinAfterSpawn
    b       BattleJoinAfterCount

@ The message for a member that could not be placed on the floor, with its entry in r7.
    .global BattleJoinFailedHook
    .type BattleJoinFailedHook, %function
BattleJoinFailedHook:
    mov     r2, r7
    b       LogFailedJoin

@ Joining without a battle: replaces "ldrsh r0, [sp, #16]" after the check for a free place
@ in the team. The recruiter is in r6 and the RecruitInfo at sp + 16.
    .global PeacefulJoinRoomHook
    .type PeacefulJoinRoomHook, %function
PeacefulJoinRoomHook:
    mov     r0, r6
    ldrsh   r1, [sp, #16]
    ldrb    r2, [sp, #16 + 14]
    bl      HasRoomToJoin
    cmp     r0, #0
    beq     PeacefulJoinEnd
    ldrsh   r0, [sp, #16]
    b       PeacefulJoinAfterRoomCheck

@ Replaces the call that counts a new member, with the member's entry in r8. The Pokémon is
@ still on the floor, so letting it go only empties the entry and ends the sequence.
    .global PeacefulJoinCommitHook
    .type PeacefulJoinCommitHook, %function
PeacefulJoinCommitHook:
    mov     r0, r8
    bl      CommitRecruit
    cmp     r0, #0
    strheq  r0, [r8]
    beq     PeacefulJoinEnd
    bl      IncrementAdventureNumJoined
    b       PeacefulJoinAfterCount

@ Replaces "cmp r0, #0" after placing a new member on the floor, with its entry in r8.
    .global PeacefulJoinSpawnHook
    .type PeacefulJoinSpawnHook, %function
PeacefulJoinSpawnHook:
    cmp     r0, #0
    bxne    lr
    push    {r0, lr}
    mov     r0, r8
    bl      DropRecruit
    pop     {r0, lr}
    cmp     r0, #0
    bx      lr

@ The code that puts a member on the floor keeps its entry in the team in r7.
    .global FinishTeamMemberHook
    .type FinishTeamMemberHook, %function
FinishTeamMemberHook:
    mov     r1, r7
    b       FinishTeamMember

@ Replaces "ldrsh r0, [r2, #8]" after a member's state was copied from its info in r1 to its entry in r2.
    .global CopyShininessHook
    .type CopyShininessHook, %function
CopyShininessHook:
    push    {r2, r3, r4, lr}
    mov     r0, r1
    mov     r1, r2
    bl      CopyShininessToTeam
    pop     {r2, r3, r4, lr}
    ldrsh   r0, [r2, #8]
    bx      lr

@ The drawing code keeps the Pokémon being drawn in r5.
    .global DungeonPaletteHook
    .type DungeonPaletteHook, %function
DungeonPaletteHook:
    mov     r1, r5
    b       ChooseDungeonPalette

@ The summary code keeps what it shows in r7. The arguments here are those of the next heading.
    .global PrintShinyLineHook
    .type PrintShinyLineHook, %function
PrintShinyLineHook:
    mov     r0, r7
    mov     r1, r3
    b       PrintShinyLine

@ The code for a team panel keeps the member's info in r4.
    .global TeamPanelPaletteHook
    .type TeamPanelPaletteHook, %function
TeamPanelPaletteHook:
    mov     r1, r4
    b       ChooseDungeonPalette

@ The code for a new character in town keeps the kind of character in r8.
    .global TownPaletteHook
    .type TownPaletteHook, %function
TownPaletteHook:
    mov     r2, r8
    b       ChooseTownPalette

@ The copy loop of each screen keeps the current queue entry in r5.
    .global CopySpriteTilesHook
    .type CopySpriteTilesHook, %function
CopySpriteTilesHook:
    mov     r3, r5
    b       CopySpriteTiles

    .global CopyTopSpriteTilesHook
    .type CopyTopSpriteTilesHook, %function
CopyTopSpriteTilesHook:
    mov     r3, r5
    b       CopyTopSpriteTiles

@ Team sprite slots. Each search replaces the game's search for free team slots, which
@ allows no more than six.

@ Putting a member on a floor: the body size is in r6, and the slot goes to r7.
    .global TeamSpawnSlotsHook
    .type TeamSpawnSlotsHook, %function
TeamSpawnSlotsHook:
    mov     r0, r6
    bl      FindTeamSpriteSlots
    mov     r7, r0
    b       TeamSpawnAfterSlotSearch

@ Restoring a member from a quicksave: the body size is in r5, and the slot goes to r6.
    .global RestoreSlotsHook
    .type RestoreSlotsHook, %function
RestoreSlotsHook:
    mov     r0, r5
    bl      FindTeamSpriteSlots
    mov     r6, r0
    b       RestoreAfterSlotSearch

@ Whether a Pokémon may join after a battle: the body size is in r7, and the slot goes to r8.
    .global RecruitSlotsHook
    .type RecruitSlotsHook, %function
RecruitSlotsHook:
    mov     r0, r7
    bl      FindRecruitSpriteSlots
    mov     r8, r0
    b       RecruitAfterSlotSearch

@ Whether a Pokémon may join a full team: replaces the start of the refusal, and returns from the
@ game's function. The beaten Pokémon is in r9.
    .global RecruitFullTeamHook
    .type RecruitFullTeamHook, %function
RecruitFullTeamHook:
    mov     r0, r9
    bl      MayJoinFullTeam
    pop     {r4, r5, r6, r7, r8, r9, sl, pc}

@ Whether a Pokémon may join without a battle: the body size is in r4, and the slot goes to r5.
    .global PeacefulSlotsHook
    .type PeacefulSlotsHook, %function
PeacefulSlotsHook:
    mov     r0, r4
    bl      FindTeamSpriteSlots
    mov     r5, r0
    b       PeacefulAfterSlotSearch

@ Replaces "add r0, r1, #64", which turns the slot in r7 into a tile number. The body size
@ is in r6.
    .global TeamSpawnTileHook
    .type TeamSpawnTileHook, %function
TeamSpawnTileHook:
    mov     r0, r7
    mov     r1, r6
    b       ClaimTeamSpriteSlots

@ The same for the slot in r6 and the body size in r5, when restoring a quicksave.
    .global RestoreTileHook
    .type RestoreTileHook, %function
RestoreTileHook:
    mov     r0, r6
    mov     r1, r5
    b       ClaimTeamSpriteSlots

@ Exp All: counts the leader's exp before the game's own checks, which skip level 100.
@ Replaces the first instruction of AddExpPoints(attacker, target, exp).
    .global AddExpPointsHook
    .type AddExpPointsHook, %function
AddExpPointsHook:
    push    {r0, r1, r2, lr}
    mov     r0, r1
    mov     r1, r2
    bl      CountLeaderExp
    pop     {r0, r1, r2, lr}
    ldr     r3, [r1, #112]
    b       AddExpPointsAfterEntry

@ Exp All: replaces "str r0, [r4, #24]", which copies a member's exp as it enters a floor.
@ The member's info is in r4 and its team entry in r7. The game reads r3 next.
    .global SpawnExpHook
    .type SpawnExpHook, %function
SpawnExpHook:
    str     r0, [r4, #24]
    push    {r3, lr}
    mov     r0, r4
    mov     r1, r7
    bl      GrantBankedExp
    pop     {r3, pc}

@ Munchlax: replaces the first instruction of GetRandomFloorMonsterId(group).
    .global PickFloorMonsterHook
    .type PickFloorMonsterHook, %function
PickFloorMonsterHook:
    push    {r0, lr}
    bl      RollMunchlax
    cmp     r0, #0
    popne   {r1, pc}
    pop     {r0, lr}
    push    {r4, r5, lr}
    b       PickFloorMonsterAfterEntry

@ A team member that faints frees its slots. The fainting Pokémon is in sl.
    .global FaintSlotsHook
    .type FaintSlotsHook, %function
FaintSlotsHook:
    mov     r0, sl
    bl      FreeTeamSpriteSlots
    b       FaintAfterFreeingSlots

@ Rematches: where every choice of a boss room's scene meets. The room's scene data is in r4.
    .global BossRematchHook
    .type BossRematchHook, %function
BossRematchHook:
    mov     r0, r4
    bl      StartBossRematch
    cmp     r0, #0
    popne   {r4, pc}
    ldr     r0, =gDungeon
    b       BossRoomSetupAfterHook
    .pool

@ Rematches: the case for a boss that faints in a room with no scene. The fainted boss's behavior is in r1.
    .global BossRematchFaintHook
    .type BossRematchFaintHook, %function
BossRematchFaintHook:
    mov     r0, r1
    bl      HandleRematchBossFaint
    b       BossFaintEnd

@ Rematches: replaces the call that logs a Pokémon joining after a battle. The new team member is in r7.
    .global LogJoinWithTwinHook
    .type LogJoinWithTwinHook, %function
LogJoinWithTwinHook:
    mov     r2, r7
    b       LogJoinWithTwin

@ Jirachi's wish: where every wish meets before Jirachi falls asleep. The choice is in r9 and Jirachi in sl.
    .global JirachiWishHook
    .type JirachiWishHook, %function
JirachiWishHook:
    mov     r0, r9
    mov     r1, sl
    bl      GrantNewWish
    ldr     r0, =gJirachiSleepsDialogue
    b       JirachiWishEndAfterHook
    .pool

@ Text speed: replaces "ldrh r2, [r1]", the held buttons, where a page of a message waits for a press.
@ The code around it keeps the message's flags in r0.
    .equ HELD_BUTTON_B, 2
    .global HeldButtonsOnPageHook
    .type HeldButtonsOnPageHook, %function
HeldButtonsOnPageHook:
    push    {r0, r1, r3, lr}
    bl      MayHeldButtonTurnPage
    cmp     r0, #0
    pop     {r0, r1, r3, lr}
    ldrh    r2, [r1]
    biceq   r2, r2, #HELD_BUTTON_B
    bx      lr

@ Fight beside me: replaces "add r2, sp, #0" where a Pokémon that acts on its own has chosen the direction
@ to walk in. The Pokémon is in sl and the direction in r8.
    .global QuietDirectionHook
    .type QuietDirectionHook, %function
QuietDirectionHook:
    push    {r12, lr}
    mov     r0, sl
    mov     r1, r8
    bl      ChooseQuietDirection
    mov     r8, r0
    pop     {r12, lr}
    add     r2, sp, #0
    bx      lr

@ The game's functions for exp and for level-up items, entered past the first instruction, which
@ their hooks replace.
    .global GrantGainedExpOriginal
    .type GrantGainedExpOriginal, %function
GrantGainedExpOriginal:
    push    {r4, r5, r6, r7, r8, r9, r10, r11, lr}
    b       GrantGainedExpAfterEntry

    .global LevelUpTargetOriginal
    .type LevelUpTargetOriginal, %function
LevelUpTargetOriginal:
    push    {r4, r5, r6, r7, r8, r9, r10, r11, lr}
    b       LevelUpTargetAfterEntry

@ Item colors: replaces the first instruction of GetGlyph(code), so the colored TM glyphs come first.
    .global GetGlyphHook
    .type GetGlyphHook, %function
GetGlyphHook:
    push    {r0, lr}
    bl      GetTmGlyph
    cmp     r0, #0
    popne   {r1, pc}
    pop     {r0, lr}
    push    {r4, r5, r6, r7, r8, r9, lr}
    b       GetGlyphAfterEntry

@ Munchlax's spot: the game's two Friend Area capacity functions, entered past the first
@ instruction, which their hooks replace.
    .global GetFriendAreaCapacityShownOriginal
    .type GetFriendAreaCapacityShownOriginal, %function
GetFriendAreaCapacityShownOriginal:
    push    {r4, r5, r6, r7, r8, lr}
    b       GetFriendAreaCapacityShownAfterEntry

    .global GetFriendAreaCapacityOriginal
    .type GetFriendAreaCapacityOriginal, %function
GetFriendAreaCapacityOriginal:
    push    {r4, r5, r6, r7, r8, lr}
    b       GetFriendAreaCapacityAfterEntry

@ The code that opens a portrait in town keeps the text box's speaker in r4.
    .global TownPortraitHook
    .type TownPortraitHook, %function
TownPortraitHook:
    ldrsh   r1, [r4]
    b       OpenTownPortrait

@ A dungeon scene keeps the line of dialogue in r8, with its speaker after the first four bytes.
    .global ScenePortraitHook
    .type ScenePortraitHook, %function
ScenePortraitHook:
    ldrsh   r1, [r8, #4]
    b       OpenScenePortrait

@ The loop over the cues of a scene keeps the cue in r4, and whether anyone waited for it in r1.
    .global FinishCueHook
    .type FinishCueHook, %function
FinishCueHook:
    mov     r0, r4
    b       FinishCue

@ Replaces the first instruction of the function that clears the cues.
    .global ResetCuesHook
    .type ResetCuesHook, %function
ResetCuesHook:
    push    {lr}
    bl      ForgetHeldCues
    b       ResetCuesAfterEntry

@ The sell list keeps the slot of the item it draws in r8.
    .global GetPriceBesideMarkedHook
    .type GetPriceBesideMarkedHook, %function
GetPriceBesideMarkedHook:
    mov     r1, r8
    b       GetPriceBesideMarked

@ The step of the town item list's menu that feeds a Gummi to the menu's Pokémon, as a function.
    .global EatGummiOriginal
    .type EatGummiOriginal, %function
EatGummiOriginal:
    push    {r4, lr}
    sub     sp, sp, #8
    b       EatGummiAfterMenu

@ Where the item menu leaves with the chosen action in r0. The leader's info is in r9.
    .equ ACTION_GIVE_ITEM, 54
    .global ItemMenuActionHook
    .type ItemMenuActionHook, %function
ItemMenuActionHook:
    cmp     r0, #ACTION_GIVE_ITEM
    beq     ItemMenuAskWhoReceives
    mov     r0, r9
    bl      AskWhoConsumesItem
    cmp     r0, #0
    beq     ItemMenuAgain
    b       ItemMenuLeave

@ Replaces "ldrb r0, [r4, #7]" where the item menu lists what to do with a member's held item.
@ The holder's info is in r4, the item in r9, and r6 is set if the holder can't act. Ginseng does
@ nothing for an ally, so it is grayed out as the TMs are, through r5.
    .equ ITEM_GINSENG, 73
    .global HeldItemChoicesHook
    .type HeldItemChoicesHook, %function
HeldItemChoicesHook:
    ldrb    r0, [r9, #2]
    cmp     r0, #ITEM_GINSENG
    moveq   r5, #1
    mov     r0, r4
    mov     r1, r9
    mov     r2, r6
    b       AddHeldItemChoices

@ Replaces "mov r6, r1" where a species' level-up data is looked up, which keeps the species in r6.
@ Munchlax uses Wailmer's data, as its own is a placeholder. Changes only r6 and the flags.
    .equ MONSTER_WAILMER, 345
    .equ MONSTER_MUNCHLAX, 420
    .global LevelUpSpeciesHook
    .type LevelUpSpeciesHook, %function
LevelUpSpeciesHook:
    mov     r6, r1
    cmp     r6, #MONSTER_MUNCHLAX
    subeq   r6, r6, #(MONSTER_MUNCHLAX - MONSTER_WAILMER)
    bx      lr

@ Munchlax's spot: replaces "add r1, r1, r4" where a Friend Area map finds the Pokémon for a place.
@ r1 is the area's first roster index and r4 the place. Frigid Cavern's eighth place shows the
@ extra spot. Changes only r1 and the flags.
    .equ FRIGID_CAVERN_FIRST_INDEX, 384
    .equ FRIGID_CAVERN_EXTRA_PLACE, 7
    .global FriendAreaPlaceRosterIndex
    .type FriendAreaPlaceRosterIndex, %function
FriendAreaPlaceRosterIndex:
    cmp     r4, #FRIGID_CAVERN_EXTRA_PLACE
    cmpeq   r1, #FRIGID_CAVERN_FIRST_INDEX
    addne   r1, r1, r4
    bxne    lr
    mov     r1, #412
    add     r1, r1, #1
    bx      lr
