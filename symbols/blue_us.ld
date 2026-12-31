/* Blue Rescue Team (USA, Australia) addresses. Names follow pret/pmd-red. */

/* Variables */
gDungeon                        = 0x020EB994;
gGameOptionsRef                 = 0x020EAFA4;
gRealInputs                     = 0x020F5CC0;
gSpeedTurns                     = 0x021B1398;

/* Overlay 1: dungeon */
DungeonRunFrameActions          = 0x0214406C;
IsFloorOver                     = 0x021495E4;
FixedPointToInt                 = 0x02064184;
RunAllyTurns                    = 0x02149A28;
RunLeaderTurn                   = 0x02149F14;
EntityIsValid                   = 0x0214B9FC;
TryPointCameraToMonster         = 0x0217E0F4;
CalcSpeedStage                  = 0x021894A8;
ExecuteEntityDungeonAction      = 0x0218BADC;
DisplayActions                  = 0x0218EAE0;
GetLeader                       = 0x021A246C;
gLeaderPointer                  = 0x021C2788;
AddActionToDungeonSubMenu       = 0x0214A390;
SetActionUnusableInDungeonSubMenu = 0x0214A2F4;
SortDungeonSubMenu              = 0x0214A1E0;
ShouldDisplayEntity             = 0x0214ABE0;
DisplayDungeonMessage           = 0x0215CD54;
StopDashing                     = 0x0216E75C;
TurnEntity                      = 0x0218278C;
TickStatusAndHealthRegen        = 0x0218D180;
SetLeaderActionToNothing        = 0x0214A7F4;
SubstitutePlaceholderStringTags = 0x0214A850;
GetTeamMemberIndex              = 0x0214A8E0;
CanMonsterUseMove               = 0x02162698;
ShouldRunAwayAndShowEffect      = 0x02188224;
BufferMoveName                  = 0x02063DB0;
gFormatBuffer_Items             = 0x02134450;
gFormatBuffer_Monsters          = 0x02134590;
gText_TooScaredToAttack         = 0x021B2B64;
gText_MovesOf                   = 0x021B2C68;
InputLoopNextFrame              = 0x0217019C;
InputLoopEnd                    = 0x021701A8;
WriteTacticName                 = 0x0205D10C;
SetBackgroundChanged            = 0x02009EF0;
gDrawnTeamCount                 = 0x021C2D08;
gDungeonBrightness              = 0x021C284C;
SetMonsterActionFields          = 0x0214A7CC;
LogMessageWithPopupCheckUser    = 0x0215D5A8;
GetLeaderActionId               = 0x02171430;
GetLeaderActionContainer        = 0x02171448;
AskToQuickSave                  = 0x02179624;

/* Portraits */
gFileSlots                      = 0x020F85E8;
gLastFileSlot                   = 0x020EA168;
OpenOriginalPortrait            = 0x0205ACB4;
LoadFileData                    = 0x02009658;
CutsceneGetPartner              = 0x021A595C;

/* Any starter */
LoadTalkText                    = 0x0217DF50;
gHasScriptCues                  = 0x02166178;
gScriptCues                     = 0x02166268;
ResetCuesAfterEntry             = 0x02150EF8;
IsOriginalStarterInTown         = 0x0215C4A8;
gTownCharacters                 = 0x02165F0C;

/* Dungeon Others menu */
gDungeonMenu                    = 0x0213CD94;
IsFloorwideFixedRoom            = 0x0206A0E8;
DungeonShowWindows              = 0x021433C8;
ResetDungeonWindows             = 0x02143440;
UpdateMinimap                   = 0x021458A8;
gPlayerDotMapPosition           = 0x021C2728;
SelectMinimapScreen             = 0x02146464;
DisplayMessageLog               = 0x0215DC8C;
RequestTopScreenStats           = 0x0215DEC4;
DrawTopScreenStats              = 0x0215E0C4;
DrawTopScreenTeam               = 0x0215E284;
ForgetDrawnTeam                 = 0x0215EA54;
ShowHintsMenu                   = 0x02178440;
ShowMissionObjectivesMenu       = 0x02179668;
ShowQuicksaveGiveUpMenu         = 0x021796A8;
ShowGameOptionsMenu             = 0x02179B34;
ShowRecruitmentSearchMenu       = 0x0217A640;
gText_Hints                     = 0x021B26A8;
gText_QuicksaveOrGiveUp         = 0x021B272C;
gText_RecruitmentSearchUnusable = 0x021B2768;
gText_GameOptions               = 0x021B2890;
gText_MissionObjectives         = 0x021B28C8;
gText_MessageLog                = 0x021B29D8;
gText_RecruitmentSearch         = 0x021B2C28;
gText_Others                    = 0x021B2DE8;

