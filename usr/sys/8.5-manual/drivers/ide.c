#include "ide.h"
static inline u8 in8(u16 port)
{
    u8 value;
    asm volatile("inb %1,%0" : "=a"(value) : "d"(port));
    return value;
}

static inline void out8(u16 port, u8 value)
{
    asm volatile("outb %0,%1" :: "a"(value), "d"(port));
}

int ide_read(u32 lba, void *dst)
{
    /* Primary channel, slave drive, 28-bit LBA, one sector per request. */
    out8(0x1f6, 0xf0 | ((lba >> 24) & 15));
    for (int i = 0; i < 4; ++i) in8(0x3f6); /* device-select settling delay */
    for (unsigned i=0; in8(0x1f7) & 0x80; ++i)
        if (i == 1000000) return -1;
    out8(0x1f2, 1);
    out8(0x1f3, (u8)lba); out8(0x1f4, (u8)(lba >> 8)); out8(0x1f5, (u8)(lba >> 16));
    out8(0x1f7, 0x20);  /* READ SECTORS */
    for (unsigned i=0; i < 1000000; ++i) {
        u8 s = in8(0x1f7);
        if (s & 0x80) continue;
        if (s & 0x21) return -1;
        if (s & 8) {
            unsigned words = 256;
            asm volatile("cld; rep insw" : "+D"(dst), "+c"(words) : "d"((u16)0x1f0) : "memory");
            return 0;
        }
    }
    return -1;
}
