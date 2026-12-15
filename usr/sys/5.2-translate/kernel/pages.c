#include "pages.h"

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
