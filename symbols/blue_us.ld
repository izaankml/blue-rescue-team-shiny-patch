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

/* Auto-pilot */
gLatestInputs                   = 0x020F5CB0;
GetTile                         = 0x02152574;
ContinueDash                    = 0x0216E224;
ShowDungeonStairsMenu           = 0x02177E84;
CanAttackInDirection            = 0x02188920;
CannotAttack                    = 0x02188BEC;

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
gMailbox                        = 0x020EAE8C;

/* Team */
ListTeamMembers                 = 0x0205B5D8;
SendHomeAllButLeader            = 0x0205B80C;
SendHomeAllButLeaderAndPartner  = 0x0205B890;
gRecruitedPokemon               = 0x020EAF94;

/* Saving */
WriteCardBackup                 = 0x0200803C;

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

/* Exp All */
GatherTeam                      = 0x0217FA5C;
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
PeacefulJoinEnd                 = 0x02186A04;
PeacefulJoinAfterRoomCheck      = 0x02186798;
PeacefulJoinAfterCount          = 0x021868F4;
