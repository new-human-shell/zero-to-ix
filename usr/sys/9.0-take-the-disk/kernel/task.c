#include "task.h"
#include "files.h"
#include "user.h"

struct task { unsigned runnable; struct frame saved; };
static struct task tasks[2] = {{.runnable=1}};
unsigned active;
static unsigned waiting, status_addr, zombie, status;

/* Compare First Edition UNIX u1.s:sysfork. This implementation is new. */
int task_fork(struct frame *f)
{
    if (active != 0 || tasks[1].runnable || zombie) return -11;
    share_pages();
    files_fork();
    tasks[1].saved = *f;
    tasks[1].saved.eax = 0;           /* child's fork return */
    tasks[1].runnable = 1;
    return 2;                         /* parent's fork return */
}

void schedule(struct frame *f)
{
    unsigned next = active ^ 1;
    if ((f->cs & 3) != 3 || !tasks[next].runnable) return;
    tasks[active].saved = *f;
    *f = tasks[next].saved;
    active = next;
    user_select(active);
}

static void reap(struct frame *f, u32 address)
{
    if (address) {
        user_write_prepare(address, sizeof(u32));
        *(u32 *)address = status;
    }
    zombie = 0;
    f->eax = 2;
}

void task_wait(struct frame *f)
{
    if (active || ((int)f->ebx != -1 && f->ebx != 2) || f->edx != 0) { f->eax = -10; return; }
    u32 address = f->ecx ? user_address(f->ecx) : 0;
    if (address && !user_write_prepare(address, sizeof(u32))) { f->eax = -14; return; }
    if (zombie) { reap(f, address); return; }
    if (!tasks[1].runnable) { f->eax = -10; return; }
    status_addr = address;
    waiting = 1;
    tasks[0].runnable = 0;
    schedule(f);
}

void task_exit(struct frame *f)
{
    if (!active) { f->eax = -1; return; }    /* keep the teaching init alive */
    file_close();
    status = (f->ebx & 255) << 8;
    zombie = 1;
    tasks[1].runnable = 0;
    tasks[0].runnable = 1;
    schedule(f);
    if (waiting) {
        waiting = 0;
        reap(f, status_addr);                /* parent mappings now active */
    }
}