/* Town Others menu */
HandleTownOthersMenu            = 0x0202AE28;
ListTownOthersEntries           = 0x0202AF48;
SetTownOthersState              = 0x0202B2FC;
gTownOthersMenu                 = 0x020EADCC;

/* Wigglytuff's shop */
HandleFriendAreaShopMenu        = 0x020315F0;
ListFriendAreaShopEntries       = 0x02031818;
SetFriendAreaShopState          = 0x02032258;
gFriendAreaShop                 = 0x020EAE04;

/* Friend list */
HasSpeciesName                  = 0x0205B340;
gFriendListMenu                 = 0x020EAE38;

/* Mailbox */
HandleMailboxMenu               = 0x0204365C;
ListMailboxEntries              = 0x020438F0;
SetMailboxState                 = 0x02043D44;
ListMailActions                 = 0x02043790;
HandleMailActionMenu            = 0x020433F4;
IsMailboxEmpty                  = 0x02040020;
CloseMailList                   = 0x020402B8;
FillMailboxGaps                 = 0x02067A2C;
ClearMail                       = 0x02067ACC;
GetMail                         = 0x02067B70;
gMailbox                        = 0x020EAE8C;

/* Dungeon list in town */
DungeonListMenu_Init            = 0x02045904;
DungeonListMenu_MoveMenuTo      = 0x02045898;
DungeonListMenu_GetInput        = 0x020457F8;
DungeonListMenu_GetCurrentRescueDungeonId = 0x020457D0;
DungeonListMenu_Free            = 0x02045750;
GetRescueDungeonName            = 0x02068534;
ResetTextbox                    = 0x02145194;
gDungeonListMenu                = 0x020EAE9C;

/* Intro */
RunTownOrDemo                   = 0x0200CAD0;
gIsPlayingDemo                  = 0x0213CDD0;

/* Message boxes */
DisplayDungeonLoggableMessage   = 0x0215CD24;
GrantGainedExpAfterEntry        = 0x0218B154;
LevelUpTargetAfterEntry         = 0x0218AF44;
gMessagePageFrames              = 0x02134220;
gIsMessageInstant               = 0x02134224;
gMessageFlags                   = 0x02134228;
gMessageTextLeft                = 0x02134234;
gMessageLettersPerFrame         = 0x02134248;

/* Team */
gToolbox                        = 0x020EAF98;
SendHomeAllButLeader            = 0x0205B80C;
SendHomeAllButLeaderAndPartner  = 0x0205B890;
SetStoryFlags                   = 0x0200CD1C;
gRecruitedPokemon               = 0x020EAF94;

/* Shops and storage */
gStorageWork                    = 0x020EAD74;
gRockStorageWork                = 0x020EAD78;
gKecleonWork                    = 0x020EAD7C;
gItemListWork                   = 0x020EAD98;
gLinkShopWork                   = 0x020EADEC;
gFormatArgs                     = 0x02134278;
gCommonCancel                   = 0x020A26C8;
gCommonTake                     = 0x020A26D4;
gCommonStore                    = 0x020A26E0;
gCommonInfo                     = 0x020A26F0;
gStoredAwayTexts                = 0x020A63A0;
OpenPortraitDialogue            = 0x0201DAC8;
UpdateStorageMessage            = 0x020209D0;
ListStorageAnswers              = 0x02021280;
SetStorageState                 = 0x02022174;
CountMarkedItems                = 0x02026050;
ClearMarkedItems                = 0x02026084;
CanStoreListedItem              = 0x02026160;
UpdateItemList                  = 0x02026954;
IsStorageFull                   = 0x02029428;
IsStorageEmpty                  = 0x0202948C;
WriteTownItemName               = 0x020608CC;
HighlightWindowRow              = 0x01FF950C;
SetListTouchInput               = 0x02141DC0;

/* The town's item list */
gTownItemList                   = 0x020EAE08;
ChooseItemAction                = 0x0201BDE0;
CloseItemList                   = 0x02026818;
UpdateItemListMessage           = 0x020324A8;
EatGummiAfterMenu               = 0x020326A4;
ListItemActions                 = 0x02032904;
SetItemListState                = 0x020330E0;
WritePokemonName                = 0x0205B164;

