// Restarts the game when A, B, START, and SELECT are held together. The ARM7 side is the game's
// own reset routine, and this is the ARM9 side of the same exchange.

#include "auto_pilot.h"
#include "dungeon.h"
#include "soft_reset.h"

#define RESET_BUTTONS (BUTTON_A | BUTTON_B | BUTTON_START | BUTTON_SELECT)
#define RESET_CONFIRM_FRAMES 4

#define REGISTER_16(address) (*(volatile uint16_t *)(address))
#define REGISTER_32(address) (*(volatile uint32_t *)(address))

#define RELEASED_KEYS REGISTER_16(0x04000130)
#define EXTERNAL_MEMORY_CONTROL REGISTER_16(0x04000204)
#define CARD_BELONGS_TO_ARM7 0x0800

#define BRIGHTNESS_MAIN REGISTER_16(0x0400006C)
#define BRIGHTNESS_SUB REGISTER_16(0x0400106C)
#define BRIGHTNESS_BLACK 0x8010

#define DMA_CHANNELS 4
#define DMA_CONTROL(channel) REGISTER_16(0x040000BA + (channel) * 12)
#define DMA_REPEAT_AND_TIMING 0x3A00
#define DMA_ENABLE 0x8000

#define INTERRUPT_ENABLE REGISTER_32(0x04000210)
#define INTERRUPT_FLAGS REGISTER_32(0x04000214)

#define ARM7_SYNC REGISTER_16(0x04000180)
#define ARM7_SYNC_RECEIVED 0x000F
#define ARM7_SYNC_READY 0x0100
#define ARM7_FIFO_CONTROL REGISTER_16(0x04000184)
#define ARM7_FIFO_SEND_FULL 0x0002
#define ARM7_FIFO_RECEIVE_EMPTY 0x0100
#define ARM7_FIFO_SEND REGISTER_32(0x04000188)
#define ARM7_FIFO_RECEIVE REGISTER_32(0x04100000)
#define ARM7_RESET_MESSAGE ((0x1000 << 6) | 12)

#define CARD_SPI_CONTROL REGISTER_16(0x040001A0)
#define CARD_SLOT_ENABLE 0x8000
#define CARD_CONTROL REGISTER_32(0x040001A4)
#define CARD_COMMAND_HIGH REGISTER_32(0x040001A8)
#define CARD_COMMAND_LOW REGISTER_32(0x040001AC)
#define CARD_DATA REGISTER_32(0x04100010)
#define CARD_BUSY 0x80000000
#define CARD_WORD_READY 0x00800000
#define CARD_READ_PAGE 0xA1000000
#define CARD_TRANSFER_SIZE 0x07000000
#define CARD_PAGE_SIZE 512
#define CARD_COMMAND_READ 0xB7

// The cartridge does not return its first 32 KB during play. That part is code that never changes in memory.
#define CARD_READABLE_START 0x8000

typedef struct RomHeader
{
    uint8_t unk0[0x20];
    uint32_t arm9Offset;
    void (*arm9Entry)(void);
    uint8_t *arm9Address;
    uint32_t arm9Size;
    uint32_t arm7Offset;
    void (*arm7Entry)(void);
    uint8_t *arm7Address;
    uint32_t arm7Size;
    uint8_t unk40[0x20];
    uint32_t cardControl;
} RomHeader;

_Static_assert(offsetof(RomHeader, cardControl) == 0x60, "RomHeader.cardControl");

#define ROM_HEADER ((const RomHeader *)0x027FFE00)

void UpdateInput(void);
uint32_t WriteCardBackup(uint32_t address, const void *src, uint32_t size);
void RestartGame(void) __attribute__((noreturn));

static uint8_t sConfirmFrames = 0;
static volatile bool sIsSaving = false;
// Buttons still held from the previous reset must be released before they count again.
static bool sButtonsWereReleased = false;

uint32_t WriteCardBackupSafely(uint32_t address, const void *src, uint32_t size)
{
    uint32_t result;

    sIsSaving = true;
    result = WriteCardBackup(address, src, size);
    sIsSaving = false;
    return result;
}

