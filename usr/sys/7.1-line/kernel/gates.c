#include <types.h>
#include "gates.h"

struct idtr { u16 limit; u32 base; } __attribute__((packed));
struct gate { u16 low, selector; u8 zero, type; u16 high; } __attribute__((packed));

void gate(unsigned vector, void (*entry)(void), unsigned type)
{
    struct idtr idtr;
    asm volatile("sidt %0" : "=m"(idtr));
    struct gate *g = (struct gate *)idtr.base + vector;
    *g = (struct gate){(u32)entry, 8, 0, type, (u32)entry >> 16};
}