/* Saving */
WriteCardBackup               = 0x0200803C;

/* New game */
AskQuizQuestion                 = 0x02058B58;
ResetQuiz                       = 0x02058E4C;

/* Rematches */
BossRoomSetupAfterHook          = 0x021A67BC;
BossFaintEnd                    = 0x021A60B0;
HandleSkarmoryBossFaint         = 0x021A6BF8;
GetCutsceneFlag                 = 0x02069D18;
HandleFaint                     = 0x0217F318;
SetFacingDirection              = 0x021A5378;
ShowLatiosAbsent                = 0x021ABF94;
CutsceneGetLeader               = 0x021A59BC;
GetEntityFromMonsterBehavior    = 0x021A5680;
PanCameraUp                     = 0x021A4490;
TurnTeamToFaceSouth             = 0x021A3DD4;
LatiosScreenFlash               = 0x021ABEE0;
SetupBossFightHP                = 0x021A3C3C;
ShiftCameraToPosition           = 0x021A5390;
ConvertStoryPokemon             = 0x0205BDD8;
CopyCyanMonsterNameToBuffer     = 0x0205B248;
gText_PokemonJoinedForAdventures = 0x021B2C48;

/* Jirachi's wish */
gText_WishStrength              = 0x021BBE50;
gText_WishMoney                 = 0x021BBE60;
gText_WishItems                 = 0x021BBE70;
gText_WishFriendArea            = 0x021BBE80;
gText_WishSomethingGood         = 0x021BBEC0;
gJirachiSleepsDialogue          = 0x021BBBA4;
JirachiWishEndAfterHook         = 0x021AD4E4;
DisplayDungeonDialogue          = 0x0215C994;
DungeonWaitFrames               = 0x02143D10;
ShowJirachiGrantingWish         = 0x021ACC44;
PlaySoundEffect                 = 0x021A2F88;

/* Item colors */
gItemParametersData             = 0x0213BEF0;
LoadItemParameters              = 0x020610C0;
LoadDungeonIcons                = 0x02142A38;
LoadDungeonPaletteFile          = 0x021807FC;
GetGlyphAfterEntry              = 0x01FF8E44;

/* Starter choice */
gQuizTracker                    = 0x020EAF88;
gMonsterData                    = 0x02135090;
ShowStarterPortrait             = 0x02058530;
AwaitRevealEnd                  = 0x020588D4;
gFormattedTypeStrings           = 0x020C8238;
OpenPartnerMenu                 = 0x0205936C;
HandlePartnerMenuInput          = 0x020592C0;
ClosePartnerMenu                = 0x0205925C;
GetMonSpecies                   = 0x0205B1AC;
CopyMonsterNameToBuffer         = 0x0205B2A0;
CloseFile                       = 0x02009498;
gWindows                        = 0x020EDDEC;
DrawPortraitOnTilemap           = 0x01FF9088;
SetTopPaletteColor              = 0x02000F58;
MenuCursorUpdate                = 0x0201ADC0;
MenuScrollLeft                  = 0x0201ABE4;
MenuScrollRight                 = 0x0201AC08;
GetKeyPress                     = 0x0201C644;

/* Windows, text, and menus */
UpdateMenuDialogue              = 0x0201D6BC;
OpenMenuDialogue                = 0x0201D700;
gTopTilemapsChanged             = 0x020EDCD8;
gTopWindowTemplates             = 0x020EDD2C;
gTopWindowStates                = 0x020EDF0C;
gTopWindowTiles                 = 0x020EE02C;
gTopWindowTilemaps              = 0x021050F4;
ClearWindow                     = 0x01FF818C;
AddDoubleUnderScoreHighlight    = 0x01FF98F8;
CalcEntriesTotalHeight          = 0x02003278;
EndWindowText                   = 0x02003E08;
BeginWindowText                 = 0x02003ED4;
ShowTopWindows                  = 0x0200508C;
PlayMenuSoundEffect             = 0x02018640;
GetTappedZone                   = 0x02019F5C;
GetTouchPosition                = 0x02064CD0;
DrawNumberInput                 = 0x0201A7D4;
UpdateNumberInput               = 0x0201A8DC;
StartNumberInput                = 0x0201AA2C;
CreateMenuOnWindowTwoLinesEntry = 0x0201AEE0;
MoveMenuCursorUpWrapAround      = 0x0201B048;
MoveMenuCursorDownWrapAround    = 0x0201B0CC;

