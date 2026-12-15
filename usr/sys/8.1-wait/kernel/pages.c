#include "pages.h"
#include "user.h"
#include "task.h"
static void cow_write(unsigned page);
#include "gates.h"
#include "terminal.h"

void pages_prepare(void)
{
    for (u32 i = 0; i < 1024; ++i) {
        DIRECTORY[i] = 0;
        LOW_TABLE[i] = i * PAGE_SIZE | PRESENT | WRITABLE;
    }
    DIRECTORY[0] = (u32)LOW_TABLE | PRESENT | WRITABLE;
    asm volatile("mov %0, %%cr3" :: "r"(DIRECTORY) : "memory");
}

void pages_enable(void)
{
    u32 control;
    asm volatile("mov %%cr0, %0" : "=r"(control));
    control |= 1u << 31;
    asm volatile("mov %0, %%cr0" :: "r"(control) : "memory");
}

void pages_alias(void)
{
    /* Both addresses now name the first physical VGA cell. */
    LOW_TABLE[1022] = 0xb8000 | PRESENT | WRITABLE;
    asm volatile("mov %0, %%cr3" :: "r"(DIRECTORY) : "memory");
    *(volatile unsigned short *)0x3fe000 = 0x0e56; /* yellow V */
}

#define DEMAND_ADDRESS 0x3ff000u
extern void fault_entry(void);

void page_fault(u32 address, u32 error)
{
    if (error == 7 && address >= USER_BASE && address < USER_TOP) {
        cow_write((address - USER_BASE) / PAGE_SIZE);
        return;
    }
    if (address == DEMAND_ADDRESS && error == 2) {
        LOW_TABLE[1023] = 0x27000 | PRESENT | WRITABLE;
        asm volatile("mov %0, %%cr3" :: "r"(DIRECTORY) : "memory");
        terminal_writestring("mapped the missing page\n");
        return;
    }
    terminal_writestring("unexpected page fault\n");
    for (;;) asm volatile("cli; hlt");
}

void pages_demand(void)
{
    gate(14, fault_entry, 0x8e);
    LOW_TABLE[1023] = 0;
    asm volatile("mov %0, %%cr3" :: "r"(DIRECTORY) : "memory");
    *(volatile u32 *)DEMAND_ADDRESS = 0xdecafbad;
}

static u32 *user_table(unsigned slot)
{
    return (u32 *)(0x22000u + slot * PAGE_SIZE);
}

void user_pages(unsigned slot)
{
    u32 *table = user_table(slot);
    for (unsigned i = 0; i < 1024; ++i)
        table[i] = 0;
    table[0] = USER_FRAME(slot) | PRESENT | WRITABLE | USER;
    table[1] = (USER_FRAME(slot) + PAGE_SIZE) | PRESENT | WRITABLE | USER;
}

void user_select(unsigned slot)
{
    DIRECTORY[1] = (u32)user_table(slot) | PRESENT | WRITABLE | USER;
    asm volatile("mov %0, %%cr3" :: "r"(DIRECTORY) : "memory");
}

void share_pages(void)
{
    user_pages(1);
    for (unsigned p = 0; p < 2; ++p) {
        user_table(0)[p] &= ~WRITABLE;
        user_table(1)[p] = user_table(0)[p];
    }
    user_select(0);  /* flush the parent's old writable translations */
}

static void cow_write(unsigned page)
{
    u32 *parent = &user_table(0)[page];
    u32 *child = &user_table(1)[page];
    if ((*parent & ~4095u) == (*child & ~4095u)) {
        u8 *original = (u8 *)(*parent & ~4095u);
        u8 *copy = (u8 *)(USER_FRAME(1) + page * PAGE_SIZE);
        for (unsigned i = 0; i < PAGE_SIZE; ++i) copy[i] = original[i];
        *child = (u32)copy | PRESENT | WRITABLE | USER;
        *parent |= WRITABLE;
    } else {
        user_table(active)[page] |= WRITABLE;
    }
    user_select(active);
}

int user_write_prepare(u32 address, u32 count)
{
    if (address < USER_BASE || address > USER_TOP || count > USER_TOP - address) return 0;
    if (!count) return 1;
    unsigned first = (address - USER_BASE) / PAGE_SIZE;
    unsigned last = (address + count - 1 - USER_BASE) / PAGE_SIZE;
    for (unsigned p=first; p <= last; ++p)
        if (!(user_table(active)[p] & WRITABLE)) cow_write(p);
    return 1;
}
