#include "task.h"
#include "user.h"

struct task { unsigned runnable; struct frame saved; };
static struct task tasks[2] = {{.runnable=1}};
unsigned active;

void task_pair(void)
{
    user_pages(1);
    for (unsigned i = 0; i < USER_TOP - USER_BASE; ++i)
        ((u8 *)USER_FRAME(1))[i] = ((u8 *)USER_FRAME(0))[i];
    tasks[1].saved = (struct frame){.eip=USER_BASE, .cs=0x1b, .flags=0x202,
                                    .useresp=USER_TOP, .ss=0x23};
    tasks[1].runnable = 1;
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