/* Sprites */
CpuCopy                         = 0x01FF9FC4;
CpuClear                        = 0x01FF9FB0;
GetPokemonOverworldPalette      = 0x0205AD08;
gTileCopyCursor                 = 0x020E9FC4;
gTileCopyQueue                  = 0x020ECD40;
RegisterTopSpriteParts          = 0x02008CD0;
DoTopAxFrame                    = 0x02008B18;
gTopTileCopyCursor              = 0x020EA164;
gTopTileCopyQueue               = 0x020F760C;
DrawPose                        = 0x02001D88;
gDrawnSprites                   = 0x020EC540;
gDrawnSpriteCount               = 0x020EC518;
gPaletteBuffer                  = 0x020EC100;
InitTownSprite                  = 0x02157B0C;
GetTownPokemon                  = 0x0215C240;
GetHero                         = 0x0205BB40;
SetSummaryInfo                  = 0x0205D754;
SetSummaryInfoFromEntity        = 0x0217E8DC;

/* Shinies */
RandInt                         = 0x02000DE4;
GetRecruitRate                  = 0x0205ADD0;
IsRecruitingEnabled             = 0x0205EEB4;
HasEverJoined                   = 0x020692F8;
IsStoryBossBeaten               = 0x021A5B10;
RecordRecruit                   = 0x0217E78C;
ApplyBellyItem                  = 0x0217D9D8;
ResetEntityFromSpawnInfo        = 0x02180E60;
IsMonsterRecruitable            = 0x02186F74;
DungeonRandInt                  = 0x021A327C;

/* Save data */
SaveMailInfo                    = 0x0206635C;
RestoreMailInfo                 = 0x02066538;

/* Recruiting */
GetFriendArea                   = 0x0205AEFC;
DungeonMonToPokemon             = 0x0205A98C;
DungeonMonToRecruitedPokemon    = 0x0205AA8C;
TryAddPokemonToRecruited        = 0x0205BCE8;
FormatTeamMemberName            = 0x0205B11C;
GetFriendAreaCapacity           = 0x0206173C;
GetFriendAreaCapacityShown      = 0x02061628;
IsFriendAreaOwned               = 0x02061878;
WriteFriendAreaName             = 0x020618B4;
ListFriendAreaPokemon           = 0x02061974;
gFriendAreaSettings             = 0x020C372C;

/* Munchlax's spot */
GetFriendAreaCapacityShownAfterEntry = 0x0206162C;
GetFriendAreaCapacityAfterEntry = 0x02061740;
IncrementAdventureNumJoined     = 0x02069418;
DisplayDungeonYesNoMessage      = 0x0215C838;
ShowRecruitReleaseMenu          = 0x0217CC24;
gText_ButItCouldntJoinTheTeam   = 0x021B2BB8;
gText_ThePokemonCouldntJoinTeam = 0x021B2BBC;
gText_FriendAreaIsFull          = 0x021B2CC0;
gText_ReleaseForever            = 0x021B31C0;

/* Ally items */
UseUpActionItem                 = 0x0214A5A0;
GetActionItem                   = 0x0214A640;
GetConsumeMessage               = 0x0214CB0C;
SpawnItemOnFloor                = 0x0214CF20;
CanConsumeItem                  = 0x0214E528;
ApplyItemEffect                 = 0x0214F494;
GetTile                         = 0x021525EC;
ItemMenuAskWhoReceives          = 0x02172B00;
ItemMenuAgain                   = 0x02172B30;
ItemMenuLeave                   = 0x02172B48;
ShowMemberMenu                  = 0x02172F0C;
ConsumeOwnItem                  = 0x0217B434;
PlaceOwnItem                    = 0x0217B960;
CannotAct                       = 0x02188CF8;
StartMonsterHouse               = 0x02196A08;
IsEdibleItem                    = 0x0205FE78;
gText_PutItemOnGround           = 0x021B2880;
gText_StickyDoesntWork          = 0x021B2EEC;
gText_CantPutDownHere           = 0x021B2FA0;
gMemberMenuCursor               = 0x021C2E98;

/* Job warnings */
GetJob                          = 0x02066D58;
ShowStairsMenu                  = 0x02177E84;

