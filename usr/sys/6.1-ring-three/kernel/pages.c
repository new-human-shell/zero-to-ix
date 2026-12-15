#include "pages.h"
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

#include "user.h"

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
