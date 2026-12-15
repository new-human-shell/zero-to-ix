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