/* Fight beside me */
GetCrossableTerrain             = 0x02189CCC;
CanCrossWalls                   = 0x02189A90;
HasHeldItem                     = 0x0214C1C0;
CanTargetEntity                 = 0x0214AA60;
IsTacticSet                     = 0x02187CAC;
GetTreatment                    = 0x02188050;
CanWalkInDirection              = 0x021884B4;
ChooseTargetPosition            = 0x02197A20;
IsTargetEligible                = 0x021988C4;
ActsInBossFight                 = 0x021A5118;
gDirectionSteps                 = 0x021AF03C;
gTurnOrder                      = 0x021AF07C;

/* Summary and IQ skills */
gSummaryArrowZones              = 0x021C16D4;
gDungeonSubMenuItemsCount       = 0x021C2924;
gText_IQSkills                  = 0x020C44C0;
gText_NoIQ                      = 0x020C4578;
gIQSkillGroups                  = 0x020C0EA4;
ShowPokemonSummaryWindow        = 0x0205D958;
IsScreenTouched                 = 0x02007198;
GetTouchedArrow                 = 0x02019E9C;
ShowDownArrowSprite             = 0x021737E8;
ShowUpArrowSprite               = 0x02173968;
ScrollDownWindow                = 0x01FF8D68;
ScrollUpWindow                  = 0x01FF8C14;
ShowStatusDescription           = 0x021731D8;
ShowIQDescription               = 0x02173480;
ResetDungeonMenu                = 0x02172BC0;
CreateDungeonMenuSubWindow      = 0x02170354;
CanSubMenuItemBeChosen          = 0x0214A418;
ChangeDungeonCameraPos          = 0x02150D30;
LoadIQSkills                    = 0x02187BAC;
CannotAct                       = 0x02188ED8;
PlayDungeonStartButtonSE        = 0x021A30B4;
PlayDungeonCancelSE             = 0x021A30C8;
PlayDungeonConfirmationSE       = 0x021A30F8;
PlayDungeonCursorSE             = 0x021A3110;
IsIQSkillSet                    = 0x0205CE08;
ToggleIQSkill                   = 0x0205CF54;
GetNumAvailableIQSkills         = 0x0205CFBC;
GetIQSkillName                  = 0x0205D128;
gTownIQList                     = 0x020EADAC;
MemoryFree                      = 0x02010DC8;
gFriendList                     = 0x020EAE28;
GetFriendListChoice             = 0x02034840;
UpdateMenuPages                 = 0x0201AC30;
gTownSummary                    = 0x020EAE30;
PrintTownSummary                = 0x02034C90;
ShowTownSummaryWindows          = 0x02034CCC;
DrawTownSummary                 = 0x02034DA4;
UpdateTownSummary               = 0x02034DBC;

/* Full team */
WriteItemName                  = 0x0214D77C;
SpawnDroppedItem                = 0x0214CA78;
GrantGainedExp                  = 0x0218B150;

/* Exp All */
GatherTeam                     = 0x0217FA5C;
EvolveInTown                    = 0x0205D138;
InitializeRecruitedPokemon      = 0x0205C2A4;
IsLevelResetDungeon             = 0x0205EEF8;
AddExpPointsAfterEntry          = 0x0218B518;

/* Munchlax */
LoadPokemonSprite               = 0x021804BC;
GetSpriteData                   = 0x02180598;
PickFloorMonsterAfterEntry      = 0x021419D8;

/* Team sprite slots */
GetBodySize                     = 0x0205B000;
ChooseMonsterAnimation          = 0x021826F8;
StartMonsterAnimation           = 0x021828EC;
gTeamSpriteSlots                = 0x021C2950;
TeamSpawnAfterSlotSearch        = 0x0214B25C;
FaintAfterFreeingSlots          = 0x0217F6F0;
PeacefulAfterSlotSearch         = 0x02186AB0;
RecruitAfterSlotSearch          = 0x021873FC;
RestoreAfterSlotSearch          = 0x0219F438;

/* Recruiting: places in the two join sequences that the patch returns to */
BattleJoinRefused               = 0x02186C68;
BattleJoinAfterRoomCheck        = 0x02186C74;
BattleJoinCouldNotSpawn         = 0x02186E0C;
BattleJoinAfterCount            = 0x02186DD0;
BattleJoinAfterSpawn            = 0x02186E2C;
PeacefulJoinEnd                 = 0x02186A04;
PeacefulJoinAfterRoomCheck      = 0x02186798;
PeacefulJoinAfterCount          = 0x021868F4;
