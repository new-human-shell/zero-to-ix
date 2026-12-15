#include "frame.h"
#include "gates.h"

extern void syscall_entry(void);

void sys_install(void)
{
    gate(0x80, syscall_entry, 0xee);  /* present, DPL 3, 32-bit interrupt gate */
}

void sys_dispatch(struct frame *f)
{
    switch (f->eax) {
    case 20: f->eax = 1; break;       /* getpid: initially one process */
    default: f->eax = -38; break;     /* unknown system call */
    }
}
