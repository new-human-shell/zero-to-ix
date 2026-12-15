#include "task.h"
#include "user.h"

struct task { unsigned runnable; struct frame saved; };
static struct task tasks[2] = {{.runnable=1}};
unsigned active;

/* Compare First Edition UNIX u1.s:sysfork. This implementation is new. */
int task_fork(struct frame *f)
{
    if (active != 0 || tasks[1].runnable) return -11;
    user_pages(1);
    for (unsigned i = 0; i < USER_TOP - USER_BASE; ++i)
        ((u8 *)USER_FRAME(1))[i] = ((u8 *)USER_FRAME(0))[i];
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