// Runs in the vertical blank interrupt, which also fires while the game saves.
void UpdateInputAndCheckReset(void)
{
    UpdateInput();
    WatchForAutoPilotStop();
    if ((RELEASED_KEYS & RESET_BUTTONS) != 0) {
        sConfirmFrames = 0;
        sButtonsWereReleased = true;
        return;
    }
    if (sButtonsWereReleased && sConfirmFrames < RESET_CONFIRM_FRAMES) {
        sConfirmFrames++;
    }
    if (sConfirmFrames == RESET_CONFIRM_FRAMES && !sIsSaving) {
        RestartGame();
    }
}

static void FinishCardTransfer(void)
{
    while (CARD_CONTROL & CARD_BUSY) {
        if (CARD_CONTROL & CARD_WORD_READY) {
            (void)CARD_DATA;
        }
    }
}

static void StopDma(void)
{
    for (int32_t channel = 0; channel < DMA_CHANNELS; channel++) {
        DMA_CONTROL(channel) &= ~DMA_REPEAT_AND_TIMING;
        DMA_CONTROL(channel) &= ~DMA_ENABLE;
    }
}

// Other messages from the ARM7 are dropped, because it waits while the queue is full.
static bool ReceiveResetReply(void)
{
    return !(ARM7_FIFO_CONTROL & ARM7_FIFO_RECEIVE_EMPTY) && ARM7_FIFO_RECEIVE == ARM7_RESET_MESSAGE;
}

static void ResetArm7(void)
{
    while (ARM7_FIFO_CONTROL & ARM7_FIFO_SEND_FULL) {
        ReceiveResetReply();
    }
    ARM7_FIFO_SEND = ARM7_RESET_MESSAGE;
    while (!ReceiveResetReply()) {
    }
}

static void ReadCardPage(uint32_t offset, uint32_t *dest)
{
    CARD_SPI_CONTROL = CARD_SLOT_ENABLE;
    CARD_COMMAND_HIGH = __builtin_bswap32(CARD_COMMAND_READ << 24 | offset >> 8);
    CARD_COMMAND_LOW = offset & 0xFF;
    CARD_CONTROL = (ROM_HEADER->cardControl & ~CARD_TRANSFER_SIZE) | CARD_READ_PAGE;
    for (int32_t wordIndex = 0; wordIndex < CARD_PAGE_SIZE / 4; wordIndex++) {
        while (!(CARD_CONTROL & CARD_WORD_READY)) {
        }
        *dest++ = CARD_DATA;
    }
    while (CARD_CONTROL & CARD_BUSY) {
    }
}

static void ReloadFromCard(uint32_t offset, uint8_t *dest, uint32_t size)
{
    uint32_t end = offset + size;

    if (offset < CARD_READABLE_START) {
        dest += CARD_READABLE_START - offset;
        offset = CARD_READABLE_START;
    }
    while (offset < end) {
        ReadCardPage(offset, (uint32_t *)dest);
        offset += CARD_PAGE_SIZE;
        dest += CARD_PAGE_SIZE;
    }
}

// Both processors confirm that they are ready before they start the game's code.
static void SynchronizeWithArm7(void)
{
    while ((ARM7_SYNC & ARM7_SYNC_RECEIVED) != 1) {
    }
    ARM7_SYNC = ARM7_SYNC_READY;
    while ((ARM7_SYNC & ARM7_SYNC_RECEIVED) == 1) {
    }
    ARM7_SYNC = 0;
}

// Runs with interrupts and caches off, on its own stack, because the game's memory is overwritten.
void ReloadGame(void)
{
    INTERRUPT_ENABLE = 0;
    INTERRUPT_FLAGS = ~0;
    BRIGHTNESS_MAIN = BRIGHTNESS_BLACK;
    BRIGHTNESS_SUB = BRIGHTNESS_BLACK;
    FinishCardTransfer();
    StopDma();
    ResetArm7();
    EXTERNAL_MEMORY_CONTROL &= ~CARD_BELONGS_TO_ARM7;
    ReloadFromCard(ROM_HEADER->arm9Offset, ROM_HEADER->arm9Address, ROM_HEADER->arm9Size);
    ReloadFromCard(ROM_HEADER->arm7Offset, ROM_HEADER->arm7Address, ROM_HEADER->arm7Size);
    SynchronizeWithArm7();
    ROM_HEADER->arm9Entry();
}
