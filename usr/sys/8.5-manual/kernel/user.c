#include "user.h"
#include "task.h"

void user_prepare(void)
{
    user_pages(0);
    user_select(0);
    *(volatile u32 *)USER_BASE = 0x72657375;   /* four bytes: user */
}

struct gdt_pointer { u16 limit; u32 base; } __attribute__((packed));
static u32 gdt[12];    /* six descriptors, two words each */
static u8 tss[104];
extern u8 _binary_build_user_bin_start[], _binary_build_user_bin_end[];
extern void enter_ring3(void);

static void user_segments(void)
{
    struct gdt_pointer old;
    asm volatile("sgdt %0" : "=m"(old));
    for (unsigned i = 0; i < 6; ++i)
        gdt[i] = ((u32 *)old.base)[i];       /* null, kernel code, kernel data */
    /* User offsets 0..8191 translate to linear addresses 0x400000..0x401fff. */
    gdt[6] = 0x1fff; gdt[7] = 0x0040fa40;  /* 0x1b: 32-bit code */
    gdt[8] = 0x1fff; gdt[9] = 0x0040f240;  /* 0x23: 32-bit data */
    u32 base = (u32)tss;
    gdt[10] = sizeof tss - 1 | (base << 16);
    gdt[11] = (base & 0xff000000) | ((base >> 16) & 255) | 0x8900;
    *(u32 *)(tss + 4) = 0x70000;  /* esp0: kernel stack on a ring change */
    *(u16 *)(tss + 8) = 0x10;     /* ss0 */
    *(u16 *)(tss + 102) = sizeof tss;  /* no user I/O bitmap */
    struct gdt_pointer next = {sizeof gdt - 1, (u32)gdt};
    asm volatile("lgdt %0" :: "m"(next) : "memory");
    asm volatile("ltr %0" :: "r"((u16)0x28));
}

void user_enter(void)
{
    user_segments();
    u8 *to = (u8 *)USER_BASE;
    for (u8 *p = _binary_build_user_bin_start; p < _binary_build_user_bin_end; ++p)
        *to++ = *p;
    enter_ring3();
}
