#ifndef FRAME_H
#define FRAME_H
#include <types.h>
/* pushad, followed by the five words the CPU pushes on a ring change. */
struct frame {
    u32 edi, esi, ebp, unused_esp, ebx, edx, ecx, eax;
    u32 eip, cs, flags, useresp, ss;
};
void sys_dispatch(struct frame *f);
void sys_install(void);
#endif
