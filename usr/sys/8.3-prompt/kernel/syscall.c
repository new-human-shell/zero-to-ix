#include "frame.h"
#include "task.h"
#include "gates.h"
#include "user.h"
#include "terminal.h"
#include "tty.h"
#include "files.h"
#include "exec.h"

extern void syscall_entry(void);

void sys_install(void)
{
    gate(0x80, syscall_entry, 0xee);  /* present, DPL 3, 32-bit interrupt gate */
}

static int user_span(u32 address, u32 count)
{
    return address >= USER_BASE && address <= USER_TOP && count <= USER_TOP - address;
}

static int user_name(u32 address)
{
    for (unsigned i=0; i < 128 && user_span(address, i+1); ++i)
        if (!((const char *)address)[i]) return 1;
    return 0;
}

static int sys_write(u32 fd, u32 address, u32 count)
{
    if (fd != 1 && fd != 2) return -9;
    if (!user_span(address, count))
        return -14;
    const u8 *bytes = (const u8 *)address;
    for (u32 i = 0; i < count; ++i) terminal_putchar(bytes[i]);
    return count;
}

void sys_dispatch(struct frame *f)
{
    switch (f->eax) {
    case 1: task_exit(f); break;
    case 7: task_wait(f); break;
    case 2: f->eax = task_fork(f); break;
    case 3:
        if (!user_write_prepare(f->ecx, f->edx)) f->eax = -14;
        else if (f->ebx == 0) f->eax = tty_read((u8 *)f->ecx, f->edx);
        else if (f->ebx == 3) f->eax = file_read((u8 *)f->ecx, f->edx);
        else f->eax = -9;
        break;
    case 4: f->eax = sys_write(f->ebx, f->ecx, f->edx); break;
    case 5:
        if (!user_name(f->ebx)) f->eax = -14;
        else if (f->ecx != 0) f->eax = -22;    /* read-only volume */
        else f->eax = file_open((const char *)f->ebx);
        break;
    case 6: f->eax = f->ebx == 3 ? file_close() : -9; break;
    case 11:
        f->eax = user_name(f->ebx) ? image_exec(f, (const char *)f->ebx) : -14;
        break;
    case 20: f->eax = active + 1; break;
    default: f->eax = -38; break;     /* unknown system call */
    }
}
